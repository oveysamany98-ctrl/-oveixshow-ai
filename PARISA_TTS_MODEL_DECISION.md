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
- The Python ONNX Runtime adapter passes NumPy arrays directly to `InferenceSession.run`; it does not rely on the JavaScript-only `ort.Tensor` constructor.
- Real CPU smoke test succeeded twice on GitHub-hosted Ubuntu/Python 3.12 using the three checksum-verified binary assets. The second run restored the model files from GitHub Actions cache and skipped downloads. Latest run produced a 24 kHz mono PCM-16 WAV: 7.88 seconds, 378,284 bytes, peak 0.668, RMS 0.051. The inference code reported 0.341 seconds total measured time and 23.12× real-time factor (model session initialization excluded from that timing).
- The audio passed file decode, finite/non-silent amplitude, sample-rate, channel-count and CPU-provider checks. This is technical validation only; no human listening or pronunciation/voice identity approval has happened.

## Remaining implementation steps

1. Listen to the real CPU smoke WAV and review Persian pronunciation; generate warm, energetic and serious delivery samples for comparison.
2. Decide on a persistent production asset location. The smoke workflow now stores the three verified binaries in GitHub Actions cache, but that cache is eviction-managed and is not an always-on worker disk.
3. After voice approval, connect a TTS task to the owner-scoped Telegram -> Neon queue -> B2 media registration flow and existing MUX pipeline.
4. Add the upstream English lexicon frontend only if mixed-language narration is required.

## Deployment and safety gates

- No model download in Render startup and no optional TTS dependency in the web-service requirements.
- No paid API fallback, no GPU assumption, no automatic merge, and no Production deploy.
- The real-smoke workflow uses GitHub Actions cache to avoid repeated model downloads in CI. Cache retention/eviction is controlled by GitHub; this does not provision a persistent production media worker or a permanent B2 model bucket.
- Do not automatically enable TTS on the current scheduled media worker until a durable production asset strategy and a user-approved voice are in place.
- Do not label any generated sample as the approved Parisa voice before the user auditions it.


## Upstream asset pinning

The frontend source was inspected at upstream repository commit 188fd27c7df8a3672f06ccc172885916256b87e6. The G2P encoder Git blob is 4552ee4941dd67ff3e4adb26e5c47787cd947b21 (3,459,754 bytes); the G2P decoder Git blob is 29d7ef2f6c8ca944d9ad655625e1d194a3b757a2 (5,305,604 bytes). These are Git blob object IDs, not SHA-256 digests; the persistent-worker provisioning step must independently compute and store SHA-256 for both downloaded binaries before use. The v2 TTS ONNX SHA-256 is pinned above.

The implementation is Persian-only at this stage. Although tiny-ava v2 supports English, the upstream English lexicon path has not been ported into this Python adapter, so Latin text is rejected intentionally.

## Real CPU smoke result

Latest GitHub Actions run: https://github.com/oveysamany98-ctrl/-oveixshow-ai/actions/runs/52336977681 (completed successfully; prior successful run: https://github.com/oveysamany98-ctrl/-oveixshow-ai/actions/runs/52336770832). The three upstream files were downloaded and verified: tiny-ava v2 ONNX 36,034,045 bytes (SHA-256 pinned), G2P encoder 3,459,754 bytes (Git blob ID pinned), G2P decoder 5,305,604 bytes (Git blob ID pinned). Output WAV: 24,000 Hz mono PCM-16, 7.88 s, 378,284 bytes; peak 0.668, RMS 0.051. The second run restored all three model binaries from cache (download step skipped). The generated audio is available as the `parisa-tiny-ava-v2-real-cpu-smoke` workflow artifact for seven days. Technical checks passed; subjective audio quality remains unapproved.


## Owner selection and next Draft-only work — 2026-12-28

The channel owner has listened to the comparison and selected **the first sample: tiny-ava v2 (Parisa voice ID 0)** as the sole model to continue developing in this Draft PR. Ava-82M is no longer the active development candidate; Cilla Lite remains excluded under its default non-commercial licence. This selection is not a claim that the voice has passed final naturalness or pronunciation approval.

A new manual/PR CI workflow, `.github/workflows/parisa-tts-delivery-presets.yml`, generates three WAV auditions from the exact same Persian passage using tiny-ava v2 only:
- warm: speed 0.96, pitch shift 0.02, pitch range 1.12
- energetic: speed 1.04, pitch shift 0.06, pitch range 1.22
- calm: speed 0.92, pitch shift -0.02, pitch range 0.92

It verifies the pinned model assets and 24 kHz mono WAV integrity, then uploads WAVs and a technical report as a 14-day Actions artifact. These parameter presets are exploratory listening variants, not proven emotional labels or an automatic quality score. Human review remains required for naturalness, Persian pronunciation, prosody and suitability as Parisa's stable voice.

This work remains on `feature/parisa-persian-tts` / PR #13. No merge, Production deploy, production queue activation, or permanent-worker asset provisioning is authorized by this selection.


## Three-preset Persian ASR audit — 2026-12-28

The Draft delivery-preset workflow completed successfully on run 52344737931:
https://github.com/oveysamany98-ctrl/-oveixshow-ai/actions/runs/52344737931

All three identical-text WAV presets were regenerated and validated. A second-stage pronunciation proxy audit now uses faster-whisper multilingual **small** on CPU/int8 (Persian language forced), rather than the earlier Whisper tiny model.

Results:
| Preset | WER | CER |
|---|---:|---:|
| warm | 0.2500 | 0.0855 |
| energetic | 0.3750 | 0.1197 |
| calm | 0.2500 | 0.1026 |

