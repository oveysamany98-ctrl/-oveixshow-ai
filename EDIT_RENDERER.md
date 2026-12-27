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

## Integration status

This is a tested rendering component, not yet connected to Telegram or the
production worker queue. The existing `assemble` task still performs a basic
full-clip rough cut. Wiring EDL rendering into the queue requires a task schema
migration, ownership-scoped source resolution, duration probing, and a review
step before processing. No production behavior changes until that integration
is completed and deployed.
