# Parisa reference image setup

The canonical Parisa image must be copied from the ChatGPT Library into the bot's private
media storage before Render can access it.

1. Open the Oveixshow Telegram bot and request `/upload`.
2. Open the secure one-time upload link and choose the approved Parisa reference image.
   Supported formats: JPG, PNG, WebP. Maximum size: 15 MB.
3. After upload completes, return to Telegram and send `/media`.
4. Tap **👩 ثبت عکس مرجع پریسا** beside that image.
5. The bot verifies the owner, image signature, successful FFmpeg decode, and at least
   256×256 dimensions before saving the owner-scoped reference pointer.

The upload flow registers the image as a private owner-scoped media asset. The render worker
now uses the optional local OpenCV YuNet + SFace provider to sample visible Parisa clips and
compare them against this reference before rendering. Voice-only presentation bypasses face
matching; visible Parisa footage fails closed if the reference, either model, or local runtime
is unavailable. The gate is implemented on the feature branch and still needs real approved
reference/model files plus end-to-end validation on representative clips before production use.

Never use a public URL or third-party face-recognition API for this reference. The current
workflow keeps the image in the configured private B2 bucket.


For visible Parisa identity QC, upload the official YuNet and SFace ONNX files as well. In `/media`, register each with its matching model button (**🧠 ثبت مدل YuNet** or **🧠 ثبت مدل SFace**). The scheduled GitHub Actions media worker installs `requirements-face-qc.txt` alongside the
main requirements. See [PARISA_LOCAL_FACE_QC.md](PARISA_LOCAL_FACE_QC.md) for model sources,
checksums, thresholds, and runtime behavior.