Warm is the strongest *ASR proxy* in this small test (ties calm on WER and has lower CER); energetic is weaker. This does not prove that warm sounds more natural. Whisper small still makes errors on colloquial Persian and the channel name (e.g. «اویکس‌شو»), so ASR errors may reflect recognizer/orthography limits as well as TTS pronunciation. The report explicitly treats WER/CER as approximate diagnostics, not human listening, MOS, naturalness, prosody, or voice identity.

Next Draft-only improvement:
1. Keep tiny-ava v2 / Parisa voice ID 0 as the selected model.
2. Use warm settings as the initial tuning center, not as an approved permanent preset.
3. Run a narrower controlled sweep around warm speed/pitch settings and inspect the G2P/phoneme output for recurring problem words.
4. Keep the same source text and ASR model across all variants; compare normalized WER/CER and acoustic metrics.
5. Request human listening approval before fixing a permanent Parisa delivery profile.

No production default was changed. No merge, deployment, production worker activation, or permanent asset provisioning was performed.


## Warm-profile controlled tuning sweep — 2026-12-28

The five-way one-factor-at-a-time tuning sweep completed successfully on Draft workflow run 52345182458:
https://github.com/oveysamany98-ctrl/-oveixshow-ai/actions/runs/52345182458

All five 24 kHz mono WAV files passed technical validation and were audited with the same faster-whisper multilingual small / Persian / CPU-int8 setup.

| Variant | Speed | Pitch shift | Pitch range | WER | CER |
|---|---:|---:|---:|---:|---:|
| warm baseline | 0.96 | 0.02 | 1.12 | 0.4062 | 0.1453 |
| warm slower | 0.94 | 0.02 | 1.12 | 0.3438 | 0.1282 |
| warm faster | 0.98 | 0.02 | 1.12 | 0.3125 | 0.1026 |
| warm lower pitch | 0.96 | 0.00 | 1.12 | 0.3438 | 0.1111 |
| warm higher pitch | 0.96 | 0.04 | 1.12 | 0.3125 | 0.0940 |

In this individual run, warm-higher-pitch had the lowest CER and tied warm-faster for lowest WER. However, the previous warm run scored materially better than the repeated warm baseline here. This variation means a single ASR pass is not stable enough to lock a permanent profile. Do not infer naturalness from these metrics.

Next step: repeat warm baseline, warm-faster, and warm-higher-pitch multiple times using identical text and settings, then compare score distributions and acoustic consistency. Human listening is still required before permanent voice approval. No production default was changed; no merge, deployment, or production worker activation occurred.

## Human-audition candidate selected — 2026-12-28

The owner selected the third pronunciation experiment, `brand_v_override`, as the next sample for human listening evaluation only.

- Source workflow run (latest branch commit): https://github.com/oveysamany98-ctrl/-oveixshow-ai/actions/runs/52351018371
- Pull-request workflow confirmation: https://github.com/oveysamany98-ctrl/-oveixshow-ai/actions/runs/52351028352
- Artifact: `parisa-persian-g2p-normalization-comparison` (artifact ID `18074100671`)
- Selected WAV: `parisa-brand_v_override.wav`
- G2P brand pronunciation passed to the model: `oː v eɪ k s`
- This is a provisional audition candidate, not approval of the final Parisa voice, not approval of a permanent delivery profile, and not authorization to activate production TTS.

The owner explicitly requested that the final voice remain unapproved until human listening evaluation is completed.


## Historical voice-profile status — superseded on 2026-12-29

A previous Draft revision recorded `brand_v_override` as the default Parisa profile. That status is superseded by the owner's later clarification: sample 3 is the current **human-audition candidate only**, not final voice approval and not a locked production default.

- Keep tiny-ava v2 / Parisa speaker ID 0 as the selected technical model.
- Keep `brand_v_override` available for explicit audition and comparison workflows only.
- The general adapter and worker defaults use `baseline`, speed 1.0, pitch shift 0.0, and pitch range 1.05 until the owner separately approves a final voice configuration.
- Human approval of pronunciation, naturalness, warmth, pacing, and fatigue remains an independent acceptance gate.
- Keep all work on `feature/parisa-persian-tts` / PR #13. No merge, production deploy, worker activation, or paid generation is authorized by this evaluation choice.

## Owner human review — sample 1 accepted for tone and pauses, not final voice — 2026-12-29

The owner reviewed the regenerated sample 1 from human-audition run 52390860067 and explicitly approved its **tone and pause timing** for continued Draft development.

- Keep the sample 1 warm delivery direction and its 0.28-second sentence gap as the current human-preferred comparison baseline.
- This is a limited listening preference for tone/prosody only. It does **not** approve the voice as final, lock the voice, or authorize changing production defaults.
- Continue pronunciation work separately: inspect actual G2P phoneme output and expand regression coverage for the conservative Persian diacritics lexicon before proposing another audition.
- Keep all further work on `feature/parisa-persian-tts` / PR #13 in Draft. No merge, production deployment, worker activation, or permanent voice selection is authorized.


## Owner final voice approval — sample 3 — 2026-12-29

The owner explicitly confirmed that they listened to sample 3 and approve it as Parisa's voice. This supersedes all earlier audition-only and provisional status notes above.

- Approved model: tiny-ava v2, Parisa voice ID `0`.
- Approved normalization profile: `brand_v_override`.
- Approved delivery settings: speed `0.96`, pitch shift `0.02`, pitch range `1.12`.
- The gated one-task worker configuration may use these settings. The worker remains disabled unless its independent secret/variable gates are satisfied; this approval does not merge or deploy code, rotate credentials, or activate Production processing.
