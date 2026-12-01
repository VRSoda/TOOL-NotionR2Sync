# Notion R2 Sync

[English](./README.md) | [日本語](./README.ja.md) | **한국어**

Notion 플레이리스트의 YouTube 영상을 Cloudflare R2에 저장하는 Python 도구예요. 플레이리스트 JSON을 읽고 R2에 없는 영상만 MP4로 내려받아 업로드해요.

```text
Notion → 플레이리스트 JSON API → yt-dlp → Cloudflare R2
```

## 동작

- R2 객체 키는 `videos/{YouTube 영상 ID}.mp4` 형식이에요.
- 같은 영상이 R2에 이미 있으면 다운로드를 건너뛰어요.
- 업로드에 성공하면 로컬 MP4 파일을 삭제하고, 실패하면 파일을 남겨둬요.
- 항목 하나라도 처리에 실패하면 종료 코드 `1`을 반환해요.
- 플레이리스트에서 항목을 삭제해도 R2의 영상은 삭제하지 않아요. 이미 저장된 영상도 갱신하지 않아요.

## 요구 사항

Python 3.11 이상, FFmpeg, Node.js 22 이상, R2 버킷, 해당 버킷의 객체를 읽고 쓸 수 있는 API 인증 정보가 필요해요. Node.js는 YouTube 영상 정보를 가져오는 데 필요한 JavaScript를 실행할 때 사용해요. `yt-dlp[default]`에는 `yt-dlp-ejs`가 포함돼요. 자세한 내용은 [yt-dlp 문서](https://github.com/yt-dlp/yt-dlp#dependencies)를 확인해 주세요.

이 프로그램은 Notion API를 직접 호출하지 않아요. 아래 형식의 JSON을 반환하는 HTTPS API를 별도로 준비해 주세요. 각 영상 주소는 `URL` 속성에 넣어 주세요.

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

## 환경변수

| 변수 | 필수 | 설명 |
| --- | --- | --- |
| NOTION_JSON_URL | 예 | 플레이리스트 JSON API의 HTTPS 주소 |
| R2_ACCOUNT_ID | 예 | Cloudflare 계정 ID |
| R2_ACCESS_KEY | 예 | R2 API Access Key ID |
| R2_SECRET_KEY | 예 | R2 API Secret Access Key |
| R2_BUCKET | 예 | 대상 버킷 이름 |
| DOWNLOAD_DIR | 아니요 | 로컬 저장 경로. 기본값은 `./downloads`예요 |
| TEST_COUNT | 아니요 | 처리할 영상 수의 상한. 기본값 `0`은 전체를 뜻해요 |

[.env.example](./.env.example)은 설정용 템플릿이에요. 프로그램이 `.env` 파일을 자동으로 읽지는 않아요. 실제 값은 프로세스 환경변수로 설정해 주세요. 개인 API 주소나 인증 정보는 소스 코드에 넣지 마세요.

## 로컬 실행

아래 명령은 Windows PowerShell과 Python 3.12를 사용하는 경우예요.

```powershell
git clone https://github.com/Sodanen-Public/TOOL-NotionR2Sync.git
cd TOOL-NotionR2Sync
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

현재 터미널에 환경변수를 설정한 뒤 실행해 주세요. 처음에는 `TEST_COUNT=1`로 확인해 주세요.

```powershell
.\.venv\Scripts\python.exe sync_notion_r2.py
```

정상 처리 시 `0`, 설정·API·다운로드·업로드 실패 시 `1`로 종료해요. 영상별 오류는 민감한 값이 프로그램의 오류 메시지에 포함되지 않도록 예외 종류만 출력해요.
