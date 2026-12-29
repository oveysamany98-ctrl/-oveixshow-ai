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
5. Confirm `AWS_S3_FORCE_PATH_STYLE=true`; the boto3 client must use path-style
   addressing and SigV4.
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
