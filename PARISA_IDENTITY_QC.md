# Parisa identity quality gate

The first implementation is a fail-closed identity scoring core, not a face-recognition
model. It accepts embeddings from a future configured face-analysis provider and compares
the canonical Parisa reference with sampled frames from a generated clip.

## Decision policy

- No registered reference: block.
- No usable face samples or insufficient face coverage: reject.
- Any sampled face below the configured similarity threshold: reject.
- Excessive variation between sampled frames: reject.
- Only clips with adequate face coverage, reference similarity, and temporal consistency
  are marked accepted.

The default thresholds are conservative starting points, not calibrated biometric
guarantees. They must be calibrated against representative Parisa clips before production.

## Important current limitation

No face-embedding model/provider, canonical reference upload, frame sampler, or Telegram
review UI is wired in this change. Therefore this module must not be described as already
checking real uploaded videos. The current saved ChatGPT reference image is not automatically
available to the Render service; the owner must register it through the bot before a live
video gate can run. The implementation intentionally fails closed instead of treating
missing evidence as a pass.

## Privacy and deployment

Do not upload reference images or face crops to an external provider without an explicit
owner choice. Prefer a local model and temporary frame extraction, with frame files deleted
after analysis. Do not store face embeddings in logs. Keep the reference asset owner-scoped.
