# Backblaze B2 setup for Oveixshow

This setup is required before Telegram media intake can store files durably. The application uses the S3-compatible Backblaze B2 API through boto3. It does not create a paid fallback or purchase storage.

## 1. Bucket

Create a bucket named `oveixshow-media` (or use the exact existing bucket name). Keep it **Private**. Record the S3 endpoint shown by Backblaze, for this account:

`https://s3.us-east-005.backblazeb2.com`

## 2. Application key

Create an Application Key restricted to the `oveixshow-media` bucket, with read and write file access. Never use the Master Application Key for the app. Copy the Key ID and Application Key into a secure password manager; do not commit them to GitHub or send them in chat.

## 3. Render environment variables

In Render service `oveixshow-ai` → Environment, add these four variables:

- `B2_ENDPOINT_URL` = `https://s3.us-east-005.backblazeb2.com`
- `B2_KEY_ID` = the restricted Application Key's Key ID
- `B2_APPLICATION_KEY` = the restricted Application Key's Application Key (secret)
- `B2_BUCKET_NAME` = `oveixshow-media`

Do not add the retired `R2_*` variables. Do not paste credentials into this repository or into chat. Save the environment changes only after all four values are entered. Saving environment variables may restart the Render service; do this only after the owner approves deployment.

## 4. Configure bucket CORS

In the Backblaze bucket settings, add a CORS rule that allows the Render upload page to PUT files directly to short-lived presigned URLs:

- Allowed origin: `https://oveixshow-ai.onrender.com`
- Allowed methods: `PUT`, `GET`, `HEAD`
- Allowed headers: `Content-Type`
- Expose headers: `ETag`

Use the bucket's CORS configuration UI. Do not make the bucket public.

## 5. Validation and safe test

A configured app should be tested with a small file first using the private Telegram bot's `/upload` flow. Confirm the upload page completes and that the bot reports successful receipt. Then verify the file appears in the private bucket and in `/media`.

The live Render service still runs the previously deployed code until the owner explicitly approves merging and deployment of the development branch. Do not assume B2 is active just because the code and environment variables have been prepared.

## Costs and limits

Check Backblaze's current free allowance, transaction pricing, and download allowance in the account dashboard before large uploads. Keep usage within the free allowance. No paid upgrade or paid fallback is automatic.
