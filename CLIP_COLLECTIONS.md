# Telegram clip collections

The private Telegram bot now has a button-first clip collection flow.

## User flow

1. Tap **🎞 مجموعه کلیپ‌ها** in the main inline keyboard.
2. The bot creates a new active collection and issues a one-time upload link.
3. Upload one clip, then tap **➕ افزودن کلیپ دیگر** to request another link. Every upload token created while the collection is active is bound to that collection.
4. Tap **📋 نمایش و مرتب‌سازی کلیپ‌ها** to view the received clips.
5. Use the up/down controls to change order or the delete control to remove a clip from the collection.
6. Tap **🏁 پایان دریافت کلیپ‌ها** to mark the collection ready.

## Storage and safety

- Uploaded bytes continue to go directly to the user's private Backblaze B2 bucket through the existing signed-upload flow.
- The database stores collection membership and order; it does not duplicate media files.
- A token is bound to the active collection at token creation. Upload completion verifies the token owner and attaches the new media row only if that collection is still active and belongs to the same Telegram user/chat.
- Starting a new collection closes any prior active collection for that owner/chat.
- This stage organizes and orders source clips. It does not yet create a final edited reaction video or enqueue an assembly job.

## Next stages

- Add a review screen with per-clip preview metadata and explicit confirmation.
- Add a queued rough-cut action using the existing FFmpeg worker.
- Add the reaction/try-not-to-laugh script and virtual-host performance pipeline.
