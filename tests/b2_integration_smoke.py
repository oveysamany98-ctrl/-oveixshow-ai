"""One-object Backblaze B2 smoke test, gated to an explicitly identified staging bucket.

Uses GitHub Actions secrets at runtime and never prints credentials. The test
refuses to connect unless the secret bucket name exactly matches the separately
configured B2_STAGING_BUCKET_NAME repository variable. Only its unique object
key is targeted for upload, verification, and deletion.
"""
from __future__ import annotations

import hashlib
import os
import re
import sys

import boto3
from botocore.client import Config
from botocore.exceptions import ClientError


def is_not_found(exc: ClientError) -> bool:
    response = exc.response
    code = str(response.get("Error", {}).get("Code", ""))
    status = response.get("ResponseMetadata", {}).get("HTTPStatusCode")
    return code in {"404", "NoSuchKey", "NotFound"} or status == 404


def main() -> int:
    required = (
        "B2_ENDPOINT_URL",
        "B2_KEY_ID",
        "B2_APPLICATION_KEY",
        "B2_BUCKET_NAME",
        "EXPECTED_B2_BUCKET_NAME",
        "GITHUB_RUN_ID",
        "GITHUB_RUN_ATTEMPT",
    )
    missing = [name for name in required if not os.environ.get(name)]
    if missing:
        print("B2 smoke test blocked: required staging configuration/metadata are unavailable: " + ", ".join(missing))
        return 2

    bucket = os.environ["B2_BUCKET_NAME"]
    expected_bucket = os.environ["EXPECTED_B2_BUCKET_NAME"]
    if bucket != expected_bucket:
        print("B2 smoke test blocked: configured B2 secret does not match the explicitly approved staging bucket name")
        return 2

    endpoint = os.environ["B2_ENDPOINT_URL"]
    if not endpoint.startswith("https://"):
        print("B2 smoke test blocked: endpoint must use HTTPS")
        return 2
    region_match = re.search(
        r"s3\\.([a-z0-9-]+)\\.backblazeb2\\.com$",
        endpoint.removeprefix("https://").rstrip("/"),
    )
    if not region_match:
        print("B2 smoke test blocked: endpoint must be a regional Backblaze S3 endpoint")
        return 2
    region = region_match.group(1)

    run_id = os.environ["GITHUB_RUN_ID"]
    attempt = os.environ["GITHUB_RUN_ATTEMPT"]
    key = f"integration-tests/telegram-neon-b2/gha-{run_id}-{attempt}/smoke.txt"
    payload = b"OVEIXSHOW isolated B2 integration smoke test. Safe to delete.\\n"
    digest = hashlib.sha256(payload).hexdigest()

    s3 = boto3.client(
        "s3",
        endpoint_url=endpoint,
        aws_access_key_id=os.environ["B2_KEY_ID"],
        aws_secret_access_key=os.environ["B2_APPLICATION_KEY"],
        region_name=region,
        config=Config(signature_version="s3v4"),
    )

    # Never overwrite a pre-existing object, even if a run identifier collides.
    try:
        s3.head_object(Bucket=bucket, Key=key)
    except ClientError as exc:
        if not is_not_found(exc):
            print("B2 smoke test blocked: unable to establish that the unique key is unused")
            return 1
    else:
        print("B2 smoke test blocked: unique test key already exists; no object was changed")
        return 1

    uploaded = False
    verified = False
    return_code = 1
    try:
        s3.put_object(
            Bucket=bucket,
            Key=key,
            Body=payload,
            ContentType="text/plain; charset=utf-8",
            Metadata={"sha256": digest, "purpose": "isolated-integration-smoke"},
        )
        uploaded = True

        head = s3.head_object(Bucket=bucket, Key=key)
        if int(head.get("ContentLength", -1)) != len(payload):
            raise RuntimeError("B2 HEAD returned an unexpected object length")

        response = s3.get_object(Bucket=bucket, Key=key)
        try:
            downloaded = response["Body"].read()
        finally:
            response["Body"].close()

        if downloaded != payload or hashlib.sha256(downloaded).hexdigest() != digest:
            raise RuntimeError("B2 GET content/hash verification failed")
        verified = True
        return_code = 0
    except Exception as exc:  # CI log intentionally excludes request headers/credentials.
        print(f"B2 upload/read verification failed: {type(exc).__name__}: {exc}")
    finally:
        if uploaded:
            try:
                s3.delete_object(Bucket=bucket, Key=key)
                try:
                    s3.head_object(Bucket=bucket, Key=key)
                except ClientError as exc:
                    if not is_not_found(exc):
                        raise
                else:
                    raise RuntimeError("B2 object still exists after delete")
            except Exception as exc:
                print(f"B2 cleanup failed for the one test object: {type(exc).__name__}: {exc}")
                return_code = 1

    if return_code == 0 and verified:
        print(f"B2 smoke test passed: uploaded, HEAD/GET verified, and deleted exactly one object ({len(payload)} bytes).")
        return 0
    print("B2 smoke test did not pass; inspect the job result. No other object keys were targeted.")
    return return_code or 1


if __name__ == "__main__":
    sys.exit(main())
