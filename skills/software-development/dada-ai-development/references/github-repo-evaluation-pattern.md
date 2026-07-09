# GitHub Repo Evaluation for Business/Monetization

A recurring user pattern: share a GitHub repo URL → ask "이거로 돈벌수있을까" (can I make money with this) → get structured analysis.

## Evaluation Framework

### Phase 1: Quick Stats
- Stars, forks, watchers, open issues
- Language, license, last commit date
- Description + README quality

### Phase 2: Architecture Review
- Code structure (dir listing, key files, imports)
- Tech stack (frontend/backend/DB/deployment)
- Actual substance vs. README hype (check the real code)
- Test coverage and CI/CD setup

### Phase 3: Monetization Analysis

| Type | Example | Path |
|------|---------|------|
| **SaaS** | Open-mythos (trading) | 구독형 $50-500/mo |
| **White-label** | Claude-mythos-agency (marketing) | 에이전시에 $5K-15K 라이선스 |
| **Tool/Plugin** | AgentKits Marketing | 개발자 도구로 판매 |
| **Service** | 자체 운영 | 수익공유/이익배분 |

### Phase 4: Required Fixups Before Monetization
- Multi-tenant (single → PostgreSQL)
- Auth/security (JWT, CORS)
- Payment integration (Stripe)
- Cost management (LLM API costs)
- What's broken vs what works

## Checklist per repo
- [ ] Can I run this locally/on-server right now?
- [ ] What's the weakest component?
- [ ] Who's the customer? (devs vs businesses vs end-users)
- [ ] What's the competitive advantage?
- [ ] What's the minimum viable effort to generate first revenue?

## Comparison Table Format
| Feature | Repo A | Repo B |
|---------|--------|--------|
| Actual code quality | ✅/❌ | ✅/❌ |
| Ready to deploy | ✅/🔶/❌ | ✅/🔶/❌ |
| Monetization ease | ★★★ | ★★ |
| Risk level | Low/Med/High | Low/Med/High |
