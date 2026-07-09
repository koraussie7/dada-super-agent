# ott-project 디렉토리 소실 및 복구 (2026-06-03)

## 상황

`/root/ott-project/` 디렉토리와 모든 하위 파일이 존재하지 않음.
원인: 미확인 (의도적 삭제, 마이그레이션 중 실수, 또는 다른 서버로 이전)

## 영향

- 모든 USADISK 다운로드 파이프라인 중단
- 일일 드라마 자동 다운로드 cron (`585a7625a90c`) 매분 실패 중
- DM 업로드 파이프라인 전체 중단
- JWT 토큰 (`~/.usadisk_api_token.json`) 상태: 미확인

## 생존한 파일

| 파일 | 위치 |
|------|------|
| `run_pipeline225.py` | `/root/run_pipeline225.py` |
| `run_pipeline225.py` | `/root/.hermes/hermes-agent/run_pipeline225.py` |
| `daily_drama_download.sh` | `/root/.hermes/scripts/daily_drama_download.sh` (broken — cd ott-project 실패) |
| `usadisk_dm_upload.sh` | `/root/.hermes/scripts/usadisk_dm_upload.sh` |
| `dm_uploader.py` | `/root/.hermes/scripts/dm_uploader.py` |
| `dm_upload_pipeline.py` | `/root/.hermes/scripts/dm_upload_pipeline.py` |

## 크론 잡 상태

```
585a7625a90c  [active]  일일 드라마 자동 다운로드   every 1m   error
85290973bc3a  [paused]  usadisk-dm-pipeline         every 1m   (ott-project 없음)
688f721876df  [paused]  USADISK 225 Auto Pipeline    every 1m   (ott-project 없음)
45a5803777cc  [paused]  USADISK DM Upload Pipeline   every 120m (스크립트만 있음)
13aa54c466ec  [paused]  DM Upload Pipeline            every 30m  (스크립트만 있음)
```

## 긴급 조치 완료

크론 실행 전 디렉토리 존재 여부 체크 추가 필요:
```bash
if [ ! -d /root/ott-project ]; then
  echo "[$(date)] ott-project not found — skipping"
  exit 0
fi
```

## 복구 우선순위

1. ott-project 디렉토리 복원 (다른 서버/백업 확인)
2. Python venv 재생성
3. pip 패키지 설치
4. usadisk-api-dl.py 복원 (/usr/local/bin/)
5. cron 재개

## 관련 참고

- usadisk CDN이 MinIO (`s<NN>.usadisk.com:7001`)로 변경됨 (pre-signed URL, 150초 만료)
- Playwright 브라우저 방식 필요 (REST API 401)
- 최근 (2026-05-31) 다운로드 버튼 selector: `[data-type="downloadWeb"]`
