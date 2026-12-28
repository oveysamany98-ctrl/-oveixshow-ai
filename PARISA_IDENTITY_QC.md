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

The optional local OpenCV YuNet + SFace provider and an in-memory video frame sampler now
exist in `parisa_identity_provider.py`. The owner can upload the two official ONNX model
files through Telegram `/upload` and register them from `/media`; their SHA-256 digests are
verified before each use. The worker still requires the optional `requirements-face-qc.txt`.
The provider is still not connected to the FFmpeg render worker. Registering the reference
image and having a provider module do not mean generated videos are currently checked.
Visible Parisa intro, body-scene, and outro clips in the EDL render worker now pass through
this provider before FFmpeg rendering. Mark body clips with the per-clip Parisa toggle in a
ready Telegram collection. The worker blocks those renders if the reference is missing, the
provider/models are unavailable, or any sampled visible clip fails. Voice-only intros do not
need face QC. The model files still must be provisioned and the threshold calibrated on
approved Parisa samples before the gate can pass real footage.

## Privacy and deployment

Do not upload reference images or face crops to an external provider without an explicit
owner choice. Prefer a local model and temporary frame extraction, with frame files deleted
after analysis. Do not store face embeddings in logs. Keep the reference asset owner-scoped.
