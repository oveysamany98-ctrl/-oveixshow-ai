# Telegram clip collections

The private Telegram bot now has a button-first clip collection flow.

## User flow

1. Tap **🎞 مجموعه کلیپ‌ها** in the main inline keyboard.
2. The bot creates a new active collection and issues a one-time upload link.
3. Upload one clip, then tap **➕ افزودن کلیپ دیگر** to request another link. Every upload token created while the collection is active is bound to that collection.
4. Tap **📋 نمایش و مرتب‌سازی کلیپ‌ها** to view the received clips.
5. Use the up/down controls to change order or the delete control to remove a clip from the collection.
6. Tap **🏁 پایان دریافت کلیپ‌ها** to mark the collection ready.
7. In the ready collection, choose one dedicated short clip as **👩‍🎤 معرفی تصویری پریسا** or **🎧 صدای معرفی پریسا**. The selected clip must contain only that introduction (1–30 seconds). Parisa's spoken lines are supplied by the separate narration track; audio from the presenter video clip is muted during final mixing.
8. Optionally choose a different dedicated clip as **🎬 پایان تصویری پریسا**. It must contain only Parisa's closing visual (1–30 seconds); it is appended after all main-content footage. Its source audio is muted, and the closing dialogue comes from the narration track. The bot also offers **✖️ حذف پایان تصویری پریسا** to clear that selection.
9. Tap **🧠 تحلیل هوشمند تدوین** to inspect scene changes, silence, and pacing. The bot saves a draft EDL with the selected Parisa intro, the approved 8.04-second logo immediately after it, the main voiceover-only footage, and the optional Parisa outro as the final segment.
10. Upload the complete Persian narration as one audio file via **/upload**. It should contain Parisa's spoken intro, the main voiceover, and the optional spoken outro in timeline order, with silence over the 8.04-second logo-motion segment only. Presenter video audio is muted in the EDL.
11. After the collection is ready, use **/upload** (not **➕ افزودن کلیپ**) to upload the approved OVEIX SHOW logo-motion MP4 as a separate library asset. Open **/media** and tap **🎞️ ثبت لوگوموشن** beside that file. The bot verifies 8.04-second duration and 16:9 aspect ratio, then registers it for this owner. Once registered, the saved plan can be queued from Telegram. After the EDL output is delivered, run **/mux VIDEO_ID NARRATION_ID [SRT_ID]** to add the complete narration and optional selectable subtitles.
11. Tap **🎬 ساخت مونتاژ اولیه** for the simple rough-cut fallback. The bot prevents duplicate queue submissions for the same collection.

## Storage and safety

- Uploaded bytes continue to go directly to the user's private Backblaze B2 bucket through the existing signed-upload flow.
- The database stores collection membership and order; it does not duplicate media files.
- A token is bound to the active collection at token creation. Upload completion verifies the token owner and attaches the new media row only if that collection is still active and belongs to the same Telegram user/chat.
- Starting a new collection closes any prior active collection for that owner/chat.
- The ready collection can enqueue one owner-scoped, ordered FFmpeg rough-cut assembly job. The queue stores the task ID on the collection to avoid duplicate submissions.
- The rough cut is a basic concatenation/normalization pass, not AI-directed editing, reaction composition, narration, subtitles, or a finished publishable video.

## Current smart-edit boundary

- Smart analysis is available from the ready collection keyboard and persists a draft EDL.
- The user can explicitly designate a dedicated Parisa on-screen or voice-intro clip and may optionally designate a separate on-screen outro clip. The planner places the approved 8.04-second logo-motion segment immediately after the intro and appends the optional outro after all main footage.
- The render action is blocked until the owner uploads and registers the approved logo-motion file from the Telegram media library. Registration verifies duration and aspect ratio and stores an owner-scoped asset reference; no Render secret or environment variable is required.
- It uses FFmpeg scene/silence signals and timing-based dialogue protection; it does not understand narrative meaning or choose semantic highlights.
- When a Parisa intro clip is selected, the draft builder inserts it first and places the approved logo-motion segment immediately after it. An optional, different 1–30 second outro clip is appended last. The renderer rejects a shared intro/outro source clip, a misplaced outro, or an outro in a Short. If no Parisa intro is selected, the logo is not inserted and long-form render remains unavailable.
- The rough-cut action remains a simple concatenation fallback, not a finished publishable edit.


## Marking visible Parisa scenes

After a collection is ready, each clip has a **👩‍🎤 پریسا در این کلیپ دیده می‌شود** toggle. Mark clips that visibly show Parisa in the long-form body; the smart analyzer carries those tags into the EDL as `parisa_on_screen` segments. These segments are rendered without source audio and are included in the pre-render identity QC gate. Unmarked clips remain ordinary topic footage. This tag is separate from the dedicated Parisa intro and outro selections.
