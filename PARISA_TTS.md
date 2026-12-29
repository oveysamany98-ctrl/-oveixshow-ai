# Parisa Persian TTS — tiny-ava v2 (CPU / ONNX Runtime)

## Selected implementation

The adapter uses tiny-ava v2 with the Persian female Parisa voice (voice_id=0), 24 kHz mono output, and ONNX Runtime CPUExecutionProvider. The Draft EDL worker can extract the spoken section from a linked saved script, generate Parisa's intro and main narration, reserve the exact logo-motion silence, upload the WAV to private B2, and mux it into the rendered MP4. No paid API is used.

The Persian frontend is a Python port of mallahyari/tiny-ava/demo/worker.js:
1. NFC normalization and the upstream Persian/Arabic character map.
2. UTF-8 byte encoding for ByT5 (byte + 3, EOS id 1).
3. ONNX G2P encoder (input_ids, attention_mask) and greedy decoder (decoder_input_ids, encoder_hidden_states, encoder_attention_mask).
4. Upstream repr1-to-IPA conversion, zh digraph, ezafe suffix, stress assignment, punctuation, and the exact 84-symbol v2 table.
5. tiny-ava v2 inference with tokens, stress, voice, speed, pitch_shift, and pitch_range.

The current adapter intentionally rejects Latin-script words instead of silently mispronouncing them. A verified English lexicon frontend can be added separately if bilingual narration is needed.

## Model assets

The external GitHub Actions media-worker workflow restores these three pinned binary files into its runner-local cache directory (outside Git) before processing a task. On a cache miss it downloads and verifies the upstream binaries:
- tiny-ava-v2.onnx — upstream v2 ONNX model (34.4 MB).
- g2p_encoder.onnx — Persian G2P encoder.
- g2p_decoder.onnx — Persian G2P decoder.

The pinned metadata and exact 84-symbol token table are committed as tiny-ava-v2.json in this repository; the adapter loads that file automatically unless PARISA_TTS_MANIFEST overrides it.

Authoritative sources:
- Model card: https://huggingface.co/mehdi-hf/tiny-ava
- Upstream frontend: https://github.com/mallahyari/tiny-ava/blob/main/demo/worker.js
- Upstream project: https://github.com/mallahyari/tiny-ava

The v2 ONNX model SHA-256 is ee49d4f51882cd7acbcd28ce7ace570e47897018d03db410b6b883bcc818bed2. The inspected upstream frontend commit is 188fd27c7df8a3672f06ccc172885916256b87e6. G2P encoder Git blob: 4552ee4941dd67ff3e4adb26e5c47787cd947b21 (3,459,754 bytes); decoder Git blob: 29d7ef2f6c8ca944d9ad655625e1d194a3b757a2 (5,305,604 bytes). These are Git blob IDs, not SHA-256 digests; worker provisioning must calculate and pin SHA-256 for both binaries. Upstream voice IDs are Parisa 0, Mana 2, Maya 3. Model weights are CC BY 4.0; commercial use is allowed with attribution. Product credits must include “Powered by tiny-ava (Mehdi Allahyari / OncillaAI)” and link to the model card. Upstream source code is Apache-2.0; the Persian G2P frontend model is MIT (verify exact asset revision when provisioning).

Do not commit binary model assets or download weights at Render startup. The external worker workflow restores the model files from GitHub Actions cache (subject to eviction/retention), downloads them from pinned upstream sources on a cache miss, verifies all three checksums, and sets PARISA_TTS_MODEL_DIR for that one-task run. This is an ephemeral runner cache, not a permanently attached Render disk; a cache eviction causes a verified re-download. The adapter verifies the v2 model SHA-256 and both G2P Git blob identities.

## Install and run

Install only on the dedicated media worker:

    python -m pip install -r requirements-tts.txt

Set PARISA_TTS_MODEL_DIR to a directory containing the three binary assets, then run:

    python parisa_tts.py --text "سلام، من پریسا هستم و به اویکس‌شو خوش آمدید." --output /tmp/parisa.wav

