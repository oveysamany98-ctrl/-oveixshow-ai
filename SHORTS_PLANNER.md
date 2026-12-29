# Daily Shorts Planner

The daily policy is exactly two Shorts, sourced only from long-form videos
produced for that same day. Both Shorts may come from the same long-form video
or from different same-day long-form videos; two distinct source videos are not required. `shorts_planner.py` provides deterministic
candidate validation and ranking:

- accepts candidate moments with source media ID, start/end time, score (0–100),
  unique candidate ID, and optional Persian hook;
- accepts only 15–60 second moments by default;
- rejects unknown source IDs, duplicate IDs, invalid ranges, and overlapping
  moments from the same source;
- ranks by score and emits two separate 9:16 EDL plans.

This is the planning layer, not an automatic highlight detector. A future
transcription/scene-analysis step must supply timestamped candidates, and the
worker must render each plan then mux its Persian narration/captions. No source
video is downloaded from another creator or reused without permission.

## Worker task contract

The media worker accepts an internal `render_shorts` task payload containing
`media_ids` (the same-day long-form source media IDs, in clip-index order),
`candidates` (the timestamped candidate records above), and an optional
`output_name_prefix`. It validates and ranks the candidates, then renders the
two 9:16 EDLs sequentially through the existing owner-scoped EDL renderer.
Shorts tasks use a single attempt so a partial render is not automatically
duplicated on retry. A failed second render can leave the first rendered media
object available for manual recovery.

The worker stage is connected and the authenticated MCP tool
`queue_daily_shorts_render(media_ids, candidates, output_name_prefix)` validates
owner-scoped same-day source media and queues exactly two outputs. No automatic
highlight detector or user-facing Telegram enqueue action is claimed yet.
Until timestamped candidates are produced by an approved same-day analysis
step, the system fails closed rather than guessing highlight timestamps.


## Storyboard-to-candidate selection

The MCP tool `suggest_daily_shorts_candidates(media_ids, source_timeline_briefs)`
can propose exactly two 15–60 second candidates from explicit final-render
storyboard timecodes. Each source brief is keyed by its same-day source media ID.
The tool verifies the configured Telegram owner, video content type, and
Europe/Istanbul upload date before making one accounted Gemini request. It does
not retry the request or use a paid fallback. Candidate timestamps and scores
are validated by the deterministic planner. The returned timestamps still
require editorial review before passing the exact candidate list to
`queue_daily_shorts_render`.

This is storyboard-timecode selection, not automatic visual/audio highlight
detection. It cannot verify that the final rendered media exactly matches the
supplied timeline.


## Portrait render framing

The EDL renderer now composes 9:16 segments with a blurred, cropped background
and a complete, aspect-preserving foreground image centered on top. This keeps
the full landscape source visible without black letterbox bars or an aggressive
center crop that could cut off faces and important action. The renderer still
produces silent 720×1280 video at 30 fps; narration, subtitles, and audio mix
remain separate stages.


If the second render fails after the first Short has been saved, the task records
the partial output media IDs in its failure result and includes them in the
owner notification for manual recovery. Shorts batch jobs are not automatically
retried, avoiding duplicate first outputs.


## Parisa and logo-motion placement rule

The 8.04-second OVEIX SHOW logo motion is not a universal intro. It may
appear only in a 16:9 long-form edit and only immediately after a dedicated
Parisa introduction segment. The preceding segment must be explicitly marked
as either `parisa_on_screen_intro` (Parisa is visibly on screen and speaks)
or `parisa_voice_intro` (Parisa is not shown, but her spoken introduction is
present). An ordinary clip, a silent intro, or an unmarked segment does not
authorize the logo motion. Shorts and videos with neither Parisa on screen nor
her spoken introduction must omit the logo motion entirely.

This is a fail-closed placement check in the EDL renderer. The renderer keeps
the original audio only for the explicitly marked Parisa introduction and
approved logo-motion segments; ordinary footage receives a normalized silent
stereo track so the segments can be concatenated consistently. A missing audio
stream on a Parisa or logo-motion segment causes rendering to fail rather than
silently producing a logo-only opening. The owner/editor must still verify that
the retained intro audio is actually Parisa's voice.

## Owner-only Telegram manual render

The **✂️ ساخت دو شورت** menu action explains the accepted command formats:

```text
/shortsrender MEDIA_ID START1 END1 START2 END2
/shortsrender MEDIA_ID1 MEDIA_ID2 START1 END1 START2 END2
```

Use the first form when both highlights come from one same-day long-form
video; use the second when each highlight comes from a different same-day
long-form video. Media IDs are obtained from the private `/media` list.
Each range must be 15–60 seconds, and two ranges from one source must not
overlap. The command validates the format and planner constraints before
queueing; the queue function then verifies that every source is a video
uploaded today in Istanbul time and belongs to the configured Telegram owner.
No Gemini request is made. Rendering still requires an available worker, and
the resulting MP4 files require owner playback and quality review.

This is a manual, owner-reviewed selection path—not automatic semantic
highlight detection, transcript analysis, or automatic caption generation.
