# Notion R2 Sync

[English](./README.md) | **日本語** | [한국어](./README.ko.md)

Notionのプレイリストに登録したYouTube動画をCloudflare R2に保存するPythonツールです。プレイリストのJSONを読み込み、R2にない動画だけをMP4形式でダウンロードしてアップロードします。

```text
Notion → プレイリストJSON API → yt-dlp → Cloudflare R2
```

## 動作

- R2のオブジェクトキーは `videos/{YouTube動画ID}.mp4` 形式です。
- R2に保存済みの動画はスキップします。
- アップロードに成功するとローカルのMP4ファイルを削除し、失敗した場合は残します。
- 1件でも処理に失敗すると、終了コード `1` を返します。
- プレイリストから項目を削除しても、R2の動画は削除しません。保存済みの動画も更新しません。

## 必要なもの

Python 3.11以降、FFmpeg、Node.js 22以降、R2バケット、およびそのバケットのオブジェクトを読み書きできるAPI認証情報が必要です。Node.jsはYouTube動画の情報取得に必要なJavaScriptの実行に使います。`yt-dlp[default]` には `yt-dlp-ejs` が含まれます。詳しくは [yt-dlpのドキュメント](https://github.com/yt-dlp/yt-dlp#dependencies) を参照してください。

このツールはNotion APIを直接呼び出しません。次の形式のJSONを返すHTTPS APIを別途用意してください。各動画のURLは `URL` プロパティに指定してください。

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

## 環境変数

| 変数 | 必須 | 説明 |
| --- | --- | --- |
| NOTION_JSON_URL | はい | プレイリストJSON APIのHTTPS URL |
| R2_ACCOUNT_ID | はい | CloudflareのアカウントID |
| R2_ACCESS_KEY | はい | R2 API Access Key ID |
| R2_SECRET_KEY | はい | R2 API Secret Access Key |
| R2_BUCKET | はい | 保存先のバケット名 |
| DOWNLOAD_DIR | いいえ | ローカルの保存先。既定値は `./downloads` |
| TEST_COUNT | いいえ | 処理する動画の上限。既定値の `0` は全件を意味します |

[.env.example](./.env.example) は設定用のテンプレートです。プログラムは `.env` ファイルを自動では読み込みません。値はプロセスの環境変数として設定してください。個人用のAPI URLや認証情報はソースコードに記載しないでください。

## ローカルでの実行

以下はWindows PowerShellとPython 3.12を使う場合のコマンドです。

```powershell
git clone https://github.com/Sodanen-Public/TOOL-NotionR2Sync.git
cd TOOL-NotionR2Sync
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

現在のターミナルで環境変数を設定してから実行してください。最初は `TEST_COUNT=1` で確認してください。

```powershell
.\.venv\Scripts\python.exe sync_notion_r2.py
```

正常終了時は `0`、設定・API・ダウンロード・アップロードの失敗時は `1` を返します。動画ごとのエラーでは、機密情報がアプリケーションのエラーメッセージに含まれないよう、例外の種類だけを表示します。
