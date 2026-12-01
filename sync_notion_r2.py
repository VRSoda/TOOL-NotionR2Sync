import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import boto3
import requests
import yt_dlp
from botocore.config import Config
from botocore.exceptions import ClientError


@dataclass(frozen=True)
class Settings:
    notion_json_url: str
    account_id: str
    access_key: str
    secret_key: str
    bucket: str
    download_dir: Path
    test_count: int

    @classmethod
    def from_env(cls):
        names = ("NOTION_JSON_URL", "R2_ACCOUNT_ID", "R2_ACCESS_KEY", "R2_SECRET_KEY", "R2_BUCKET")
        values = [os.environ.get(name, "").strip() for name in names]
        missing = [name for name, value in zip(names, values) if not value]
        if missing:
            raise ValueError("Missing environment variables: " + ", ".join(missing))
        url = urlsplit(values[0])
        if url.scheme != "https" or not url.hostname or url.username or url.password:
            raise ValueError("NOTION_JSON_URL must be an HTTPS URL without embedded credentials.")
        if not re.fullmatch(r"[a-fA-F0-9]{32}", values[1]):
            raise ValueError("R2_ACCOUNT_ID must contain 32 hexadecimal characters.")
        limit = int(os.environ.get("TEST_COUNT", "0"))
        if limit < 0:
            raise ValueError("TEST_COUNT must be zero or positive.")
        return cls(*values, Path(os.environ.get("DOWNLOAD_DIR", "./downloads")), limit)


def get_notion_playlist(settings):
    response = requests.get(settings.notion_json_url, timeout=(10, 60))
    response.raise_for_status()
    data = response.json()
    if not isinstance(data, dict) or not isinstance(data.get("items"), list):
        raise ValueError("Playlist JSON must contain an items array.")
    return data["items"]


def extract_video_id(url):
    if not isinstance(url, str):
        return None
    try:
        parsed = urlsplit(url)
        if parsed.scheme not in ("https", "http"):
            return None
        if parsed.hostname == "youtu.be":
            value = parsed.path.strip("/")
        elif parsed.hostname in ("youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com"):
            if parsed.path == "/watch":
                value = parse_qs(parsed.query).get("v", [""])[0]
            else:
                match = re.fullmatch(r"/(?:shorts|embed)/([^/]+)/?", parsed.path)
                value = match.group(1) if match else ""
        else:
            return None
        return value if re.fullmatch(r"[A-Za-z0-9_-]{11}", value) else None
    except ValueError:
        return None


def download_video(video_id, settings):
    settings.download_dir.mkdir(parents=True, exist_ok=True)
    target = settings.download_dir / f"{video_id}.mp4"
    options = {
        "format": "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]",
        "outtmpl": str(settings.download_dir / f"{video_id}.%(ext)s"),
        "merge_output_format": "mp4",
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "socket_timeout": 30,
        "js_runtimes": {"node": {}},
    }
    with yt_dlp.YoutubeDL(options) as downloader:
        downloader.download([f"https://www.youtube.com/watch?v={video_id}"])
    if not target.is_file():
        raise FileNotFoundError("Expected MP4 output was not created.")
    return target


def get_r2_client(settings):
    return boto3.client(
        "s3",
        endpoint_url=f"https://{settings.account_id}.r2.cloudflarestorage.com",
        aws_access_key_id=settings.access_key,
        aws_secret_access_key=settings.secret_key,
        region_name="auto",
        config=Config(signature_version="s3v4", connect_timeout=10, read_timeout=60),
    )


def check_r2_exists(client, bucket, object_key):
    try:
        client.head_object(Bucket=bucket, Key=object_key)
        return True
    except ClientError as error:
        if str(error.response.get("Error", {}).get("Code")) in ("404", "NoSuchKey", "NotFound"):
            return False
        raise


def run_sync(settings):
    items = get_notion_playlist(settings)
    client = get_r2_client(settings)
    seen = set()
    processed = uploaded = skipped = failed = 0
    for item in items:
        if settings.test_count and processed >= settings.test_count:
            break
        props = item.get("properties", {}) if isinstance(item, dict) else {}
        video_id = extract_video_id(props.get("URL")) if isinstance(props, dict) else None
        if not video_id or video_id in seen:
            continue
        seen.add(video_id)
        processed += 1
        key = f"videos/{video_id}.mp4"
        try:
            if check_r2_exists(client, settings.bucket, key):
                skipped += 1
                continue
            path = download_video(video_id, settings)
            client.upload_file(str(path), settings.bucket, key, ExtraArgs={"ContentType": "video/mp4"})
            uploaded += 1
            try:
                path.unlink()
            except OSError:
                print("Upload succeeded, but the local file could not be removed.", file=sys.stderr)
        except Exception as error:
            failed += 1
            print(f"Item {processed} failed ({type(error).__name__}).", file=sys.stderr)
    print(f"Processed: {processed}; uploaded: {uploaded}; skipped: {skipped}; failed: {failed}")
    return 1 if failed else 0


def main():
    try:
        settings = Settings.from_env()
    except ValueError as error:
        print(f"Configuration error: {error}", file=sys.stderr)
        return 1
    try:
        return run_sync(settings)
    except Exception as error:
        print(f"Sync failed ({type(error).__name__}). Check configuration and service availability.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
