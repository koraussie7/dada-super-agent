# YouTube API — Reference

## Scope
```
https://www.googleapis.com/auth/youtube.upload
```

## OAuth Setup
Same 6-step Cloud Console process as Blogger (see SKILL.md):
1. Enable **YouTube Data API v3** in project
2. Create Desktop OAuth credentials → download JSON
3. Configure OAuth consent screen → add test user

## Token File Format — Important
Unlike Blogger (pickle), YouTube uploaders using `from_authorized_user_file()` expect **JSON**:

```python
with open("token.json", "w") as f:
    json.dump({
        "token": creds.token,
        "refresh_token": creds.refresh_token,
        "token_uri": creds.token_uri,
        "client_id": creds.client_id,
        "client_secret": creds.client_secret,
        "scopes": creds.scopes,
    }, f, indent=2)
```

## Upload via API
```python
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

service = build("youtube", "v3", credentials=creds)

body = {
    "snippet": {
        "title": "드라마 숏츠 - 명장면",
        "description": "#shorts #kdrama #한국드라마",
        "tags": ["kdrama", "shorts", "한국드라마"],
        "categoryId": "24",  # Entertainment
    },
    "status": {
        "privacyStatus": "public",  # public / unlisted / private
        "selfDeclaredMadeForKids": False,
    },
}

media = MediaFileUpload("short.mp4", chunksize=-1, resumable=True)
request = service.videos().insert(part="snippet,status", body=body, media_body=media)
response = request.execute()
print(f"Uploaded: https://youtube.com/watch?v={response['id']}")
```

## Shorts Best Practices
- Duration: ≤60 seconds (ideally 7-15s)
- Aspect ratio: 9:16 vertical (1080×1920)
- Resolution: 1080×1920 with black padding for non-9:16 source
- Title: include #shorts hashtag
