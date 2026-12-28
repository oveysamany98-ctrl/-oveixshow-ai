# Parisa local face-analysis provider

The optional provider in `parisa_identity_provider.py` uses OpenCV DNN on CPU:

- YuNet for face detection (model directory license: MIT).
- SFace for aligned face embeddings (model directory license: Apache-2.0).

References:
- OpenCV Zoo: https://github.com/opencv/opencv_zoo
- YuNet model folder: https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet
- SFace model folder: https://github.com/opencv/opencv_zoo/tree/main/models/face_recognition_sface

The OpenCV Zoo model directories declare MIT and Apache-2.0 respectively. Preserve the
corresponding license and attribution files when redistributing model files. Check the
specific model release and its provenance before commercial redistribution.

## Optional worker setup

Install `requirements-face-qc.txt` only on a worker intended to perform face QC. The
main web service does not install this dependency by default.

Download the official `face_detection_yunet_2023mar.onnx` and
`face_recognition_sface_2021dec.onnx` files from their respective OpenCV Zoo model folders.
Upload each through the bot's `/upload` link, open `/media`, then tap **🧠 ثبت مدل YuNet**
and **🧠 ثبت مدل SFace** on the matching file. The bot stores each model privately in B2,
checks the exact pinned file size and SHA-256 against the official OpenCV Zoo model objects,
records the digest, and verifies it again before inference. Renamed or modified ONNX files
are rejected.

Install `requirements-face-qc.txt` on the worker that processes visible Parisa clips.
`PARISA_IDENTITY_THRESHOLD` remains an optional cosine similarity threshold and defaults
to 0.363. No model weights are downloaded automatically, no external face API is called,
and no GPU is required. Model files are downloaded to a temporary directory per QC job and
deleted afterward.

## Runtime behavior

The provider requires one unambiguous face in the canonical reference, samples up to 24
evenly spaced frames from each clip, and performs inference in memory. It keeps no frame
images or face embeddings on disk and does not log embeddings. Missing model files,
missing OpenCV, undecodable video, or an ambiguous reference fail closed.

The render worker now invokes the provider before rendering EDLs that contain a visible
Parisa intro, body scene, or outro. Mark visible body clips using the per-clip Parisa toggle
in a ready Telegram collection. Missing reference/model/runtime or failed comparisons block those
visible-Parisa renders. Voice-only intro mode bypasses face matching by design. The gate is on the feature branch and still requires actual model files plus end-to-end
validation with approved Parisa clips before it can pass production footage. The similarity
threshold is a starting point and must be calibrated on approved Parisa examples before
production use.
