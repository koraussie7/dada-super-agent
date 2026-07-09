# Dailymotion Async Upload Client Pattern

For production-scale uploads, use an async httpx-based client instead of the buggy `dailymotion` SDK (v0.2.5 has `get_access_token()` bug).

## Architecture

```
DailymotionClient (async/httpx)
 ├── get_upload_url()      → Step 2: Get dedicated upload URL
 ├── upload_file()          → Step 3: Multipart upload to DM servers  
 ├── create_video()         → Step 4: Create + publish video
 └── upload_video()         → Full pipeline (steps 2-4)
```

## Async Client Pattern

```python
import httpx, os

class DailymotionClient:
    def __init__(self, client_id, client_secret, username, password, channel_id):
        self.client_id = client_id
        self.client_secret = client_secret
        self.username = username
        self.password = password
        self.channel_id = channel_id
        self.api_base = "https://api.dailymotion.com"
        self._token = None
    
    async def _get_user_token(self):
        """Password grant for upload access."""
        async with httpx.AsyncClient() as client:
            resp = await client.post(f"{self.api_base}/oauth/token", data={
                "client_id": self.client_id,
                "client_secret": self.client_secret,
                "grant_type": "password",
                "username": self.username,
                "password": self.password,
                "scope": "manage_videos",
            })
            data = resp.json()
            self._token = data["access_token"]
            return self._token
    
    async def get_upload_url(self):
        token = self._token or await self._get_user_token()
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{self.api_base}/file/upload",
                headers={"Authorization": f"Bearer {token}"}
            )
            return resp.json()["upload_url"]
    
    async def upload_file(self, file_path, upload_url):
        async with httpx.AsyncClient(timeout=7200) as client:
            with open(file_path, "rb") as f:
                resp = await client.post(
                    upload_url,
                    files={"file": (os.path.basename(file_path), f, "video/mp4")}
                )
            return resp.json()["url"]
    
    async def create_video(self, hosted_url, title, channel="tv",
                          description="", tags=None, private=False):
        token = self._token or await self._get_user_token()
        data = {
            "url": hosted_url, "title": title, "channel": channel,
            "published": True, "private": private,
            "is_created_for_kids": False,
        }
        if tags: data["tags"] = ",".join(tags)
        if description: data["description"] = description
        
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self.api_base}/me/videos",
                headers={"Authorization": f"Bearer {token}",
                         "Content-Type": "application/json"},
                json=data
            )
            if resp.status_code == 403:
                error = resp.json()
                if "upload_limit_exceeded" in str(error):
                    raise RuntimeError("Rate limited - switch to next account")
            resp.raise_for_status()
            return resp.json()
    
    async def upload_video(self, file_path, title, channel="tv",
                          description="", tags=None, private=False):
        """Full pipeline: get URL → upload → create."""
        upload_url = await self.get_upload_url()
        hosted_url = await self.upload_file(file_path, upload_url)
        return await self.create_video(hosted_url, title, channel,
                                       description, tags, private)
```

## Account Rotation

```python
accounts = [
    {"username": "acc1@example.com", "password": "pw1", "channel_id": "xabc1"},
    {"username": "acc2@example.com", "password": "pw2", "channel_id": "xabc2"},
]
current = 0

async def upload_with_rotation(file_path, title):
    global current
    acc = accounts[current % len(accounts)]
    client = DailymotionClient(CLIENT_ID, CLIENT_SECRET, acc["username"], acc["password"], acc["channel_id"])
    try:
        result = await client.upload_video(file_path, title)
        current += 1
        return result
    except RuntimeError as e:
        if "Rate limited" in str(e):
            current += 1  # auto-rotate on limit
            return await upload_with_rotation(file_path, title)
        raise
```

## Pitfalls

1. **httpx timeout**: upload_file needs 2h+ timeout for large files (1.5GB+)
2. **403 on rate limit**: Returns `upload_limit_exceeded` — not a transient error, switch account
3. **Email verification required**: Unverified accounts get 403 on `/me/videos` even with valid token
4. **Same client_id for all accounts**: One API app serves unlimited user tokens — only username/password changes per account
5. **Encoding delay**: After successful upload, DM takes 5-30 min to encode. Video won't appear immediately on the channel.
