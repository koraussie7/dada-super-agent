# User Communication Preferences (Korean)

## Core Preference: Execute, Don't Explain Limitations

The user expects you to **actually do** what they ask, not explain why you can't. When blocked:
- Try multiple approaches before reporting failure
- Keep attempts concise — don't narrate each failing strategy
- Report the result, not the journey
- If truly blocked → give exact commands for them to copy-paste, don't ask "what should I do?"

Frustration signals to watch for:
- "너가 거기있는데 그걸 너가못해??" = "You're right there, how can you not do it?" → Means: stop explaining, retry with a different method
- Short one-word responses ("1", "umami") = they want action, not questions
- Repeating the same URL or name = they expected you to already be working on it

## Diagnostic Order for Image/UI Issues

When the user reports image/UI issues, follow this order WITHOUT asking clarifying questions first — just check and fix:

1. **"not found" / 404** → Missing route page (movie/[id]/page.tsx, tv/[id]/page.tsx). Create the files immediately.
2. **"이미지가 깨져있어" (broken images)** → Check if wsrv.nl proxy is used everywhere
3. **"개별 페이지 포스터 이미지만 깨짐" (only poster on detail pages)** → tmdbPoster() needs wsrv.nl proxy at source level

**Key diagnostic clue**: If user says "only on individual pages, not on home/grid" — it's the proxy-at-source issue.

The user prefers Korean, direct commands, execution over explanation.
