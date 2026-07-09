# External Resources Discovered

> Notable repositories and resources discovered during development sessions that are relevant to DADA-AI / Liberty Reach projects.

## ai-business-skills

**Repo:** `minhnv0807/ai-business-skills`  
**URL:** https://github.com/minhnv0807/ai-business-skills  
**Stars:** ★405 | **License:** MIT | **Updated:** 2026-05-18

### Overview

A collection of **60 production-ready AI marketing skills** (29 Vietnamese + 30 Global) following the [Agent Skills Specification](https://agentskills.io) — the same spec as Hermes Agent skills. Designed for Claude Code, ChatGPT, Gemini & Copilot.

### Relevance

- Uses **SKILL.md + YAML frontmatter** format — identical to Hermes Agent skill structure
- Skills can be installed directly into `.hermes/skills/` or loaded via `skill_manage()`
- Vietnamese market focus (aligns with user's market)
- Covers: marketing strategy, content production, performance analysis, channel operations, personal branding
- 5 agent personas + 15 workflows

### Key Architecture

| Component | Details |
|-----------|---------|
| Foundation | `product-marketing-context` — one-time setup, saves ~70% repetition |
| Skill folders | `skills/<category>/<name>/SKILL.md` + `references/` |
| Clusters | VN (29 skills) + Global (30 skills, 4 regions: US/EU/SEA/LATAM) |
| Variant pattern | Same skill, different region/audience via `variants/` directory |
| Auto-detect | Agents detect which cluster's context `.md` file exists |

### Skill Categories

| Category | Skills | Examples |
|----------|--------|---------|
| Strategy | 5 | Marketing Plan, Campaign Brief, Competitor Research |
| Content | 6 | Video Script, Ad Copy, UGC Brief, Content Calendar |
| Performance | 5 | Audit, Report, Reverse KPI Calculator, A/B Test |
| Operations | 6 | Channel Setup, Landing Page, Email, Data Analysis |
| Personal Brand | 7 | Context, Audit, Repurpose, Sales Funnel |
| Global Marketing | 30 | Regional variants of above for US/EU/SEA/LATAM |

### Installation

```bash
# As Claude Code plugin
/plugin install minhnv0807/ai-business-skills

# Clone + install
git clone https://github.com/minhnv0807/ai-business-skills.git
cd ai-business-skills
./install.sh --global
```

For Hermes Agent, individual `SKILL.md` files can be adapted and loaded via `skill_manage(action='create')`.

---

## headless-dropshipping-starter

**Repo:** `notrab/headless-dropshipping-starter`  
**URL:** https://github.com/notrab/headless-dropshipping-starter  
**Stars:** ★830 | **Language:** TypeScript (Next.js)

### Overview

A headless eCommerce boilerplate using **Next.js + Snipcart + Printful** for print-on-demand dropshipping. Deployed on Vercel.

### Key Architecture

```
Next.js Storefront (Vercel)
  ├── Snipcart (Cart + Checkout + Payment)
  ├── Printful (Fulfillment API)
  └── Tailwind CSS (Styling)
```

### Features

- Real-time shipping prices (via Printful API)
- Secure payments (Snipcart + Stripe)
- Automatic fulfillment (webhook → Printful order)
- Abandoned cart recovery
- One-click deploy to Vercel

### Relevance to DADA-AI

- `references/external-video-linking.md` has similar "approaches A/B/C" pattern
- Printful integration could complement the existing commerce endpoints in `platform_routes.py` (Commerce → `/commerce/analyze`, `/commerce/trending`)
- Could serve as reference architecture if user expands the DADA-AI marketplace features
