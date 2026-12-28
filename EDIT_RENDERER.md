# EDL-based FFmpeg renderer

`edit_renderer.py` converts a locally validated edit-decision list into a
silent MP4. It supports 16:9 (1280x720) and 9:16 (720x1280), checks every
segment against verified source durations, and processes one segment at a time
with one FFmpeg thread to limit memory use.

## Current scope

- The caller supplies local paths for user-uploaded clips in the same order
  used to create the edit plan, plus the verified duration of each clip.
- Segment boundaries are checked again before FFmpeg is invoked.
- Each segment is normalized to a consistent frame rate, pixel format, and
  output size before stream-copy concatenation. After concatenation, the complete MP4
  is decoded once more and rejected unless its video/audio streams, measured duration,
  and exact target resolution match the edit plan.
- In 16:9 long-form edits, ordinary main-content and Parisa presenter-video audio are normalized to silence; Parisa's spoken intro, main narration, and optional outro are supplied by the full narration track, while only the approved logo-motion source audio is preserved. In 9:16 edits, a `short_highlight` segment preserves the selected source video's original audio so the Short retains its original sound. Optional narration/subtitles are separate finishing work.
- Licensed background music and final quality review remain separate stages.
- No Claude or other paid API is called by this module.

## Worker integration

The feature branch now includes a `render_edit` media-task type and the
`queue_edit_render` MCP tool. The tool accepts ordered private media IDs and
an EDL object, verifies that every source belongs to the configured Telegram
owner, then places the task in PostgreSQL. The worker downloads those clips
from private B2 storage, probes each source duration with FFmpeg, calls
`render_edit_plan`, uploads the silent result to B2, and records a new media
object and production job. The worker re-checks ownership and the renderer
re-checks all segment bounds; the EDL is never trusted solely because it came
from the queue.

Example EDL shape, with the approved brand opening before the main footage:

```json
{
  "target_aspect_ratio": "16:9",
  "segments": [
    {"purpose": "parisa_on_screen_intro", "clip_index": 0, "start_seconds": 0.0, "end_seconds": 6.0},
    {"purpose": "brand_intro", "start_seconds": 0, "end_seconds": 8.04},
    {"purpose": "main_content", "clip_index": 0, "start_seconds": 6.0, "end_seconds": 8.5},
    {"purpose": "main_content", "clip_index": 1, "start_seconds": 4.0, "end_seconds": 11.0}
  ]
}
```

When an EDL includes that segment, upload the approved MP4 through the
owner-only Telegram media intake, then choose **🎞️ ثبت لوگوموشن** from the
`/media` inline list. Registration verifies the file belongs to the configured
owner, checks that it is an MP4 with 16:9 aspect ratio and a duration within
0.10 seconds of 8.04 seconds, and stores an owner-scoped reference in the
`brand_assets` table. The worker downloads that registered asset only for
renders whose EDL contains a Parisa intro followed by `brand_intro`. No
Render secret or environment-variable change is required.

The feature branch also exposes `plan_and_queue_edit(...)`, which inspects the
owner's private clips, verifies their durations, asks the optional Claude planner
for an EDL, and then queues the same FFmpeg render. This tool is explicitly
guarded by `allow_paid_planner=true`; without that opt-in it returns before
making any Anthropic request. Claude credentials and model configuration are
still required, and no API call is made during startup, CI, or ordinary queue
processing.

Call `queue_edit_render(media_ids=[...], edit_plan={...})` through the
authenticated MCP interface. It queues EDL rendering and can optionally add
an existing narration track and selectable SRT/WebVTT captions. It does not
generate narration or publish to YouTube. Licensed music and human quality
review remain separate stages.
The feature is not active in production until PR #12 is reviewed, merged, and
deployed.

## Integration status

The renderer is connected to a new `render_edit` task in the feature
branch's production worker queue through the authenticated `queue_edit_render`
MCP tool. The existing Telegram `assemble` action still performs a basic
full-clip rough cut; it has not been changed to invent or generate EDLs. The
new integration is not active in production until PR #12 is reviewed, merged,
and deployed.

## Smart-edit analysis foundation

