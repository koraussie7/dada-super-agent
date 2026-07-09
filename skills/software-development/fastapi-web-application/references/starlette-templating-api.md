# Starlette Jinja2Templates — API Quirk Reference

## The Error

```
TypeError: unhashable type: 'dict'
```

### Full Traceback Pattern

```
File "app/main.py", line N, in home
    return templates.TemplateResponse("pages/home.html", context)
File "starlette/templating.py", line 148, in TemplateResponse
    template = self.get_template(name)
File "starlette/templating.py", line 115, in get_template
    return self.env.get_template(name)
File "jinja2/environment.py", line 1016, in get_template
    return self._load_template(name, globals)
File "jinja2/environment.py", line 964, in _load_template
    template = self.cache.get(cache_key)
File "jinja2/utils.py", line 477, in get
    return self[key]
File "jinja2/utils.py", line 515, in __getitem__
    rv = self._mapping[key]
TypeError: unhashable type: 'dict'
```

## Root Cause 1: Wrong Argument Ordering

Starlette's `Jinja2Templates.TemplateResponse()` has signature:

```python
def TemplateResponse(
    self,
    request: Request,       # 1st positional → must be Request object
    name: str,              # 2nd positional → template path string
    context: dict | None,   # 3rd positional → template variables
    ...
)
```

**When you call `templates.TemplateResponse("page.html", {"key": "val"})`:**
- `"page.html"` (string) → passed as `request` — causes type errors downstream
- `{"key": "val"}` (dict) → passed as `name` — used as Jinja2 cache key, dict is unhashable → crash

### Fix

Always pass `request` first:

```python
# ✅
return templates.TemplateResponse(request, "pages/home.html", context)

# ✅ context can omit 'request' — TemplateResponse auto-injects it
context = {"key": "value"}
return templates.TemplateResponse(request, "pages/home.html", context)
```

## Root Cause 2: Jinja2 3.1.6 + Starlette Cache Incompatibility

Even with **correct argument ordering**, the same error can occur with **Jinja2 >= 3.1.6**. The root cause is in Jinja2's `_load_template` method, where `self.cache.get(cache_key)` receives a cache key that Starlette's wrapper constructed incorrectly due to changes in how Jinja2 3.1.6 handles the `globals` parameter.

**This happens even with a single `Jinja2Templates` instance and correct `(request, name, context)` calls.**

### Symptom

- Code uses correct signature: `templates.TemplateResponse(request, "page.html", context)`
- Single shared `Jinja2Templates` instance (not the "multiple instances" pitfall)
- Error still fires on first template load
- Reproducible with a `Mock` request in unit tests

### Fix Option 1: Downgrade Jinja2 (Fragile)

```bash
pip install jinja2==3.1.4
```

Not recommended — locks you to an old Jinja2.

### Fix Option 2: Bypass Starlette Wrapper (Recommended)

Use raw Jinja2 `Environment` + `FileSystemLoader` directly and return `HTMLResponse` instead of going through `Jinja2Templates.TemplateResponse`:

```python
from jinja2 import Environment, FileSystemLoader
from fastapi.responses import HTMLResponse

jinja_env = Environment(loader=FileSystemLoader("/path/to/templates"))

def render(name: str, **context) -> HTMLResponse:
    template = jinja_env.get_template(name)
    html = template.render(**context)
    return HTMLResponse(html)

# Then in routes:
@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return render("index.html", request=request, key="value")
```

This completely bypasses the Starlette wrapper layer that conflicts with Jinja2 3.1.6. The template rendering is identical — Jinja2's `Environment` + `get_template` + `render` is the same underlying code.

### Fix Option 3: Pin jinja2 < 3.1.6 in requirements.txt

```txt
jinja2>=3.0,<3.1.6
```

Only works in projects where you control the dependency versions.

## Shared Instance Pattern

Creating separate `Jinja2Templates` instances in `main.py` AND `routes/pages.py` causes additional issues beyond the Jinja2 version incompatibility:

- Cache key conflicts between instances
- "Already registered" warnings for the `url_for` globals helper
- Environment state divergence (includes work in one but not the other)

### Fix

Create a single shared `app/templates.py`:

```python
# app/templates.py
from pathlib import Path
from fastapi.templating import Jinja2Templates

TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))
```

All files import from it:

```python
from app.templates import templates
```

## Version Context

- **starlette**: 1.3.1 (installed via fastapi 0.137.0+)
- **jinja2**: 3.1.6
- **fastapi**: 0.137.0+

This API changed sometime after Starlette 0.20.x. In older Starlette, `TemplateResponse(name, context)` was the correct call. Always check the installed version.

If both argument ordering is correct AND you're using a single instance but still hitting the error, **jump to Fix Option 2 (raw Jinja2)** — it's the most reliable cross-version solution.
