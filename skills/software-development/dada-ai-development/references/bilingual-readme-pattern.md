# Bilingual README with Language Toggle (HTML Anchor Pattern)

A technique for creating GitHub READMEs with two languages side-by-side, using HTML anchor links as a language toggle. No JavaScript needed — GitHub READMEs don't run JS.

## Pattern Overview

```markdown
<div align="center">

# Project Name
**Subtitle**

[badges]

<br>

<!-- Language Toggle Buttons -->
<a href="#en">🇺🇸 <b>English</b></a> &nbsp;·&nbsp; <a href="#ko">🇰🇷 <b>한국어</b></a>

</div>

---

<a id="en"></a>
[English content...]

---

<a id="ko"></a>
[Korean content...]

---

<div align="center">
<a href="#en">🇺🇸 English</a> &nbsp;·&nbsp; <a href="#ko">🇰🇷 한국어</a> &nbsp;·&nbsp; <a href="#">⬆️ Back to Top</a>
</div>
```

## How It Works

1. **Anchor targets**: `<a id="en"></a>` and `<a id="ko"></a>` placed before each language section
2. **Toggle buttons**: `<a href="#en">` links jump to the English section anchor
3. **Both sections visible** — clicking "한국어" scrolls to the Korean section below
4. **Back-to-top**: `<a href="#">` scrolls to the top

## Best Practices

- Place toggle buttons at both **top and bottom** of the README for quick access
- Use **flag emoji + language name** for buttons: `🇺🇸 English`, `🇰🇷 한국어`
- Both language sections should have **identical structure** (same headings, same information) so users find the same content regardless of language
- Keep `<div align="center">` out of the anchor targets to avoid alignment issues on the toggle area
- Badges should be shared at the top (before language sections) to avoid duplication
- Works for any language pair — just change the flag emoji and anchor IDs

## Code structure within sections

Use `<a id="en"></a>` on its own line before a section heading:

```markdown
<a id="en"></a>
<div align="center">

# 🇺🇸 English

</div>

**Intro paragraph in English**

| Feature | Description |
|---------|-------------|
```

Same pattern for Korean with `<a id="ko"></a>`. The `<div align="center">` wrapper around the section header is optional but looks nice.

---

## 🌍 Extension: Google Translate Multi-Language Selector

For projects that need **more than two languages**, use Google Translate buttons instead of anchor-only toggles. Each button links to Google's translation service with a pre-selected target language.

### Pattern Overview

```markdown
## 🌍 Language / 언어

Click any flag to translate this page via Google Translate  
원하는 언어를 클릭하면 Google 번역으로 읽을 수 있습니다

<!-- Row 1 -->
<a href="https://translate.google.com/translate?hl=en&sl=auto&tl=ko&u=URL_ENCODED_REPO_URL">
  🇰🇷 한국어
</a>&nbsp;
<a href="https://translate.google.com/translate?hl=en&sl=auto&tl=my&u=URL_ENCODED_REPO_URL">
  🇲🇲 မြန်မာ
</a>&nbsp;
<a href="https://translate.google.com/translate?hl=en&sl=auto&tl=vi&u=URL_ENCODED_REPO_URL">
  🇻🇳 Tiếng Việt
</a>&nbsp;
<a href="https://translate.google.com/translate?hl=en&sl=auto&tl=es&u=URL_ENCODED_REPO_URL">
  🇪🇸 Español
</a>&nbsp;
<a href="https://translate.google.com/translate?hl=en&sl=auto&tl=ja&u=URL_ENCODED_REPO_URL">
  🇯🇵 日本語
</a>
```

### Google Translate URL format

```
https://translate.google.com/translate?hl=en&sl=auto&tl=<LANG_CODE>&u=<URL_ENCODED_REPO_URL>
```

| Parameter | Purpose | Example |
|-----------|---------|---------|
| `hl` | UI language of the translate toolbar | `en` |
| `sl` | Source language detection | `auto` — auto-detect |
| `tl` | Target language code | `ko`, `my`, `vi`, etc. |
| `u` | Full URL to translate (URL-encoded) | `https%3A%2F%2Fgithub.com%2Fuser%2Frepo` |

### Language codes (for Google Translate)

| Language | Code | Flag |
|----------|------|------|
| Korean | `ko` | 🇰🇷 |
| Burmese (မြန်မာ) | `my` | 🇲🇲 |
| Vietnamese (Tiếng Việt) | `vi` | 🇻🇳 |
| Spanish (Español) | `es` | 🇪🇸 |
| Japanese (日本語) | `ja` | 🇯🇵 |
| Chinese (中文) | `zh-CN` | 🇨🇳 |
| French (Français) | `fr` | 🇫🇷 |
| German (Deutsch) | `de` | 🇩🇪 |
| Thai (ไทย) | `th` | 🇹🇭 |
| Lao (ລາວ) | `lo` | 🇱🇦 |
| Khmer/Cambodian (ភាសាខ្មែរ) | `km` | 🇰🇭 |
| Mexican Spanish (Español MX) | `es-MX` | 🇲🇽 |
| Indonesian (Bahasa Indonesia) | `id` | 🇮🇩 |
| Malay (Bahasa Melayu) | `ms` | 🇲🇾 |

### Shield badges style (prettier than plain text)

Use shields.io to render the language buttons as badges with the Google Translate icon:

```markdown
<a href="https://translate.google.com/translate?hl=en&sl=auto&tl=ko&u=https%3A%2F%2Fgithub.com%2Fkoraussie7%2FDADA-AI">
  <img src="https://img.shields.io/badge/🇰🇷_한국어-555555?style=for-the-badge&logo=googletranslate&logoColor=white&labelColor=4285F4" alt="Korean">
</a>
```

The badge parameters:
- `labelColor=4285F4` — Google Blue background for the flag-label side
- `logo=googletranslate` — Google Translate icon (white)
- `style=for-the-badge` — thick, modern style
- Text after the underscore becomes the clickable button label

### Combined approach: anchors + Google Translate

For maximum accessibility, **combine both patterns**:
1. **Top section**: Google Translate badges (for any language)
2. **Main body**: English and Korean sections with anchor toggles (for the two primary languages)
3. **Bottom**: Both Google Translate links + anchor toggles + Back to Top

This lets users either:
- Click a flag → instant Google Translate of the entire page
- Click EN/KO anchor → jump to the manually written native section

### Full working example

The DADA-AI README at `https://github.com/koraussie7/DADA-AI` uses this exact pattern. See it live for reference.

### Pitfalls
- ⚠️ Always URL-encode the target URL (`https://github.com/user/repo` → `https%3A%2F%2Fgithub.com%2Fuser%2Frepo`)
- ⚠️ Test each link manually — Google Translate may fail silently for unsupported language codes
- ⚠️ Google Translate doesn't work offline / in China without VPN
- ⚠️ The `sl=auto` auto-detects source language; for English-origin docs, `sl=en` is faster
- ⚠️ shields.io badge URLs can be long; keep them on one line or break carefully

## Pitfalls

- ❌ Don't use `<a name="en">` (deprecated HTML) — use `<a id="en">`
- ❌ Don't leave empty lines between `<a id="en">` and the heading — GitHub may not honor the anchor scroll
- ✅ Test anchors locally by opening the raw markdown in a browser before committing
- ⚠️ Tables in each language section should be fully self-contained (don't try to merge them)
- 🔗 Internal anchor links work on GitHub.com, GitHub mobile, and most Markdown renderers
