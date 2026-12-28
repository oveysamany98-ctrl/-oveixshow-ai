# Parisa Persian TTS — tiny-ava v2 (CPU / ONNX Runtime)

## Selected implementation

The adapter uses tiny-ava v2 with the Persian female Parisa voice (voice_id=0), 24 kHz mono output, and ONNX Runtime CPUExecutionProvider. It runs locally after assets are provisioned. There is no paid API and no automatic model download.

The Persian frontend is a Python port of mallahyari/tiny-ava/demo/worker.js:
1. NFC normalization and the upstream Persian/Arabic character map.
2. UTF-8 byte encoding for ByT5 (byte + 3, EOS id 1).
3. ONNX G2P encoder (input_ids, attention_mask) and greedy decoder (decoder_input_ids, encoder_hidden_states, encoder_attention_mask).
4. Upstream repr1-to-IPA conversion, zh digraph, ezafe suffix, stress assignment, punctuation, and the exact 84-symbol v2 table.
5. tiny-ava v2 inference with tokens, stress, voice, speed, pitch_shift, and pitch_range.

The current adapter intentionally rejects Latin-script words instead of silently mispronouncing them. A verified English lexicon frontend can be added separately if bilingual narration is needed.

## Model assets

Provision these three binary files in a persistent directory outside Git:
- tiny-ava-v2.onnx — upstream v2 ONNX model (34.4 MB).
- g2p_encoder.onnx — Persian G2P encoder.
- g2p_decoder.onnx — Persian G2P decoder.

The pinned metadata and exact 84-symbol token table are committed as tiny-ava-v2.json in this repository; the adapter loads that file automatically unless PARISA_TTS_MANIFEST overrides it.

Authoritative sources:
- Model card: https://huggingface.co/mehdi-hf/tiny-ava
- Upstream frontend: https://github.com/mallahyari/tiny-ava/blob/main/demo/worker.js
- Upstream project: https://github.com/mallahyari/tiny-ava

The v2 ONNX model SHA-256 is ee49d4f51882cd7acbcd28ce7ace570e47897018d03db410b6b883bcc818bed2. The inspected upstream frontend commit is 188fd27c7df8a3672f06ccc172885916256b87e6. G2P encoder Git blob: 4552ee4941dd67ff3e4adb26e5c47787cd947b21 (3,459,754 bytes); decoder Git blob: 29d7ef2f6c8ca944d9ad655625e1d194a3b757a2 (5,305,604 bytes). These are Git blob IDs, not SHA-256 digests; worker provisioning must calculate and pin SHA-256 for both binaries. Upstream voice IDs are Parisa 0, Mana 2, Maya 3. Model weights are CC BY 4.0; commercial use is allowed with attribution. Product credits must include “Powered by tiny-ava (Mehdi Allahyari / OncillaAI)” and link to the model card. Upstream source code is Apache-2.0; the Persian G2P frontend model is MIT (verify exact asset revision when provisioning).

Do not commit binary model assets. Do not download weights at Render startup or on every media-worker invocation. The real CPU smoke workflow downloads from pinned upstream sources once per cache key, verifies checksums, and stores the binaries in the GitHub Actions cache (subject to GitHub cache eviction/retention). This is a CI model cache, not a permanently attached disk on Render. The adapter verifies the v2 model SHA-256 by default. The G2P ONNX assets must also be pinned and checksum-verified in the worker provisioning process.

## Install and run

Install only on the dedicated media worker:

    python -m pip install -r requirements-tts.txt

Set PARISA_TTS_MODEL_DIR to a directory containing the three binary assets, then run:

    python parisa_tts.py --text "سلام، من پریسا هستم و به اویکس‌شو خوش آمدید." --output /tmp/parisa.wav

Optional environment:
- PARISA_TTS_THREADS (1–8, default 2)
- PARISA_TTS_SPEED (0.7–1.4, default 1.0)
- PARISA_TTS_PITCH_SHIFT (-0.232–0.232, default 0.0; upstream UI maps semitones by 0.058)
- PARISA_TTS_PITCH_RANGE (0.7–1.4, default 1.05)
- PARISA_TTS_MODEL, PARISA_TTS_MANIFEST, PARISA_TTS_G2P_ENCODER, PARISA_TTS_G2P_DECODER for explicit asset paths.

## Validation and release gates

- Unit tests do not download model weights.
- The PR's real CPU smoke workflow runs on a GitHub-hosted Linux runner using the three binary assets and committed metadata, verifies a non-silent 24 kHz mono WAV, and uploads the sample as a 7-day artifact. This validates CPU inference but is not yet a persistent always-on worker deployment; listen to the WAV and verify Persian pronunciation before approving the voice.
- CPU speed figures published upstream are author-reported, not measurements from our worker.
- This PR does not add Telegram queue integration, B2 registration, or automated MUX orchestration.
- Do not merge or enable in Production until model smoke testing, pronunciation review, and persistent-worker asset provisioning are complete.


## Approved Draft default profile — 2026-12-28

The owner explicitly finalized `brand_v_override` as the default Parisa TTS configuration for this Draft implementation. Unless overridden by environment variables, narration now uses:

- Normalization: `brand_v_override`
- tiny-ava v2 voice ID: `0` (Parisa)
- Speed: `0.96`
- Pitch shift: `0.02`
- Pitch range: `1.12`
- Output: 24 kHz mono PCM-16 WAV

This is the approved project default, not a claim of independently measured MOS or guaranteed subjective naturalness. These defaults do not enable production processing; persistent model-asset provisioning, end-to-end queue integration and a separate production release authorization remain required.
