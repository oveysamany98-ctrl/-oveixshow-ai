# Daily Shorts Planner

The daily policy is exactly two Shorts, sourced only from long-form videos
produced for that same day. `shorts_planner.py` provides deterministic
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
