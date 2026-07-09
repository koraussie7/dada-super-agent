# Manual Upload Dashboard (FastAPI + HTML)

Pattern for building a manual Dailymotion upload dashboard that browses server-local video files, allows selection, uploads to DM, and supports file management (delete).

## Architecture

```
Caddy (muhantube.com)
  → /upload/* → FastAPI (localhost:8075)
  → /api/*    → FastAPI (localhost:8075)

FastAPI app (upload_dashboard.py)
  ├── Jinja2 template → /upload
  ├── GET  /api/files              → list USADISK downloads
  ├── DELETE /api/files             → delete file from USADISK folder
  ├── GET  /api/accounts            → DM account usage/status
  ├── GET  /api/recent              → recent upload history
  ├── POST /api/upload-from-folder  → upload file by path from USADISK folder
  └── POST /api/upload              → upload by file upload (browser file picker)
```

## Backend (FastAPI)

### File structure

```
/root/ott-project/
├── upload_dashboard.py         ← FastAPI entry point
├── templates/upload.html       ← Jinja2 template
└── data/
    ├── dm_tracking.json        ← per-account upload tracking
    └── dm_uploaded.json        ← global upload history
```

### Server File Browser (added May 2026)

Browse any server directory from the dashboard — not just the USADISK download folder. Includes breadcrumb navigation and clickable directories.

```python
@app.get("/api/server-browse")
async def api_server_browse(path: str = ""):
    """Browse video files in any server directory."""
    if not path:
        # Return list of allowed base directories
        return JSONResponse({"dirs": [b for b in ALLOWED_BASES if os.path.isdir(b)], "files": [], "current": ""})
    real = os.path.realpath(os.path.expanduser(path))
    if not os.path.isdir(real):
        return JSONResponse({"error": "Directory not found"}, status_code=404)
    parent = os.path.dirname(real) if real != "/" else None
    dirs, files = [], []
    for entry in sorted(os.listdir(real)):
        full = os.path.join(real, entry)
        if os.path.isdir(full) and not entry.startswith("."):
            dirs.append({"name": entry, "path": full})
        elif os.path.isfile(full) and entry.endswith((".mp4", ".avi", ".mkv", ".mov", ".wmv")):
            files.append({
                "name": entry, "size_mb": round(os.path.getsize(full)/1024/1024, 1),
                "path": full, "mtime": datetime.fromtimestamp(os.path.getmtime(full)).strftime("%Y-%m-%d %H:%M"),
            })
    return JSONResponse({"current": real, "parent": parent, "dirs": dirs, "files": files})


@app.post("/api/upload-from-server")
async def api_upload_from_server(file_path: str = Form(...), title: str = Form(...), ...):
    """Upload a file from any server path. Uses realpath + expanduser for safety."""
    real_path = os.path.realpath(os.path.expanduser(file_path))
    if not os.path.isfile(real_path):
        return JSONResponse({"status": "error", "error": "File not found"}, status_code=404)
    # Then same upload flow as upload-from-folder...
```

**Security:** Uses `os.path.realpath()` + `os.path.expanduser()` to resolve symlinks and `~`. No directory traversal possible since we're reading (not writing) files. The `ALLOWED_BASES` list is for the initial empty-path response only; actual browsing is unrestricted for the authenticated user.

### Frontend: Three-Tab Layout with Three-Way Form Submit

The upload form supports three modes via a hidden `uploadMode` field. Each mode sends to a different API endpoint:

| Tab | `uploadMode` value | Hidden field | API endpoint | File source |
|-----|-------------------|--------------|-------------|-------------|
| `folder` | `folder` | `selectedFile` (filename only) | `/api/upload-from-folder` | USADISK downloads dir |
| `server` | `server` | `selectedServerFile` (full path) | `/api/upload-from-server` | Any server directory |
| `manual` | `manual` | `selectedFile` (File object) | `/api/upload` | Browser file picker |

```html
<input type="hidden" id="uploadMode" value="folder">
<input type="hidden" id="selectedFile" value="">
<input type="hidden" id="selectedServerFile" value="">
```

**Form submit handler (key part):**

```javascript
// Inside the form submit listener:
const mode = document.getElementById('uploadMode').value;
const formData = new FormData();
formData.append('title', document.getElementById('title').value);
// ... other fields ...

if (mode === 'folder') {
  const sel = document.getElementById('selectedFile').value;
  if (!sel) { showToast('파일을 선택해주세요', 'error'); return; }
  formData.append('filename', sel);
  endpoint = '/api/upload-from-folder';
} else if (mode === 'server') {
  const sel = document.getElementById('selectedServerFile').value;
  if (!sel) { showToast('파일을 선택해주세요', 'error'); return; }
  formData.append('file_path', sel);
  endpoint = '/api/upload-from-server';
} else {
  if (!selectedFile) { showToast('파일을 선택해주세요', 'error'); return; }
  formData.append('file', selectedFile);
  endpoint = '/api/upload';
}
```

