# Staging Isolation — Owner Confirmation Sheet

**Status: NO-GO / confirmation only.** This document does not authorize provisioning, changing secrets, deploying, starting workers, uploading media, or running a rehearsal.

Record resource names and IDs only. Never paste secret values, connection strings, bot tokens, API keys, screenshots containing secrets, or environment-variable values.

## 1. Render — separate staging web service

- [ ] A separate Render web service exists for staging; it is not the existing production service.
- [ ] Record staging service ID, name, URL, region, plan, repository, and deployed branch.
- [ ] Staging deploys the reviewed Draft branch/commit, not main.
- [ ] Staging has its own environment group and independently provisioned values.
- [ ] Its database configuration points only to the staging Neon project.
- [ ] Its B2 configuration points only to the staging private bucket.
- [ ] Its Telegram configuration points only to the staging bot.
- [ ] Auto-deploy behavior is understood and cannot deploy Draft changes to the existing production service.
- [ ] Record a redacted inventory of environment-variable names only; do not reveal values.

Evidence: service ID ______ | URL ______ | branch ______ | environment group ID/name ______ | evidence reference ______

## 2. Neon — separate staging database

- [ ] A separate Neon project is provisioned or identified for staging. Prefer a separate project rather than a branch inside the production project.
- [ ] Record staging project ID and branch ID/name; confirm neither matches production.
- [ ] Staging compute is ready and schema/migrations match the reviewed Draft code revision.
- [ ] The staging application role is least-privilege and cannot access production.
- [ ] No production connection string is present in staging service configuration or staging Actions context.
- [ ] Test rows use synthetic data, owner scope, and a unique rehearsal ID.

Evidence: project ID ______ | branch ID/name ______ | schema revision ______ | role name (not password) ______ | evidence reference ______

## 3. Backblaze B2 — private staging bucket

- [ ] A dedicated private staging bucket exists, clearly distinct from the production bucket.
- [ ] Record bucket name, bucket ID, account/region context, and S3 endpoint hostname.
- [ ] A bucket-restricted staging application key exists with only the permissions required by staging. Never use a master key.
- [ ] Staging Render configuration references only the staging endpoint and bucket.
- [ ] CORS allows only the staging app origin and required methods/headers; bucket remains private.
- [ ] A future validation will verify access through the staging flow only. Do not upload/delete objects during this confirmation-only phase.

Evidence: bucket name ______ | bucket ID ______ | endpoint hostname ______ | key label/ID suffix only ______ | privacy verified by ______ | evidence reference ______

## 4. Telegram — separate staging bot

- [ ] A separate staging bot exists. Record its public username only; never record its token.
- [ ] Staging Render references the staging token, not the production token.
- [ ] Owner allowlist contains only the explicitly authorized test owner/chat identity.
- [ ] A synthetic-data negative test confirms a non-owner is denied without revealing task or media details.
- [ ] The bot cannot publish, schedule, forward, or send content to a public channel.

Evidence: bot username ______ | owner identity label (non-secret) ______ | non-owner denial evidence ______

## 5. GitHub Actions and worker safety

- [ ] PR #13 remains open and Draft; record the exact head SHA reviewed.
- [ ] The production workflow gate MEDIA_WORKER_ENABLED has not been enabled.
- [ ] No production DATABASE_URL, B2 credentials, or Telegram token are added to GitHub Actions secrets for this staging preparation.
- [ ] Any future staging worker must use separate staging-only credentials, a separate workflow/environment, explicit manual approval, concurrency limit one, and a disposable task.
- [ ] No scheduled worker will run automatically during rehearsal unless separately reviewed and approved.
- [ ] No production workflow_dispatch run is requested.

Evidence: PR state ______ | head SHA ______ | worker-gate verification (no values) ______ | evidence reference ______

## 6. Assets, rights, and owner sign-off

- [ ] Owner confirms exact approved OVEIX SHOW logo MP4 identity and checksum. Expected source is MP4, 640×360, approximately 8.04 seconds.
- [ ] Owner chooses visible Parisa intro or voice-only intro. Visible mode requires approved face reference and verified YuNet/SFace model assets; otherwise mark visible mode BLOCKED or use voice-only.
- [ ] Owner confirms the Persian test script and every source clip are authorized for this private rehearsal.
- [ ] Owner confirms two non-overlapping Shorts source ranges from the approved long-form material, each 15–60 seconds.
- [ ] Background music is disabled.
- [ ] Parisa sample 3 / brand_v_override remains evaluation-only; any audition approval is separate and staging-only.
- [ ] No paid generation/API, YouTube upload, public sharing, or production data is authorized.

Evidence: logo checksum reference ______ | intro mode ______ | rights evidence ______ | Shorts source ranges ______ | owner sign-off/date ______

## 7. Final isolation gate

Do not mark GO until every item above has evidence and an independent reviewer confirms the four core resources are distinct: Render service, Neon project/database, private B2 bucket, and Telegram bot/token.

| Gate | Required proof | State |
|---|---|---|
| Render staging | Separate service ID, URL, branch, environment group | BLOCKED / Pending |
| Neon staging | Separate project and branch IDs, schema and role | BLOCKED / Pending |
| B2 staging | Dedicated private bucket and restricted staging key identity | BLOCKED / Pending |
| Telegram staging | Separate bot identity/token and owner-only access | BLOCKED / Pending |
| Worker safety | No production activation; staging execution separately gated | BLOCKED / Pending |
| Assets and rights | Exact files, checksums, rights and owner approvals | BLOCKED / Pending |

**Final decision:** NO-GO by default. A GO decision applies only to a separately authorized staging rehearsal, not to production.

Owner/operator ______ | independent reviewer ______ | date/time ______ | evidence index ______

Completing this sheet does not change any secret, production setting, deployment, worker gate, database, bucket, bot, or schedule. A separate explicit owner instruction is required before provisioning resources or executing a staging media task.
