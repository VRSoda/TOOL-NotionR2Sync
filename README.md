# Notion R2 Sync

**English** | [日本語](./README.ja.md) | [한국어](./README.ko.md)

A Python tool that saves YouTube videos from a Notion playlist to Cloudflare R2. It reads playlist JSON, downloads videos as MP4, and uploads only those missing from R2.

```text
Notion → Playlist JSON API → yt-dlp → Cloudflare R2
```

## How it works

- R2 object keys use the format `videos/{YouTube video ID}.mp4`.
- Videos already stored in R2 are skipped.
- Local MP4 files are deleted after a successful upload and retained if the upload fails.
- The process exits with code `1` if any item fails.
- Removing an item from the playlist does not delete it from R2. Existing videos are not updated.

## Requirements

You need Python 3.11 or later, FFmpeg, Node.js 22 or later, an R2 bucket, and API credentials with permission to read and write objects in that bucket. Node.js runs JavaScript required for YouTube extraction. `yt-dlp[default]` includes the `yt-dlp-ejs` dependency. See the [yt-dlp documentation](https://github.com/yt-dlp/yt-dlp#dependencies) for details.

This tool does not call the Notion API directly. Provide an HTTPS endpoint that returns JSON in this format. Put each video's address in the `URL` property.

```json
{
  "items": [
    {
      "properties": {
        "URL": "https://www.youtube.com/watch?v=XXXXXXXXXXX"
      }
    }
  ]
}
```

## Environment variables

| Variable | Required | Description |
| --- | --- | --- |
| NOTION_JSON_URL | Yes | HTTPS URL of the playlist JSON API |
| R2_ACCOUNT_ID | Yes | Cloudflare account ID |
| R2_ACCESS_KEY | Yes | R2 API Access Key ID |
| R2_SECRET_KEY | Yes | R2 API Secret Access Key |
| R2_BUCKET | Yes | Target bucket name |
| DOWNLOAD_DIR | No | Local download directory; defaults to `./downloads` |
| TEST_COUNT | No | Maximum videos to process; defaults to `0` for all videos |

[.env.example](./.env.example) is a configuration template. The program does not load `.env` files automatically. Set the values as process environment variables. Keep personal API URLs and credentials out of the source code.

## Run locally

The following commands use Windows PowerShell and Python 3.12.

```powershell
git clone https://github.com/Sodanen-Public/TOOL-NotionR2Sync.git
cd TOOL-NotionR2Sync
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Set the environment variables in the current terminal before running the tool. Start with `TEST_COUNT=1`.

```powershell
.\.venv\Scripts\python.exe sync_notion_r2.py
```

The exit code is `0` on success and `1` for configuration, API, download, or upload failures. Per-video errors report only the exception type to keep sensitive values out of application error messages.