The feature branch also includes `smart_editing.py` and the owner-scoped
`analyze_edit_sources(media_ids=[...])` MCP tool. It downloads only the
configured Telegram owner's video clips to a temporary directory and uses the
bundled FFmpeg executable to extract:

- candidate visual scene-change timestamps;
- detected silence intervals, where an audio stream is available;
- verified duration and frame dimensions.

This is a deterministic, low-resource first stage of the advanced editing
pipeline. It does not call a paid AI service and does not automatically cut
the source footage. Scene changes are not the same as semantic highlights,
and silence may occur during intentional pauses. The result is advisory input
for a later editorial decision layer; dialogue, story continuity, emotion,
and factual context still require transcript/context-aware planning and
quality review.

The next stages can combine these signals with a transcript, storyboard,
music beat grid, and content category to create explainable edit decisions
before FFmpeg renders the final timeline. No new runtime dependency is added.

## Explainable editorial pacing

`editorial_planner.py` turns detected scene-change candidates and silence
edges into advisory shot-boundary suggestions for three pacing profiles:
`calm`, `balanced`, and `energetic`. It favors plausible shot lengths,
prefers scene boundaries over arbitrary cuts, and can gently align candidate
cuts to a BPM value supplied by an upstream editor. It does not detect BPM,
understand story semantics, or modify the source media.

The owner-scoped `analyze_edit_sources` MCP tool now returns these pacing
suggestions alongside the technical clip analysis. Its optional `music_bpm`
argument is only used when a measured BPM is available; zero leaves beat
alignment disabled. Suggestions remain advisory until checked against the
storyboard, transcript, dialogue, and continuity. No paid AI service or new
runtime package is required for this stage.

## Per-shot digital camera movement

EDL segments may opt into `camera_motion` values `none`, `slow_push_in`,
or `slow_pull_out`. The renderer applies a subtle, capped 4.5% digital move
at the output resolution. The pacing suggester assigns restrained push-ins
for selected balanced/energetic shots and leaves calm shots static. Parisa
opening segments and the brand logo motion are deliberately excluded from
these extra moves to preserve identity and the approved brand asset. Unknown
presets are rejected before FFmpeg runs.


### Dialogue-safe cut planning

The deterministic editorial planner accepts optional `protected_intervals` (source-relative `start_seconds` / `end_seconds` pairs). These intervals can represent transcript-timed speech or important actions supplied by an upstream timing source. The planner avoids placing cuts inside protected intervals and prefers their edges when the selected pacing profile allows it. The smart-analysis MCP tool accepts one protected-interval list per source clip through `protected_intervals_by_clip`. This is timing-aware planning, not speech recognition or semantic understanding; callers must supply trustworthy intervals and review the edit.


Subtitle cue integration: `analyze_edit_sources` optionally accepts `subtitle_cues_by_clip`, one list per source clip, with numeric `start_seconds` and `end_seconds` values. Nearby cues (up to a 0.30-second gap by default) are merged into protected speech blocks and passed to the editorial planner. This does not transcribe audio or infer meaning; it uses timestamps supplied by an upstream subtitle/transcription stage. Cue text is not required or stored by this timing helper.

The same MCP tool can instead accept `subtitle_text_by_clip`: one SRT or WebVTT text string per clip (up to 200000 characters each). The parser extracts only cue timestamps, supports comma- or period-based millisecond separators and optional WebVTT cue settings, and discards subtitle wording. Do not supply both subtitle input formats in one request. The parser validates cue bounds and caps the file at 500 cues; the combined protected-interval planner input is capped at 200 intervals per clip. This is timestamp parsing only—no speech recognition or paid transcription service is called.

Telegram smart editing also looks for optional subtitle sidecars already uploaded to the owner's media library. After finishing a clip collection, upload each subtitle file separately with `/upload`; name it with exactly the same filename stem as its video (for example, `scene_01.mp4` and `scene_01.srt`). The Telegram analysis matches stems case-insensitively and accepts only exact SRT/VTT matches—no fuzzy guessing. It considers up to 100 recent owner-owned sidecars, each limited to 200 KB, and uses a matched file's timestamps to protect dialogue intervals. Sidecar files are downloaded privately, checked against the owner and declared size, parsed, and discarded from the temporary workspace. Missing sidecars simply leave that clip on the normal scene/silence analysis path. This feature does not transcribe audio or interpret subtitle wording.

