# Parisa TTS model decision — 2026-12-28

## Decision

Select **mehdi-hf/tiny-ava v2**, ONNX Runtime CPU, as the leading technical candidate for Parisa's Persian voice.

- Model: https://huggingface.co/mehdi-hf/tiny-ava
- Upstream implementation: https://github.com/mallahyari/tiny-ava
- Model file: `onnx/tiny-ava-v2.onnx` (34.4 MB, 8.2M parameters)
- Persian voice: `parisa`, speaker/voice ID `0`
- Output: 24 kHz mono float waveform; convert to PCM-16 WAV for the existing MUX pipeline.
- Runtime: ONNX Runtime CPU; no paid API and no GPU requirement.
- Model license: CC BY 4.0. Required credit: "Powered by tiny-ava (Mehdi Allahyari / OncillaAI)" with a link to the model page.
- G2P frontend: `mehdi-hf/persian-g2p-tiny`, MIT. Upstream provides int8 ONNX encoder/decoder artifacts (~8.4 MB combined) and a documented phoneme mapping.
- Upstream reports 34.1x real-time on one CPU thread and 81.2x on four threads for v2. Treat these as upstream benchmarks, not a guarantee for GitHub-hosted runners or Render.

## Why v2

1. It explicitly includes a Persian female voice named Parisa; do not confuse this with our project's virtual presenter identity until the user auditions and approves it.
2. It is a small ONNX model, designed for offline CPU inference.
3. It supports Persian and English code-switching, useful for channel names, technical terms and borrowed words.
4. It exposes controlled speed and pitch parameters, which can be tested for consistent delivery.
5. The paired G2P frontend is small and MIT-licensed.

Version 1 is a viable smaller Persian-only fallback (20.4 MB ONNX, 4.53M parameters, also Parisa voice), but v2 is preferred for mixed Persian/English narration and its unified voice set.

## Important implementation correction

The previous `parisa_tts.py` prototype targets sherpa-onnx Matcha + Vocos. That is **not** the selected tiny-ava architecture and must not be presented as a working tiny-ava adapter. Keep it isolated as a prototype until a tested tiny-ava adapter replaces it. Do not try to load tiny-ava weights through the Matcha adapter.

tiny-ava's inference contract differs from sherpa Matcha:
- G2P text -> phoneme representation -> IPA/symbol IDs and stress values.
- ONNX inputs: `tokens`, `stress`, `voice`, `speed`, `pitch_shift`, `pitch_range`.
- ONNX output: `audio` at 24 kHz.
- One utterance at a time; split long narration into sentence/clause chunks.
- The upstream browser worker is a useful reference for exact normalization, G2P encoding/decoding, symbol table and tensor names. Port and test it in Python with ONNX Runtime CPU; do not approximate the phoneme mapping.

## Required next implementation steps

1. Replace the Matcha-specific adapter with a dedicated tiny-ava ONNX Runtime CPU adapter and exact upstream Persian G2P port.
2. Provision model assets outside Git history; never commit binary weights or fetch them on every short-lived worker run.
3. Pin exact upstream commit/revision, model SHA-256, G2P artifact SHA-256, licenses and attribution in a manifest.
4. Add offline unit tests for Persian normalization, G2P output mapping, sentence splitting, tensor shapes, voice ID 0, speed/pitch bounds and WAV export.
5. Run real inference on a CPU runner and verify output with ffprobe/ffmpeg decode, duration, peak/clipping and non-silent audio checks.
6. Generate three test styles (warm introduction, energetic short-form delivery, serious explanatory delivery) using the same Parisa voice ID and pinned model checksum.
7. Ask the user to listen and approve before declaring this voice the permanent Parisa identity.
8. Only after approval, connect a TTS task to the owner-scoped Telegram -> Neon queue -> B2 media registration flow and the existing MUX pipeline.

## Deployment and safety gates

- No model download in Render startup and no optional TTS dependency in the web-service requirements.
- No paid API fallback, no GPU assumption, no automatic merge, and no Production deploy.
- Current GitHub Actions worker is short-lived; it is not a persistent model cache. A reliable model asset strategy or persistent worker is required before enabling routine TTS.
- Do not label any generated sample as the approved Parisa voice before the user auditions it.
