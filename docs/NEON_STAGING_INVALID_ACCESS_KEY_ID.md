# Neon Staging: InvalidAccessKeyId Runbook

## Scope and safety

This runbook applies only to the isolated Neon staging branch and the Render service
`oveixshow-ai-staging`. Never change Production, merge a PR, or deploy as part of
diagnosis. Never print, paste, or log credential values.

## Confirmed facts

- Neon Object Storage is enabled on the staging branch.
- The private bucket `oveixshow-staging-media` exists.
- Neon requires S3 path-style addressing and SigV4.
- The application reads the S3 credentials from the standard variables
  `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY`, plus
  `AWS_ENDPOINT_URL_S3`, `AWS_REGION`, and `STAGING_MEDIA_BUCKET`.
- The Neon credential inventory contains a dedicated credential named
  `oveixshow-staging-render-media` with `storage:read` and `storage:write`
  scopes. Its token ID is not displayed in full in logs or chat.

## Likely cause

S3 `InvalidAccessKeyId` means the access-key identifier sent by the client is
not recognized by the target Neon storage endpoint. The most likely staging
configuration fault is that `AWS_ACCESS_KEY_ID` and
`AWS_SECRET_ACCESS_KEY` were copied from different Neon credentials, an older
credential, or a credential issued for another branch. A valid secret paired
with the wrong access-key ID (or vice versa) still fails authentication.

## Low-cost remediation (manual approval before applying)

1. In Neon, select project `oveixshow-ai-staging` and branch `staging`.
2. Locate the dedicated credential `oveixshow-staging-render-media`; confirm
   it is active, branch-scoped to this staging branch, and has both storage
   scopes. Do not use the AI Gateway credential or the default credential.
3. In Render's staging service only, update `AWS_ACCESS_KEY_ID` and
   `AWS_SECRET_ACCESS_KEY` together from the *same* credential issuance.
   Do not alter the endpoint, bucket, database URL, or Production variables.
4. Keep `AWS_ENDPOINT_URL_S3` equal to the endpoint returned by Neon for this
   branch, `AWS_REGION` equal to the returned region, and
   `STAGING_MEDIA_BUCKET=oveixshow-staging-media`.
5. The application currently hardcodes boto3 path-style addressing with
   `Config(s3={"addressing_style": "path"})`; `AWS_S3_FORCE_PATH_STYLE` is
   not read by this code path. Verify the code-level setting, not the unused
   environment variable. Neon S3 requests use SigV4.
6. Run a controlled staging-only S3 check (ListBucket, then PUT/HEAD/GET/DELETE
   of a tiny object under a unique `staging-smoke/` key). Verify deletion and
   confirm the prefix is empty afterwards.
7. Only after a separate user approval may the credential be rotated/revoked,
   environment values changed, or a staging deploy be triggered.

## Credential hygiene

- Never expose the full token ID, secret access key, presigned URL, or bearer
  token in chat, CI output, HTTP query strings, or application logs.
- If the credential pair may have been exposed or mismatched, issue a fresh
  branch-scoped credential, update both environment variables atomically, then
  revoke the superseded credential after validation.
- The temporary HTTP smoke endpoint was removed. Do not reintroduce a public
  token-bearing test route; prefer a controlled operator-side test mechanism.
- Keep this PR Draft. No merge and no Production deploy.


## Read-only checks before any change

Perform these checks without retrieving or displaying secret values:

- Confirm Render reports the five required variable *names* are present:
  `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_ENDPOINT_URL_S3`,
  `AWS_REGION`, and `STAGING_MEDIA_BUCKET`.
- Confirm the endpoint, region, branch ID, and bucket name against Neon metadata.
  The expected bucket is private and named `oveixshow-staging-media`.
- Confirm the dedicated Neon credential is attached to the exact staging branch,
  has `storage:read` and `storage:write`, and is not revoked or expired.
- Compare the access-key ID in Render with the credential's issued token ID only
  in a secure operator context; never emit either full value. Confirm the secret
  access key came from the same issuance event. Do not infer a match from the
  credential label or the short token-ID suffix alone.
- Check that the app uses path-style addressing. The current boto3 client
  explicitly sets `Config(s3={"addressing_style": "path"})`; the Render
  `AWS_S3_FORCE_PATH_STYLE` variable is not read by this function and is not
  the control that enforces it.
- Check that no stale `AWS_SESSION_TOKEN` is configured and that the service
  does not inherit conflicting AWS variables from an environment group.
  Render's service-variable listing may not include environment-group values.

## Error-to-action decision table

| Observed result | Interpretation | Safe next step |
|---|---|---|
| `InvalidAccessKeyId` | Access-key ID not recognized by the endpoint | Verify branch and credential pairing; do not change bucket policy |
| `SignatureDoesNotMatch` | Secret mismatch, signing-region mismatch, or canonical-request mismatch | Verify the secret belongs to the same access-key ID and use Neon-returned region/path-style |
| `AccessDenied` | Credential recognized but lacks permission or bucket access | Verify `storage:read` / `storage:write` scopes and private bucket target |
| `NoSuchBucket` | Bucket name or branch endpoint mismatch | Compare exact bucket and branch metadata |
| DNS/TLS/connection error | Endpoint/network issue, not key pairing | Verify exact Neon S3 endpoint and HTTPS connectivity |

## Controlled validation after separate approval

1. First issue a *new* short-lived credential scoped only to the staging branch
   with exactly `storage:read` and `storage:write`; do not rotate the existing
   credential in place because a lost one-time response would complicate recovery.
2. In a secure operator flow, set `AWS_ACCESS_KEY_ID` and
   `AWS_SECRET_ACCESS_KEY` together from that one issuance. Never put either
   value in chat, logs, a URL, or CI output.
3. Save both values to Render Staging with merge semantics, without replacing
   unrelated variables. Keep deployment disabled until an explicitly approved
   staging deploy.
4. After that deploy is separately approved, test ListBucket, then a small
   unique object with PUT, HEAD, GET and DELETE. Confirm byte-for-byte equality,
   confirm the object is gone, and confirm `staging-smoke/` is empty.
5. Only after a successful test, revoke the superseded staging credential.
   If validation fails, keep the old credential until a safe recovery plan is
   confirmed; do not revoke credentials speculatively.

## Current evidence boundary

The Render audit exposes variable names, not values. Neon lists credential
metadata and scopes, not secret access keys. Therefore the current evidence
cannot prove whether the two Render values match each other or which Neon
credential issued them. The root cause remains likely, not confirmed. No
environment variable has been changed and no deployment has been triggered
as part of this Draft work.


## Draft implementation hardening

The application preflight now also extracts the AWS region embedded in the Neon branch endpoint and rejects a mismatch with `AWS_REGION` before creating the S3 client. This catches a configuration error that can otherwise present as a signing failure.

Unit coverage now explicitly checks:
- mismatched endpoint region is rejected before client creation;
- missing access-key ID fails closed;
- missing secret access key fails closed;
- existing tests continue to cover Neon-only credential selection, path-style addressing, missing bucket, non-Neon endpoint, and unknown backend.

These are configuration/unit checks only. They do not validate the hidden Render secret pair or prove that Neon accepts a live S3 signature.
