# Loops Server API Reference (loops-server on 185.55.240.110:8080)

Source code: https://github.com/joinloops/loops-server

## Key API Endpoints (from routes/api.php + web.php)

### Health
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/api/ping` | No | Health check |
| GET | `/api/health` | No | Health check |

### Feed
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/api/web/feed` | No | Public feed (paginated, cursor-based) |
| GET | `/api/v0/feed/for-you` | Yes | Personalized For You feed |
| GET | `/api/v1/feed/for-you` | Yes | Same |
| GET | `/api/v1/feed/local` | Yes | Local feed |
| GET | `/api/v1/feed/following` | Yes | Following feed |
| GET | `/api/v1/feed/account/{id}/cursor` | Throttled | Account feed by ID |

### Video CRUD
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/api/v1/video/{id}` | Throttled | Video detail |
| POST | `/api/v1/studio/upload` | Yes | Upload video (multipart) |
| POST | `/api/v1/studio/duet/upload` | Yes | Upload duet |
| POST | `/api/v1/video/edit/{id}` | Yes | Edit video |
| POST | `/api/v1/video/delete/{id}` | Yes | Delete video |
| POST | `/api/v1/video/like/{id}` | Yes | Like video |
| POST | `/api/v1/video/unlike/{id}` | Yes | Unlike |
| POST | `/api/v1/video/bookmark/{id}` | Yes | Bookmark |
| POST | `/api/v1/video/unbookmark/{id}` | Yes | Unbookmark |

### Comments
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/api/v1/video/comments/{id}` | Yes | Add comment |
| POST | `/api/v1/video/comments/reply/edit/{id}` | Yes | Edit reply |
| POST | `/api/v1/video/comments/edit/{id}` | Yes | Edit comment |
| POST | `/api/v1/comments/like/{vid}/{id}` | Yes | Like comment |
| POST | `/api/v1/comments/unlike/{vid}/{id}` | Yes | Unlike comment |
| POST | `/api/v1/comments/delete/{vid}/{id}` | Yes | Delete comment |
| GET | `/api/v1/video/comments/{vid}/hidden` | Yes | Hidden comments |

### Studio (Creator Dashboard)
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/api/v1/studio/posts` | Yes | User's posts |
| GET | `/api/v1/studio/playlist-posts` | Yes | Videos available for playlists |
| POST | `/api/v1/studio/playlists` | Yes | Create playlist |
| GET | `/api/v1/studio/analytics/views` | Yes | View analytics |
| GET | `/api/v1/studio/analytics/comments` | Yes | Comment analytics |
| GET | `/api/v1/studio/analytics/followers` | Yes | Follower analytics |
| GET | `/api/v1/studio/analytics/likes` | Yes | Like analytics |
| GET | `/api/v1/studio/analytics/summary` | Yes | Summary stats |

### Auth / Registration
| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/auth/register/email` | Send verification email |
| POST | `/api/v1/auth/register/email/verify` | Verify email |
| POST | `/api/v1/auth/register/username` | Claim username |
| POST | `/api/v1/auth/register/verify-age` | Age verification |
| POST | `/api/login` | Web login (CSRF-protected) |
| POST | `/api/v1/auth/2fa/verify` | 2FA verification |

### Admin
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/admin/settings` | Get all settings (admin) |
| POST | `/api/v1/admin/settings` | Update settings (admin) |
| GET | `/api/v1/admin/dashboard` | Admin dashboard data |

### Upload Implementation (VideoController::store)
```
POST /api/v1/studio/upload
Headers: Authorization: Bearer <token> (required)
         Content-Type: multipart/form-data
Fields:
  - video: File (required, multipart file upload)
  - description: string (caption)
  - is_sensitive: boolean
  - comment_state: int (0=default, 4=allowed)
  - can_download: boolean
  - can_duet: boolean
  - can_stitch: boolean
  - alt_text: string
  - contains_ai: boolean
  - contains_ad: boolean
  - lang: string (e.g. 'en', 'ko')

Response: 200 with video object on success
```
Video is stored on S3 under `videos/{profile_id}/{video_id}/`. 300s timeout.

## Web Routes (SPA)
- `/login` — Login page
- `/register` — Registration (disabled when `registration_mode: closed`)
- `/admin` — Admin panel
- `/studio/upload` — Upload page
- `/@{username}` — User profile
- `/v/{hashId}` — Video permalink
- All other routes → SPA catch-all (Vue Router)
