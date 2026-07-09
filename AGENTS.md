# AGENTS.md

## 접근
- 225: `ssh -p 2222 root@100.92.78.41`
- 110: 225에서 `ssh root@100.116.169.93`

## 자주 쓰는 명령
- 상태: `df -h /`, `docker ps`, `ss -tlnp`, `free -h`
- 모니터링: `curl http://127.0.0.1:8091/`, `systemctl status vigil`
- Caddy: `caddy reload --config /etc/caddy/Caddyfile`
- PM2: `pm2 list | grep -E "dada|kbizhub|medusa"`

## 체크리스트
1. 디스크 < 90%
2. 모든 컨테이너 running
3. Caddy 정상
4. Tailscale 연결
5. Beszel 접근 가능
