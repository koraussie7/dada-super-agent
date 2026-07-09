# tv.usadisk.com GraphQL API Reference

Decompiled from usadiskDownloaderV2.2.0.jar + Playwright network capture (2026-05-26).

## Endpoint

```
POST https://api1.usadisk.com/graphql
Content-Type: application/json
Authorization: Bearer {JWT}
Origin: https://tv.usadisk.com
```

## Auth

Login (JWT token obtained from tv.usadisk.com Next.js app):

```
POST https://api1.usadisk.com/auth/login  (old REST)
            — or —
via tv.usadisk.com → JWT in `__session` cookie and `Authorization` header
```

Stored at `~/.usadisk_api_token.json`:
```json
{"jwt": "eyJ...", "member": {"index": "kooz", "nickname": "kooz1", ...}}
```

## Operations

### GetEpisodes — Search/list episodes
```graphql
query GetEpisodes($tvContentId: ID, $channel: ID, $keyword: String,
                  $fromDate: String, $toDate: String, $offset: Int,
                  $limit: Int, $orderBy: String, $direction: String,
                  $search: Boolean) {
  episodes(tvContentId: $tvContentId, channel: $channel, keyword: $keyword,
           fromDate: $fromDate, toDate: $toDate, offset: $offset,
           limit: $limit, orderBy: $orderBy, direction: $direction,
           search: $search) {
    data {
      index: id
      title
      episodeNumber
      seasonNumber
      isAdult
      releasedAt
      createdAt
      tvContent { title __typename }
      files {
        data {
          index: id
          resolution         # integer: 360, 450, 720, 1080
          storageVolumeId
          fileHash
          name               # filename with quality suffix
          packet
          runtime
          __typename
        }
        __typename
      }
      __typename
    }
    __typename
  }
}
```

### PurchaseItem — Get download URL
```graphql
mutation PurchaseItem($memberId: ID, $fileId: ID, $contentType: String,
                      $skipPurchase: Boolean, $clientVersion: String) {
  purchaseItem(memberId: $memberId, fileId: $fileId,
               contentType: $contentType, skipPurchase: $skipPurchase,
               clientVersion: $clientVersion) {
    url
    code               # 1 = success
    message
    __typename
  }
}
```
Returns a MinIO pre-signed URL. URL format:
`https://s1<NN>.usadisk.com:7027/files/<hash>?response-content-disposition=attachment...`

### GetEpisodeDetail — Episode info + files
```graphql
query GetEpisodeDetail($id: ID) {
  episode(id: $id) {
    index: id
    title
    episodeNumber
    seasonNumber
    releasedAt
    description
    tvContent { title channel __typename }
    files { data { index: id resolution fileHash name runtime __typename } __typename }
    __typename
  }
}
```

### GetMyInfo — Member info
```graphql
query GetMyInfo {
  member {
    index: id
    name
    nickname
    email
    level
    isAdult
    resolution
    provider
    connectedAt
    __typename
  }
}
```

### GetTvChannels — Available categories
```graphql
query GetTvChannels { getChannels { data { index: id name displayName __typename } __typename } }
```

### GetTvContents — Program listing
```graphql
query GetTvContents($channel: ID, $keyword: String, $fromDate: String,
                    $toDate: String, $offset: Int, $limit: Int,
                    $orderBy: String, $direction: String) {
  tvContents(...) { data { index: id title ... } }
}
```

### GetMain — Main page banner/notices
```graphql
query GetMain { banner(type: "main") { content timer } pages(...) { data { ... } } member { index id ... } }
```

### GetContinueWatchings — User watch history
```graphql
query GetContinueWatchings($memberId: ID, $limit: Int) {
  continueWatchings(memberId: $memberId, limit: $limit) { ... }
}
```

### AddClientOpenLogs — Telemetry
```graphql
mutation AddClientOpenLogs($memberId: ID, $type: String, $fileIds: [ID],
                           $episodeId: ID, $movieContentId: ID, $clubPostId: ID) {
  addClientOpenLogs(...) { id __typename }
}
```

## Categories (from ConfigManager)

| Name | Code | Qualities |
|------|------|-----------|
| News 뉴스 | US_NS | 360p, 450p, 720p, 1080p |
| Drama 드라마 | US_DR | 360p, 450p, 720p, 1080p |
| Entertainment 예능 | US_SH | 360p, 450p, 720p, 1080p |
| Current Events 시사 교양 | US_SI | 360p, 450p, 720p, 1080p |

## Old REST Endpoints (possibly deprecated)

- `https://api1.usadisk.com/auth/login` — POST login (old API token)
- `https://api1.usadisk.com/contents/getCategory?type=episodeCategories` — Category listing
