# Cloudflare DNS API Reference

## 인증
```bash
TOKEN="cfat_CJ2liETnpA3OCsgegv5fUU7ebUGXxFWwFIHVdngC5c5de987"
ZONE_ID="becd687e88dcf8b61036c0b07895eec2"  # privseai.com
```

## 존 목록
```bash
curl -s -X GET "https://api.cloudflare.com/client/v4/zones" \
  -H "Authorization: Bearer $TOKEN" | jq '.result[] | {name, id}'
```

## DNS 레코드 생성
```bash
curl -s -X POST "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/dns_records" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"type":"A","name":"sub.domain.com","content":"1.2.3.4","ttl":120,"proxied":true}'
```

## DNS 레코드 조회
```bash
# 특정 이름
curl -s "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/dns_records?name=matrix.dada.privseai.com" \
  -H "Authorization: Bearer $TOKEN" | jq '.result[] | {name, type, content, proxied, ttl}'

# 레코드 ID 찾기
REC_ID=$(curl -s "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/dns_records?name=matrix.dada.privseai.com" \
  -H "Authorization: Bearer $TOKEN" | jq -r '.result[0].id')
```

## DNS 레코드 수정 (proxied/ttl 변경)
```bash
curl -s -X PATCH "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/dns_records/$REC_ID" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"proxied":false,"ttl":120}'
```

## SSL 모드 확인
```bash
curl -s "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/settings/ssl" \
  -H "Authorization: Bearer $TOKEN" | jq '.result.value'
# Possible values: "off", "flexible", "full", "full_strict"
```

## 중요: SSL Full 모드에서는 origin에 유효한 인증서 필요
- Caddy auto-HTTPS (Let's Encrypt) = Full 모드에서 작동
- Caddy `tls internal` (self-signed) = Full 모드에서 실패 (handshake failure)
- 개발 중: DNS-only (proxied=false)로 우회 가능
- Cloudflare SSL 모드는 대시보드: SSL/TLS > Overview
