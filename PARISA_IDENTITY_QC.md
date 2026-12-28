# Parisa identity quality gate

The scoring core in `parisa_identity.py` compares normalized face embeddings supplied by
a future local face-analysis adapter. It is not itself a face detector or embedding model.

## Reference-image registration

The Telegram media library now supports registering one private canonical reference image
for the configured owner:

1. Use the bot's `/upload` flow and upload the approved Parisa reference as JPG, PNG, or WebP.
2. Open `/media`.
3. Tap **👩 ثبت عکس مرجع پریسا** beside the uploaded image.

Registration verifies owner/chat ownership, a 15 MB size limit, the actual image file
signature, FFmpeg decodability, and a minimum 256×256 resolution. The database stores only
the owner-scoped media-object reference and image format; it does not store face embeddings.
The currently saved ChatGPT Library image is not automatically accessible to Render.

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

No face-embedding model/provider, video frame sampler, or render-worker identity gate is
connected yet. Registering the reference image is not the same as checking generated videos.
The Telegram confirmation explicitly reports that identity matching remains inactive.
Do not describe the system as checking real videos until the local model, frame sampler,
and EDL/render integration have all been tested.

## Privacy and deployment

Do not upload reference images or face crops to an external provider without an explicit
owner choice. Prefer a local model and temporary frame extraction, with frame files deleted
after analysis. Do not store face embeddings in logs. Keep the reference asset owner-scoped.
