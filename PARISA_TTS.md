# Parisa Persian TTS — local inference

## Current status

The repository now has a local inference adapter (parisa_tts.py) based on sherpa-onnx Matcha-TTS. It does not call a paid API and does not download model weights at runtime. It is opt-in and fails closed when model assets are missing.

This adapter is not proof that Parisa's final voice has been selected or quality-approved. The project has no owner-provided Parisa voice recording, so voice cloning is not configured. The permanent voice identity rule remains in force: do not claim a stable voice ID until a single female Persian model and speaker are auditioned and approved.

## Model research and selection gate

- mah92/GrainSpeech-FA_EN-16KHz-TTS-Model: documented single-female-voice Persian/English ONNX acoustic model, CPU-oriented and CC0 according to its card. It requires a compatible separate Vocos vocoder and a specific NormalizeText phoneme front end. It is not a self-contained deployable bundle.
- alifthi/persian-TTS: Persian VITS with ONNX, 7 speaker IDs, CPU-compatible ONNX inference and CC-BY-4.0 attribution requirements. The available card does not establish which speaker ID is a suitable female voice; do not guess.
- KEYHAN-A/aava-tts-persian-3b: Persian-only Apache-2.0 model, about 3.78B parameters / 7.59 GB weights. Too heavy to assume suitable for the current low-resource scheduled worker.
- mah92/Zahra-FA_EN-16KHz-Matcha-TTS-Model is referenced by the paired Vocos Matcha model, but its Hugging Face page has no model card. Verify exact files, license, samples and checksums before production use.

No model is silently selected as Parisa. The adapter accepts a locally provisioned Matcha model bundle after provenance, license, sample voice and paired vocoder are verified. Model artifacts are not committed to Git and are not fetched automatically.

## Worker setup

Install only on a dedicated worker with sufficient CPU/RAM and disk:

~~~bash
pip install -r requirements-tts.txt
~~~

Provision a compatible model bundle:

~~~text
<model-dir>/
  acoustic-model.onnx
  vocoder.onnx
  tokens.txt
  espeak-ng-data/
~~~

Set on that worker:
- PARISA_TTS_MODEL_DIR — model bundle directory.
- PARISA_TTS_ACOUSTIC_MODEL — optional acoustic model path override.
- PARISA_TTS_VOCODER — optional paired vocoder path override.
- PARISA_TTS_TOKENS — optional token file path override.
- PARISA_TTS_ESPEAK_DATA — eSpeak-ng data directory.
- PARISA_TTS_SPEAKER_ID — fixed speaker ID, default 0; validate against model.
- PARISA_TTS_SPEED — default 1.0, allowed 0.75–1.25.
- PARISA_TTS_THREADS — default 2, capped at 8.

Local smoke test:

~~~bash
python parisa_tts.py --text "سلام بچه‌ها، خوش اومدین به اویکس‌شو. من پریسا هستم." --output /tmp/parisa-test.wav
~~~

Output is mono PCM-16 WAV with measured duration/sample rate and basic non-empty validation. It can then be registered as the narration input for the existing MUX path. Do not register an unreviewed test voice as the permanent Parisa identity.

## Operational limits

- Do not install optional dependencies on the Render web service.
- The existing GitHub Actions worker is a short-lived CPU runner with no guaranteed persistent model cache; downloading model assets every run is wasteful and may exceed its time/resource budget.
- Keep TTS disabled until a persistent worker has the verified model bundle.
- No paid inference provider, paid API fallback, or automatic cloud upgrade.
- Before connecting generation to the Telegram queue, add owner-scoped text submission, narration output registration in B2/Neon, task status delivery, and a test comparing WAV duration to subtitle coverage.
- Approve the voice by listening to several Persian samples (greeting, energetic delivery, serious delivery, numbers/names) before pinning the model checksum and speaker ID.
