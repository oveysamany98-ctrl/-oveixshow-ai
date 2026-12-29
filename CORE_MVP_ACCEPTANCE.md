# Oveixshow AI — Core Daily-Use MVP Acceptance

## Scope freeze

The immediate goal is a dependable, phone-first workflow that the owner can use every day. Do not add optional/experimental features until this checklist is accepted.

Keep all work on `feature/parisa-persian-tts` and PR #13 in Draft. This document does not authorize merge, production deployment, enabling any production worker, publishing to YouTube, paid API usage, or changing production defaults.

## In scope for the first usable version

1. **Owner access and Telegram intake**
   - Only the authorized owner can use private bot actions and access uploaded media.
   - Uploads are validated, persisted to private B2, and registered in Neon.
   - Upload retry/recovery does not create duplicate media records or silently lose the file.
2. **Topic, script, and review**
   - Owner can request a topic/script deliberately, see quota use, retrieve saved scripts, and review the Persian text before production.
   - No paid generation is started without an explicit owner action.
3. **Parisa narration**
   - Persian script extraction, conservative pronunciation normalization, narration generation, and duration/timeline handling work on CPU.
   - Sample 3 (`brand_v_override`) remains the owner's preferred *evaluation candidate only*. It is not final voice approval and must not become a production default without explicit approval.
   - Human listening approval of pronunciation, naturalness, warmth, pacing, and fatigue remains a release gate.
4. **Video assembly and finishing**
   - The owner can provide approved source clips and a dedicated Parisa intro where required.
   - The approved 8.04-second logo motion appears only immediately after a valid Parisa intro in long-form videos; never in Shorts.
   - The supported EDL/render/mux path produces playable MP4 with synchronized narration, Persian captions burned into the video frames only (no embedded/selectable subtitle track), and final media QC.
   - If a required narration, intro, logo asset, subtitle, or source is missing, fail clearly rather than claiming a finished video.
5. **Shorts**
   - The owner can select and review two non-overlapping 15–60 second highlights from approved same-day long-form source videos.
   - Rendered Shorts preserve their selected source audio, use the correct vertical format, and pass playback/QC checks.
   - Automatic semantic highlight discovery is not an MVP requirement; owner-reviewed selection is acceptable.
6. **Queue, recovery, and delivery**
   - Queue status and errors are visible from Telegram.
   - A task interruption can be recovered without duplicate committed outputs.
   - Completed media can be downloaded privately by the owner, and delivery is not reported until the output is verified playable.
7. **Operational safety**
   - No secret values appear in logs or responses.
   - Storage/database access is owner-scoped.
   - Worker scheduling, retries, and costs are bounded and documented.
   - No automated YouTube publishing or scheduling is required for the first MVP.

## Explicitly deferred

- Automatic semantic highlight detection and full story-continuity understanding.
- Automatic visual/video generation; manual generation with approved tools is acceptable for MVP.
- YouTube upload, scheduling, and analytics.
- Optional Claude editing, optional background music, model exploration beyond the current voice evaluation, and advanced extras.
- Any feature that does not unblock the daily workflow above.

## Acceptance gates before calling the MVP ready

- [ ] Latest PR checks and focused tests pass on the current Draft head.
- [ ] One complete synthetic end-to-end run covers Telegram intake, queue, worker execution, output registration, and owner delivery without contacting production services.
- [ ] One owner-supervised real-media staging rehearsal validates the whole supported path using explicitly authorized test resources; no production worker is activated by this checklist.
- [ ] The owner reviews the actual downloaded long-form MP4 and both Shorts for playback, timing, Persian captions, Parisa/logo rules, and visual quality.
- [ ] The owner separately approves the Parisa voice; sample 3 remains provisional until then.
- [ ] Production readiness, any deployment, and worker activation are reviewed as a separate decision requiring explicit owner authorization.

## Real-media staging rehearsal preparation

The detailed asset inventory, isolation preflight, controlled staging sequence, human review record, and stop conditions are maintained in [STAGING_REHEARSAL_CHECKLIST.md](STAGING_REHEARSAL_CHECKLIST.md). The checklist is preparation only; it does not authorize live execution or production changes.

## Current known limitations from the project runbook

- Visual generation and source-clip selection still include manual steps.
- CI uses synthetic footage and cannot replace review of real outputs.
- The approved logo-motion asset must be uploaded and registered in the private media library before the branded render path can run.
- The current worker arrangement is gated and must not be enabled as part of Draft validation.
- YouTube publishing is not automated.
