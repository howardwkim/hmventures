# /// script
# requires-python = ">=3.10"
# dependencies = ["boto3"]
# ///
"""Upload one media file to the miho-partners R2 bucket; print its stable public URL.

Buffer fetches media when a post PUBLISHES (possibly days after creation), so it
needs a public URL that does not expire. This bucket serves exactly that. Objects
auto-delete after 30 days — never schedule a post past that horizon.

Credentials: MIHO_R2_ACCESS_KEY_ID, MIHO_R2_SECRET_ACCESS_KEY and MIHO_R2_ENDPOINT,
read from env vars, <skill>/.env, or ./.env — same pattern as the ai-visibility-audit
skill. Copy .env.example to .env and paste the values Howard sent. See SETUP-buffer.md.

Usage:
    uv run r2-publish.py <file>

The public URL is printed on stdout (everything else on stderr), so a caller can
capture stdout and get just the link.
"""

import mimetypes
import os
import sys
import uuid
from pathlib import Path

import boto3
from botocore.config import Config

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

BUCKET = "miho-partners"
PUBLIC_BASE = "https://pub-11017657060e42c590e00797c61cd31e.r2.dev"

SKILL_DIR = Path(__file__).resolve().parent.parent


def die(msg: str) -> None:
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(1)


def load_env_var(name: str) -> str:
    """env var first, then <skill>/.env, then ./.env."""
    v = os.environ.get(name, "").strip()
    if v:
        return v
    for p in (SKILL_DIR / ".env", Path.cwd() / ".env"):
        if not p.is_file():
            continue
        for line in p.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("#") or "=" not in line:
                continue
            k, val = line.split("=", 1)
            if k.strip() == name:
                return val.strip().strip("\"'")
    return ""


def client():
    creds = {
        k: load_env_var(k)
        for k in ("MIHO_R2_ACCESS_KEY_ID", "MIHO_R2_SECRET_ACCESS_KEY", "MIHO_R2_ENDPOINT")
    }
    missing = [k for k, v in creds.items() if not v]
    if missing:
        die(
            f"not set: {', '.join(missing)}. Copy .env.example to .env in the skill "
            f"folder ({SKILL_DIR}) and paste the values Howard sent. See SETUP-buffer.md."
        )
    return boto3.client(
        "s3",
        endpoint_url=creds["MIHO_R2_ENDPOINT"],
        aws_access_key_id=creds["MIHO_R2_ACCESS_KEY_ID"],
        aws_secret_access_key=creds["MIHO_R2_SECRET_ACCESS_KEY"],
        # R2 has one logical region; "auto" is the documented value.
        region_name="auto",
        # boto3 >=1.36 sends CRC32 checksums by default and R2 rejects them
        # ("Header 'x-amz-checksum-algorithm' ... not implemented"). These two
        # settings restore the working behaviour. Do not remove them — the
        # failure after a dependency bump looks like a credentials problem.
        config=Config(
            request_checksum_calculation="when_required",
            response_checksum_validation="when_required",
            retries={"max_attempts": 5, "mode": "standard"},
        ),
    )


def main() -> None:
    if len(sys.argv) != 2:
        die("usage: uv run r2-publish.py <file>")
    src = Path(sys.argv[1]).expanduser()
    if not src.is_file():
        die(f"no such file: {src}")

    key = f"{uuid.uuid4().hex[:8]}-{src.name}"
    content_type = mimetypes.guess_type(src.name)[0] or "application/octet-stream"

    size_mb = src.stat().st_size / 1_000_000
    print(f"uploading {src.name} ({size_mb:.1f} MB) -> {BUCKET}/{key}", file=sys.stderr)

    # upload_file does multipart automatically for large videos.
    client().upload_file(
        str(src), BUCKET, key, ExtraArgs={"ContentType": content_type}
    )

    print(f"{PUBLIC_BASE}/{key}")
    print("done. URL is public and auto-deletes in 30 days.", file=sys.stderr)


if __name__ == "__main__":
    main()