### Storyboard-aware ordering and structural review

A ready Telegram clip collection can be linked to one of the saved scripts with the **📚 اتصال استوری‌بورد** button. The selected script must contain the standard `[STORYBOARD_BEGIN]` / `[STORYBOARD_END]` block and explicit `Scene 01 — 00:00:00–00:00:05` or `صحنه ۱ | ۰۰:۰۰:۰۰ - ۰۰:۰۰:۰۵` headings. The parser validates unique scene IDs, positive time ranges, and the two-hour/200-scene/120 KB bounds. It reports timeline gaps, overlaps, and possible repeated scene descriptions using a lexical similarity heuristic; these are review warnings, not semantic judgments.

For automatic source ordering, name each generated scene clip with its exact scene ID, such as `scene_01.mp4`, `scene_02.mp4`, etc. Matching is case-insensitive and separator-insensitive but never fuzzy. If every storyboard scene maps one-to-one to a unique uploaded video, the analysis reorders the scene clips by storyboard timecode. The separately selected Parisa intro clip is excluded from scene matching and kept first so the existing Parisa-intro/logo-motion builder can preserve the mandatory opening. If even one scene is missing, duplicated, ambiguous, or an extra unlabelled clip remains, the tool reports the mismatch and leaves the collection order unchanged. The resulting EDL remains review-required.

This layer does not understand plot, character identity, visual similarity, factual continuity, or emotional meaning. It validates explicit timeline structure and safe file-to-scene labels only. It does not call Gemini or any paid AI service.

A ready collection can designate one separate video as Parisa's on-screen outro. It is removed from ordinary main-content cuts and appended as the final segment after storyboard-matched footage. The outro must be a distinct owner-owned clip, 1–30 seconds long, and is never inserted into Shorts. If narration is muxed later, the narration must be silent during the logo-motion source-audio interval; those intervals are stored with the intermediate render so a retry cannot bypass the check.

The `analyze_edit_sources` tool now also returns a bounded draft `edit_plan` alongside per-clip analysis. It accepts `target_aspect_ratio` (16:9 or 9:16), combines the per-clip pacing suggestions in the supplied source order, and caps the complete draft at 100 segments. The returned plan is explicitly marked for review and does not insert Parisa's introduction or the logo-motion asset. Pass the reviewed `edit_plan` and the same ordered `media_ids` to `queue_edit_render`.

`queue_edit_render` performs a structural EDL preflight before inserting a task into PostgreSQL. It rejects non-finite timestamps, unsupported segment purposes or camera-motion presets, invalid clip references, and an incorrectly positioned logo motion. The worker repeats validation against actual probed source durations before invoking FFmpeg. This avoids spending worker time or downloading media for structurally invalid plans.

## Validated SRT and WebVTT audio muxing

The final narration/mux stage accepts owner-uploaded SRT or WebVTT subtitle files. The format is detected from the media filename or MIME type and retained on the temporary input so FFmpeg can parse it correctly. Before muxing, cue timestamps are parsed and checked against the rendered video's measured duration; malformed cues and cues extending beyond the video are rejected. The output captions remain a selectable MP4 text track, not burned into the picture. The mux tool is also restricted to media belonging to the configured Telegram owner.

## Narration opening silence guard

When `queue_edit_render` receives narration for a branded 16:9 EDL, it derives
the required opening silence from the Parisa-intro and brand-intro durations.
Before muxing, the worker runs FFmpeg `silencedetect` at -35 dB and requires
the first silence interval to begin at the start of the narration and cover the
entire opening. If speech overlaps Parisa's introduction or the logo motion,
the mux is rejected with `narration_intro_not_silent`. The requirement is stored against the rendered video, so a later manual
`/mux` retry cannot bypass it. Generic videos that were not produced by a
branded EDL retain the default no-opening-silence requirement.