Optional environment:
- PARISA_TTS_THREADS (1–8, default 2)
- PARISA_TTS_SPEED (0.7–1.4, safe default 1.0)
- PARISA_TTS_PITCH_SHIFT (-0.232–0.232, safe default 0.0; upstream UI maps semitones by 0.058)
- PARISA_TTS_PITCH_RANGE (0.7–1.4, safe default 1.05)
- PARISA_TTS_MODEL, PARISA_TTS_MANIFEST, PARISA_TTS_G2P_ENCODER, PARISA_TTS_G2P_DECODER for explicit asset paths.

## Validation and release gates

- Unit tests do not download model weights.
- The real CPU smoke verifies inference. The Draft EDL flow extracts the linked script's spoken section, splits the Parisa intro from the main narration, pads the intro to the selected intro-clip duration, reserves exactly 8.04 seconds of silence for logo motion, and then combines the voice with the rendered EDL. The generated WAV is stored as an owner-scoped audio media object in B2 before final MP4 mux.
- CPU speed figures published upstream are author-reported, not measurements from our worker.
- The Telegram draft-render callback now requires a linked script and queues its extracted Persian narration with the EDL. The worker generates/registers the narration and automatically runs the existing mux stage.
- The real CPU end-to-end workflow validates script extraction, TTS inference, the intro/logo/main audio timeline, and a final MP4 containing video and AAC audio, with Persian captions burned into video frames only and no embedded subtitle stream. This CI test does not exercise production Neon/B2 credentials or a live Telegram job. Do not merge or enable Production without separate release authorization and a real worker/queue verification.


## Owner-selected evaluation candidate — 2026-12-29

The owner listened to sample 3 and explicitly approved it as Parisa's voice profile on 2026-12-29. The approved profile is `brand_v_override`; the gated one-task worker uses this profile with speed `0.96`, pitch shift `0.02`, and pitch range `1.12`. This approval authorizes use of the profile in code and gated worker configuration, but does not enable the worker, change live Production environment variables, merge a PR, or deploy services.

The tested candidate parameters were:

- Normalization: `brand_v_override`
- tiny-ava v2 voice ID: `0` (Parisa)
- Speed: `0.96`
- Pitch shift: `0.02`
- Pitch range: `1.12`
- Output: 24 kHz mono PCM-16 WAV

These values are the owner-approved Parisa voice configuration. Final real-media staging still needs review of generated narration sync and output quality.


## Draft EDL narration integration

When a Telegram clip collection has a linked saved script and a Parisa intro segment, the draft-render action extracts only section 4 (the full spoken script), excluding storyboard and English visual prompts. New script packages use these structural markers inside the spoken section:

- `[[PARISA_INTRO_BEGIN]]` … `[[PARISA_INTRO_END]]`: spoken channel introduction and topic preview.
- `[[PARISA_MAIN_BEGIN]]` …: main narration, beginning after the logo.

Legacy packages without markers use the first spoken paragraph as the intro and remaining paragraphs as main narration. If the section boundary or intro/main split cannot be established, the render is rejected rather than narrating storyboard prompts.

The intro WAV is padded to the duration of the EDL intro clip. If the spoken intro is longer than that clip by more than 0.20 seconds, the task fails clearly and retains the intermediate video for recovery. An exact 8.04-second silent interval is inserted into the narration WAV for the logo-motion segment; the existing mux validates that interval and mixes the logo asset's own audio underneath it. Main narration follows the logo. The final MP4 burns supplied Persian captions into video frames only; it does not retain a selectable or embedded subtitle stream.

The external GitHub Actions worker caches the pinned TTS assets and installs `requirements-tts.txt` on its ephemeral runner. This does not enable the worker: `MEDIA_WORKER_ENABLED` remains a separate gate, and this Draft change does not alter Production settings or deploy anything.
