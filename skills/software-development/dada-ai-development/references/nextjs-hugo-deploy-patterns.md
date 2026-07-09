# Next.js / Hugo Deploy Patterns (110서버 / 225서버)

## 110서버 — kbizlink (Next.js 14) 배포

**SSH:** `ssh -p 2222 root@185.55.240.110`
**프로젝트:** `/var/www/work-kbizlink`

### 파일 수정 주의사항

원격 서버에서 heredoc으로 TSX/JSX 파일 작성 시, 유니코드 이스케이프(`\uc5d0`)와 따옴표(`'use client'`) 문제 발생 가능.

**권장 패턴 — 로컬에서 파일 생성 후 SCP:**
```bash
# 로컬(Hermes VM)에서 파일 생성
cat > /tmp/page.tsx << 'ENDOFFILE'
'use client';
// ... content ...
ENDOFFILE

# SCP로 전송
scp -o StrictHostKeyChecking=no -P 2222 /tmp/page.tsx \
  root@185.55.240.110:/var/www/work-kbizlink/src/app/page.tsx
```

**또는 remote SSH에서 Python 사용:**
```bash
ssh -p 2222 root@185.55.240.110 "python3 -c \"
path = '/var/www/work-kbizlink/src/app/page.tsx'
with open(path, 'w', encoding='utf-8') as f:
    f.write('''...content...''')
print('Written')
\""
```

### 다크 테마 CSS 인젝션 패턴

Next.js 앱에 todaybest-style 다크 카드 테마를 추가할 때:

1. **CSS 추가**: `src/app/globals.css`에 `.todaybest-mode` 클래스 기반 스타일 블록 추가
2. **페이지 생성**: `src/app/best/page.tsx` (또는 다른 경로) 생성
3. **네비게이션 추가**: `GlobalNav.tsx`의 `navItems` 배열에 항목 추가
4. **빌드**: `cd /var/www/work-kbizlink && npx next build`
5. **재시작**: 기존 next-server kill 후 `npx next start -p 3001 &`

### CSS 인젝션 주의사항

CSS를 `>>` append로 추가할 때 태그 내 따옴표, 괄호, 특수문자가 ssh heredoc에서 깨질 수 있음. 안전한 방법:
```bash
cat >> src/app/globals.css << 'CSSTOF'
/* ===== TodayBest Dark Theme ===== */
:root .todaybest-mode { ... }
CSSTOF
```
**반드시** `'CSSTOF'` (따옴표로 감싸기) 사용 — 이렇게 하면 bash가 변수 확장(`$`, `` ` ``, `\`)을 하지 않음.

## 225서버 — kbizhub (Hugo) 복원

**Hugo rebuild 오류 대응:**
```bash
cd /var/www/kbizhub
# 테마 재설치
cd themes && git clone --depth=1 https://github.com/opera7133/tella.git
# rebuild (Tailwind CSS 경고는 무시 가능 — public/ 디렉토리는 정상 생성)
hugo 2>&1 | grep -v "TAILWINDCSS"
```

단, Hugo 빌드에서 `TAILWINDCSS` 에러가 나도 `public/` 디렉토리는 생성됨 (이전 빌드 결과물 유지). Tailwind CLI가 없어도 기존 CSS 파일은 그대로 사용 가능.
