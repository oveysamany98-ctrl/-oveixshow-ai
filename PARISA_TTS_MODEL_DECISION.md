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

The initial sherpa-onnx Matcha + Vocos prototype has now been replaced on this PR branch by a dedicated tiny-ava v2 ONNX Runtime CPU adapter. The replacement does not use sherpa-onnx or Vocos.

tiny-ava's inference contract differs from sherpa Matcha:
- G2P text -> phoneme representation -> IPA/symbol IDs and stress values.
- ONNX inputs: `tokens`, `stress`, `voice`, `speed`, `pitch_shift`, `pitch_range`.
- ONNX output: `audio` at 24 kHz.
- One utterance at a time; split long narration into sentence/clause chunks.
- The upstream browser worker is a useful reference for exact normalization, G2P encoding/decoding, symbol table and tensor names. Port and test it in Python with ONNX Runtime CPU; do not approximate the phoneme mapping.

## Implementation status on this PR

- Replaced the Matcha adapter with tiny-ava v2 ONNX Runtime CPU inference.
- Ported the upstream Persian frontend: ByT5 UTF-8 byte IDs, greedy G2P encoder/decoder, repr1-to-IPA, zh digraph, ezafe, stress, punctuation, and 84-symbol token IDs.
- CPUExecutionProvider is explicitly selected; no GPU provider or model download is used.
- Parisa voice ID is fixed to 0; output is 24 kHz mono PCM-16 WAV.
- Unit tests cover normalization, byte round-trip, symbol table, zh/stress mapping, chunking, punctuation, and a mocked G2P tensor/greedy-decoder contract.
- The current adapter deliberately rejects Latin-script words rather than silently mispronouncing them; English lexicon/code-switching is not yet ported.

## Required next implementation steps

1. Provision the four binary/metadata assets outside Git history; never commit binary weights or fetch them on every short-lived worker run.
2. Run real ONNX inference on a CPU worker with the exact model and G2P files; verify WAV decode, duration, peak, non-silence and Persian pronunciation.
3. Generate three test styles (warm introduction, energetic short-form delivery, serious explanatory delivery) using the same Parisa voice ID and pinned model checksum.
4. Ask the user to listen and approve before declaring this voice the permanent Parisa identity.
5. Only after approval, connect a TTS task to the owner-scoped Telegram -> Neon queue -> B2 media registration flow and existing MUX pipeline.

## Deployment and safety gates

- No model download in Render startup and no optional TTS dependency in the web-service requirements.
- No paid API fallback, no GPU assumption, no automatic merge, and no Production deploy.
- Current GitHub Actions worker is short-lived; it is not a persistent model cache. A reliable model asset strategy or persistent worker is required before enabling routine TTS.
- Do not label any generated sample as the approved Parisa voice before the user auditions it.


## Upstream asset pinning

The frontend source was inspected at upstream repository commit 188fd27c7df8a3672f06ccc172885916256b87e6. The G2P encoder Git blob is 4552ee4941dd67ff3e4adb26e5c47787cd947b21 (3,459,754 bytes); the G2P decoder Git blob is 29d7ef2f6c8ca944d9ad655625e1d194a3b757a2 (5,305,604 bytes). These are Git blob object IDs, not SHA-256 digests; the persistent-worker provisioning step must independently compute and store SHA-256 for both downloaded binaries before use. The v2 TTS ONNX SHA-256 is pinned above.

The implementation is Persian-only at this stage. Although tiny-ava v2 supports English, the upstream English lexicon path has not been ported into this Python adapter, so Latin text is rejected intentionally.
