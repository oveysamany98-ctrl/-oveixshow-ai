# Parisa TTS model comparison

This isolated CI experiment runs on the Draft PR branch only. It does not change Render requirements, the production worker, Telegram queues, B2, or the selected production voice.

## Identical test text

سلام بچه‌ها! حالتون چطوره؟ خوش اومدین به اویکس‌شو. من پریسا هستم و امروز قراره با هم یه موضوع جالب و متفاوت رو بررسی کنیم. پس تا آخر ویدیو کنارم بمونین!

## Models and licences

- **tiny-ava v2** — CC BY 4.0; commercial use with required attribution.
- **Ava-82M v0.2.0** — Apache-2.0; single-speaker Persian model.
- **Cilla Lite v1** — default CC BY-NC 4.0; commercial use prohibited under free terms. This monetizable channel must not use it without a purchased Pro/Max licence. It is excluded by default. Manual workflow opt-in requires an owner attestation of an existing commercial licence and a Hugging Face token with gated access. Automation never purchases a licence or accepts gated terms.

## Outputs

GitHub Actions generates:
- parisa-tiny-ava-v2.wav
- parisa-ava-82m.wav
- comparison-report.md
- comparison-report.json

Cilla is generated only on a manual run when the owner already holds the commercial licence and has approved gated access.

## Metrics and pronunciation review

The report includes duration, sample rate, channels, PCM subtype, peak, RMS, model-load time, synthesis time and real-time factor. It also uses Whisper tiny multilingual on CPU to produce a rough Persian back-transcription and WER/CER proxy. tiny-ava includes Persian G2P phoneme chunks. Ava's public API does not expose the final phoneme sequence, so no phoneme transcript is invented. The Ava package is pinned to its published 0.2.0 wheel; the resolved model repository revision is recorded in the report because its public loader resolves the repository model ID.

ASR WER/CER is only a rough intelligibility/pronunciation proxy and can itself make recognition errors. No MOS or human-naturalness score is claimed. Technical WAV checks are not measures of naturalness. Human listening must compare word accuracy, ezafe, natural pauses, stress, pitch variation and conversational warmth. No model is approved as Parisa's permanent voice by a passing CI run.

## Safety

CPU-only GitHub-hosted runner; no GPU or paid API. Model assets are cached by GitHub Actions and artifacts expire; this is not a persistent production worker disk. Optional dependencies stay outside Render web-service requirements. No merge, Production deploy, or production TTS activation.
