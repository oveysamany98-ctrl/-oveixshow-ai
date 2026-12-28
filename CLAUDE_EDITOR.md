# Claude edit-planning integration

The optional `claude_editor.py` module calls Anthropic's Messages API and requests a schema-constrained JSON edit decision list. The planner accepts metadata and a transcript for clips uploaded by the project owner, validates every selected clip index and in/out point against the verified source duration, and returns a normalized plan.

## Required Render environment variables

- `ANTHROPIC_API_KEY`: Anthropic API key, stored only as a secret.
- `ANTHROPIC_MODEL`: exact model ID available to the account. No model is hard-coded or guessed.

No Claude request is made during startup or CI. A request only occurs when the application explicitly calls `create_edit_plan`; API usage may incur charges. Missing configuration fails closed with a clear error.

## Current scope

This module is an edit-decision planner, not a video renderer. It does not yet inspect raw video frames, transcribe audio, or apply its edit decisions to FFmpeg. The existing FFmpeg worker continues to render the basic rough cut. The next integration stage is verified media probing/transcription, a user-approved Claude planning action, and a safe EDL-to-FFmpeg renderer.

The request uses Anthropic's Messages API and `output_config.format` structured JSON output. Numeric timing bounds are validated locally because the API's structured-output schema does not support numerical constraints.
