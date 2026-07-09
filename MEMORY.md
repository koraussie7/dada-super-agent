# MEMORY.md — Dada's Long-Term Memory

## 서버 인프라

### privseai (225) — 메인 서버
- **Host:** `185.55.243.225` / Tailscale: `100.92.78.41` (SSH alias: `225`, port 2222)
- **OS:** Ubuntu 24.04 LTS, KVM, 15GB RAM
- **Disk:** /dev/vda1 232GB (83% used), /mnt/storage 1TB
- **Services:** Caddy (Web), Docker (rustfs:9000, flaresolverr:8191, phantom:3100/qdrant:6333/ollama:11434)
- **PM2:** kbizhub-dashboard, dada-server

### DADA-AI 서버
- **Location:** privseai (225), port 8000
- **Path:** `/root/dada-super-agent/server/`
- **Entry:** `uvicorn app.main:app --host 0.0.0.0 --port 8000`
- **PM2 name:** `dada-server`
- **API:** `/health`, `/obsidian/`, `/obsidian/search`, `/obsidian/read` 등

### Obsidian Vault
- **Path:** `/root/obsidian-vault/` on privseai (225)
- **Web URL:** `https://obsidian.privseai.com/` (Caddy 서빙, CORS 허용)
- **Content:** 782+ files, 55+ directories
- **Topics:** AI/에이전트, 서버인프라, P2P메신저, 사업, 비즈니스전략, DADA 토큰경제 등
- **Automation:** Telegram→Obsidian sync script, Hermes sync script

## 사용자
- **Name:** UAE (Unlimited AI endpoint) / Telegram: @yangon_life
- **Timezone:** Asia/Seoul (KST)
- **한국어/영어 혼용 대화 선호**

## 중요 결정/메모
- 2026-06-09: Dada 부트스트랩 완료. 기존 대화는 유실됨 (bootstrap 재실행으로 초기화)
- Chat History는 삭제하지 않음 (10-아카이브로 복사만)