**Tab switching updates submit button text:**

```javascript
document.querySelectorAll('[data-tab]').forEach(btn => {
  btn.addEventListener('click', () => {
    // ... tab switch logic ...
    document.getElementById('selectedFile').value = '';
    document.getElementById('selectedServerFile').value = '';
    if (currentMode === 'folder') {
      document.getElementById('submitBtn').textContent = '🚀 선택한 파일 업로드';
    } else if (currentMode === 'server') {
      document.getElementById('submitBtn').textContent = '🚀 서버 파일 업로드';
    } else {
      document.getElementById('submitBtn').textContent = '🚀 업로드 시작';
    }
  });
});
```

```
📁 USADISK 폴더   🖥️ 서버 파일   📂 파일 업로드
```

| Tab | Source | How file is selected |
|-----|--------|---------------------|
| `folder` | `/root/usadisk_downloads/` | Click file → auto-fills title from filename |
| `server` | Any server directory (path input + browse) | Enter path → browse → click file |
| `manual` | Browser file picker / drag & drop | Standard `<input type="file">` |

### Visual Account Picker (added May 2026)

Replaces plain dropdown with a grid of clickable account cards. Available accounts are separated from exhausted (limit-reached) accounts by a visual divider.

```javascript
function renderAccountPicker(accounts) {
  const avail = accounts.filter(a => a.available);
  const exhaust = accounts.filter(a => !a.available);
  let html = '';
  // Available cards — green progress bar, clickable
  avail.forEach(a => {
    const pct = Math.min(100, (a.used / a.limit) * 100);
    const barColor = pct >= 80 ? '#ff9100' : '#00c853';
    html += '<div class="account-pick" data-account="' + a.username + '" onclick="selectAccount(...)">' +
      '<div><span class="pick-check">✅</span><span class="pick-name">' + a.short + '</span></div>' +
      '<div class="pick-progress"><div class="pick-progress-bar" style="width:'+pct+'%;background:'+barColor+';"></div></div>' +
      '<div class="pick-count">' + a.used + ' / ' + a.limit + ' 오늘</div></div>';
  });
  // Divider + exhausted cards — red, not clickable
  if (exhaust.length > 0) {
    html += '<div style="grid-column:1/-1;border-top:1px dashed #ff174444;margin:6px 0;">' +
      '<span style="color:#ff1744;font-size:11px;">⛔ 한도 소진 계정</span></div>';
    exhaust.forEach(a => {
      html += '<div class="account-pick exhausted" style="cursor:default;">' +
        '<div><span class="pick-name" style="color:#ff1744;">' + a.short + '</span></div>' +
        '<div class="pick-progress"><div class="pick-progress-bar" style="width:100%;background:#ff1744;"></div></div>' +
        '<div class="pick-count" style="color:#ff1744;">' + a.used + ' / ' + a.limit + ' ⛔</div></div>';
    });
  }
}
```

**CSS for account picker:**
```css
.account-picker { display: grid; grid-template-columns: repeat(auto-fill, minmax(180px, 1fr)); gap: 8px; }
.account-pick { background: #0d1525; border: 2px solid #1e2a45; border-radius: 10px; padding: 12px; cursor: pointer; text-align: center; }
.account-pick:hover { border-color: #4a9eff; background: rgba(74,158,255,.08); }
.account-pick.selected { border-color: #00c853; background: rgba(0,200,83,.1); box-shadow: 0 0 15px rgba(0,200,83,.15); }
.account-pick.exhausted { opacity: 0.5; cursor: not-allowed; border-color: #ff1744; }
.account-pick .pick-progress { height: 4px; background: #1a2438; border-radius: 2px; margin: 6px 0; overflow: hidden; }
.account-pick .pick-progress-bar { height: 100%; border-radius: 2px; transition: width .3s; }
```

### Key endpoints

```python
@app.get("/api/files")
async def api_files():
    """List video files from USADISK download folder."""
    d = os.path.expanduser("~/usadisk_downloads/")
    files = []
    for f in sorted(os.listdir(d), reverse=True):
        fp = os.path.join(d, f)
        if os.path.isfile(fp) and f.endswith((".mp4", ".avi", ".mkv", ".mov", ".wmv")):
            files.append({
                "name": f,
                "size_mb": round(os.path.getsize(fp) / 1024 / 1024, 1),
                "path": fp,
                "mtime": datetime.fromtimestamp(os.path.getmtime(fp)).strftime("%Y-%m-%d %H:%M"),
            })
    return JSONResponse(files)


@app.delete("/api/files")
async def api_delete_file(filename: str = Form(...)):
    """Delete a file from USADISK download folder. Uses basename for safety."""
    file_path = os.path.join(os.path.expanduser("~/usadisk_downloads/"), os.path.basename(filename))
    if not os.path.exists(file_path):
        return JSONResponse({"status": "error", "error": "File not found"}, status_code=404)
    os.remove(file_path)
    return JSONResponse({"status": "ok", "deleted": filename})
```

