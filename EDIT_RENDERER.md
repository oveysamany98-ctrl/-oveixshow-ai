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
  output size before stream-copy concatenation.
- Audio is intentionally omitted. Narration, subtitles, licensed music,
  audio mixing, and final quality review are separate stages.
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

Example EDL shape:

```json
{
  "target_aspect_ratio": "16:9",
  "segments": [
    {"clip_index": 0, "start_seconds": 2.0, "end_seconds": 8.5},
    {"clip_index": 1, "start_seconds": 4.0, "end_seconds": 11.0}
  ]
}
```

Call `queue_edit_render(media_ids=[...], edit_plan={...})` through the
authenticated MCP interface. This queues rendering only; it does not generate
the EDL, call Claude, add narration, or publish to YouTube. The output is
silent and still needs narration/subtitles/music and human quality review.
The feature is not active in production until PR #12 is reviewed, merged, and
deployed.

## Integration status

This is a tested rendering component, not yet connected to Telegram or the
production worker queue. The existing `assemble` task still performs a basic
full-clip rough cut. Wiring EDL rendering into the queue requires a task schema
migration, ownership-scoped source resolution, duration probing, and a review
step before processing. No production behavior changes until that integration
is completed and deployed.
