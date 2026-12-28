"""Optional local OpenCV YuNet + SFace provider for Parisa video QC.

No network requests or automatic model downloads occur. Model files and the optional
opencv-contrib-python-headless package must be provisioned explicitly on the worker.
Frames and embeddings are processed in memory and are never persisted by this module.
"""
from __future__ import annotations

import math
import os
from pathlib import Path

from parisa_identity import evaluate_parisa_identity

DEFAULT_SFACE_COSINE_THRESHOLD = 0.363


def _model_paths():
    detector = Path(os.environ.get("PARISA_YUNET_MODEL_PATH", "")).expanduser()
    recognizer = Path(os.environ.get("PARISA_SFACE_MODEL_PATH", "")).expanduser()
    if not str(detector) or not str(recognizer) or not detector.is_file() or not recognizer.is_file():
        return None
    return detector, recognizer


def _blocked(code: str, message: str) -> dict:
    return {
        "status": "blocked",
        "code": code,
        "accepted": False,
        "message": message,
        "provider": "opencv_yunet_sface",
    }


def _load_backend(detector_model_path=None, recognizer_model_path=None):
    paths = (
        (Path(detector_model_path), Path(recognizer_model_path))
        if detector_model_path and recognizer_model_path else _model_paths()
    )
    if paths is None:
        raise RuntimeError("YuNet and SFace ONNX model paths are not configured.")
    try:
        import cv2
    except ImportError as exc:
        raise RuntimeError("Optional opencv-contrib-python-headless dependency is not installed.") from exc

    detector_path, recognizer_path = paths
    detector = cv2.FaceDetectorYN.create(
        str(detector_path), "", (320, 320), 0.85, 0.30, 5000
    )
    recognizer = cv2.FaceRecognizerSF.create(str(recognizer_path), "")
    return cv2, detector, recognizer


def _face_embedding(cv2, detector, recognizer, image):
    if image is None or getattr(image, "size", 0) == 0:
        return None
    height, width = image.shape[:2]
    detector.setInputSize((int(width), int(height)))
    _, faces = detector.detect(image)
    if faces is None or len(faces) == 0:
        return None
    # Presenter shots may contain background people; compare the largest visible face.
    face = max(faces, key=lambda item: float(item[2]) * float(item[3]))
    aligned = recognizer.alignCrop(image, face)
    feature = recognizer.feature(aligned)
    values = [float(value) for value in feature.reshape(-1)]
    norm = math.sqrt(sum(value * value for value in values))
    if norm <= 1e-12:
        return None
    return [value / norm for value in values]


def evaluate_parisa_video_identity(
    reference_image_path: str | Path,
    video_path: str | Path,
    *,
    max_samples: int = 24,
    min_face_coverage: float = 0.80,
    max_frame_drift: float = 0.18,
    detector_model_path: str | Path | None = None,
    recognizer_model_path: str | Path | None = None,
) -> dict:
    """Compare one registered reference image to evenly sampled video frames.

    Returns a fail-closed result when the optional model/runtime is unavailable.
    No face crops, frames, or embeddings are written to disk or logs.
    """
    if not 3 <= int(max_samples) <= 48:
        raise ValueError("max_samples must be between 3 and 48.")
    try:
        cv2, detector, recognizer = _load_backend(detector_model_path, recognizer_model_path)
    except Exception as exc:
        return _blocked("identity_provider_unavailable", str(exc)[:240])

    reference_path = Path(reference_image_path)
    source_path = Path(video_path)
    if not reference_path.is_file() or not source_path.is_file():
        return _blocked("identity_source_missing", "Reference image or video file is missing.")

    reference_image = cv2.imread(str(reference_path), cv2.IMREAD_COLOR)
    reference_faces = None
    if reference_image is not None:
        detector.setInputSize((int(reference_image.shape[1]), int(reference_image.shape[0])))
        _, reference_faces = detector.detect(reference_image)
    if reference_faces is None or len(reference_faces) != 1:
        return _blocked(
            "reference_face_ambiguous",
            "The canonical reference must contain exactly one clearly detectable face.",
        )
    reference_embedding = _face_embedding(
        cv2, detector, recognizer, reference_image
    )
    if reference_embedding is None:
        return _blocked("reference_embedding_failed", "The canonical reference face could not be encoded.")

    capture = cv2.VideoCapture(str(source_path))
    try:
        if not capture.isOpened():
            return _blocked("video_open_failed", "The source video could not be opened.")
        fps = float(capture.get(cv2.CAP_PROP_FPS) or 0.0)
        frame_total = int(capture.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        if not math.isfinite(fps) or fps <= 0 or frame_total < 3:
            return _blocked("video_metadata_invalid", "The source video has no usable frame timing.")
        sample_total = min(int(max_samples), frame_total)
        indices = sorted({
            round(index * (frame_total - 1) / (sample_total - 1))
            for index in range(sample_total)
        })
        embeddings = []
        for frame_index in indices:
            capture.set(cv2.CAP_PROP_POS_FRAMES, int(frame_index))
            ok, frame = capture.read()
            embeddings.append(
                _face_embedding(cv2, detector, recognizer, frame) if ok else None
            )
    finally:
        capture.release()

    try:
        threshold = float(os.environ.get(
            "PARISA_IDENTITY_THRESHOLD", str(DEFAULT_SFACE_COSINE_THRESHOLD)
        ))
        result = evaluate_parisa_identity(
            reference_embedding,
            embeddings,
            identity_threshold=threshold,
            min_face_coverage=min_face_coverage,
            max_frame_drift=max_frame_drift,
        )
    except (TypeError, ValueError) as exc:
        return _blocked("identity_threshold_invalid", str(exc)[:200])
    result["provider"] = "opencv_yunet_sface"
    result["model_runtime"] = "CPU-capable OpenCV DNN"
    result["sample_interval"] = "evenly_spaced"
    result["sample_count"] = len(indices)
    return result