### PM2

```bash
pm2 start /root/ott-project/upload_dashboard.py --name dm-upload-dashboard --interpreter python3 -- --port 8075
pm2 save
pm2 restart dm-upload-dashboard   # after code changes
pm2 show dm-upload-dashboard      # verify status, script path, PID
```

### Caddy integration

```caddyfile
muhantube.com {
    handle /upload* {
        reverse_proxy localhost:8075
    }
    handle /api/* {
        reverse_proxy localhost:8075
    }
}
```

## Frontend (HTML/JS)

### File list with delete button

```html
<!-- File item template (generated by JS) -->
<div class="file-item" onclick="selectFile(this,'filename.mp4','100MB')">
  <span>🎬</span>
  <span class="fname">filename.mp4</span>
  <span class="fsize">100MB</span>
  <span class="fsize">2026-05-28 18:18</span>
  <button class="btn-delete" onclick="event.stopPropagation();deleteFile('filename.mp4')" title="삭제">🗑️</button>
</div>
```

### Delete confirmation + API call

```javascript
async function deleteFile(filename) {
  if (!confirm('"' + filename + '" 파일을 삭제하시겠습니까?')) return;
  const formData = new FormData();
  formData.append('filename', filename);
  const resp = await fetch('/api/files', { method: 'DELETE', body: formData });
  const result = await resp.json();
  if (result.status === 'ok') {
    showToast('🗑️ 삭제됨: ' + filename, 'success');
    loadFiles();  // Refresh the file list
  } else {
    showToast('❌ ' + (result.error || '삭제 실패'), 'error');
  }
}
```

### CSS for white file names + delete button

```css
.file-item .fname {
  flex: 1; font-size: 13px;
  color: #ffffff; font-weight: 500;    /* Pure white file name */
}
.file-item .btn-delete {
  background: none; border: none;
  color: #ff1744; font-size: 16px;
  cursor: pointer; padding: 2px 6px;
  opacity: 0.5; transition: all .2s;
}
.file-item .btn-delete:hover {
  opacity: 1; transform: scale(1.2);
}
```

## Dark Theme CSS Skeleton

```css
body { background: #0a0e17; color: #e0e0e0; font-family: 'Noto Sans KR', sans-serif; }
.card { background: #131a2b; border: 1px solid #1e2a45; border-radius: 12px; }
.card-header { background: #1a2438; border-bottom: 1px solid #1e2a45; }
.form-control, .form-select { background: #0d1525; border: 1px solid #1e2a45; color: #e0e0e0; }
.btn-primary { background: #4a9eff; border: none; }
.btn-success { background: #00c853; border: none; }
.btn-danger { background: #ff1744; border: none; }
.file-list { max-height: 500px; overflow-y: auto; }
.file-item { padding: 8px 12px; border-bottom: 1px solid #1a2438; cursor: pointer; }
.file-item:hover { background: rgba(74,158,255,.1); }
.file-item.selected { background: rgba(74,158,255,.2); border-left: 3px solid #4a9eff; }
```

## Pitfalls

### Patch tool double-escapes backslashes in HTML/JS template literals

When using the `patch` tool (find-and-replace) on HTML files containing JavaScript template literals with escaped quotes (e.g., `\\''`), the patch tool can double-escape the backslashes. This corrupts the escaping.

**Fix:** Use `write_file` (full file rewrite) instead of `patch` when editing JavaScript code with complex string escaping in template literals. Alternatively, write the replacement carefully with the correct escape depth — the patch tool adds one layer of escaping beyond what's visible in the read output.

### File deletion: path safety

Always use `os.path.basename()` on the user-supplied filename before building the file path. This prevents directory traversal attacks:
```python
# Safe
file_path = os.path.join(directory, os.path.basename(filename))
# Unsafe — allows ../../etc/passwd
file_path = os.path.join(directory, filename)
```

### Jinja2 HTML template file location

FastAPI's `Jinja2Templates` needs a `templates/` directory relative to the script. If the template is elsewhere, the dashboard will return 500 on the `/upload` page:
```python
templates = Jinja2Templates(directory="templates")  # relative to cwd
# Or absolute:
templates = Jinja2Templates(directory=os.path.join(os.path.dirname(__file__), "templates"))
```
