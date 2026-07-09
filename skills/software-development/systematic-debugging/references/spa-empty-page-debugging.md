# React/Vite SPA: 빈 페이지 (Empty #root) 디버깅

## 증상

- 브라우저가 HTML shell을 로드함 (`<title>` ✅, CSS ✅)
- `<div id="root"></div>`는 비어 있음 (innerHTML 길이 0, children 0)
- JS 모듈이 로드됨 (HTTP 200, 수백 KB)
- 콘솔에 `"Script error."` (빈 메시지)만 표시됨 — 실제 오류 내용 없음
- 네트워크 탭: JS `transferSize: 0` (브라우저 캐시 사용 시)

## 진단 단계 (순서대로)

### 1. `crossorigin` 속성 제거 — 숨겨진 오류 노출

Vite는 `<script type="module" crossorigin src="/assets/index-xxx.js">`를 생성한다.
`crossorigin` 속성은 same-origin 스크립트의 오류 메시지를 **"Script error."로 마스킹**한다.
이 속성을 제거하면 실제 오류 메시지가 콘솔에 나타난다.

```bash
sed -i 's/ crossorigin//g' dist/index.html
```

**결과:** "Script error." 대신 실제 오류(예: `createClient is not defined`, `Failed to load Supabase config`)가 표시된다.

### 2. JS 모듈이 실제로 실행되는지 확인

```javascript
// 브라우저 콘솔에서 실행
performance.getEntriesByType('resource').filter(function(e) {
  return e.name.includes('.js');
}).forEach(function(e) {
  console.log(e.name.split('/').pop(), 'status:', e.responseStatus, 'size:', e.transferSize);
});
```

- `transferSize: 0` → 브라우저가 디스크 캐시에서 JS를 로드함 (최신 빌드가 반영되지 않음)
- `transferSize > 0` → JS가 네트워크에서 로드됨

### 3. 캐시 무효화

파일명 해시가 변경되지 않으면 브라우저가 캐시된 JS를 계속 사용한다.

```bash
rm -rf dist && npm run build
```

또는 브라우저에서 `?v=2` 쿼리 파라미터를 추가하여 확인.

### 4. 환경 변수(import.meta.env) 확인 — 가장 흔한 원인

Vite는 `import.meta.env.VITE_*` 변수를 빌드 타임에 **인라인**한다.
.env 파일에 변수가 없으면 `undefined`가 인라인되어 모듈 초기화 시점에 오류가 발생할 수 있다.

**대표적인 원인:**

```typescript
// supabase.ts
const SUPABASE_URL = import.meta.env.VITE_SUPABASE_URL;         // undefined if missing
const SUPABASE_ANON_KEY = import.meta.env.VITE_SUPABASE_ANON_KEY; // undefined if missing
export const supabase = createClient(SUPABASE_URL, SUPABASE_ANON_KEY); // crash at module init
```

**검증:** 빌드된 JS에서 환경 변수값이 제대로 인라인되었는지 확인

```bash
# API 키 확인
grep -o 'api_key=[a-zA-Z0-9]*' dist/assets/index-*.js | head -3
# Supabase URL 확인
grep -o '[a-zA-Z0-9_-]\{20,\}\.supabase\.co' dist/assets/index-*.js | head -3
```

**수정:** `.env` 파일에 누락된 변수 추가 → `rm -rf dist && npm run build`

### 5. 빌드된 JS를 Node.js에서 검증 (빠른 체크)

```bash
node --check dist/assets/index-xxx.js
# 오류 없으면 Exit 0
```

### 6. 저장된 Service Worker 확인

이전에 등록된 Service Worker가 오래된 앱을 캐싱하고 있을 수 있다.

```javascript
// 브라우저 콘솔
navigator.serviceWorker.getRegistrations().then(function(regs) {
  console.log('Service Workers:', regs.length);
  regs.forEach(function(r) { r.unregister(); });
});
```

## 일반적인 원인 순위

| 원인 | 빈도 | 특징 |
|------|------|------|
| **누락된 .env 변수** | 🔴 가장 높음 | JS는 로드되나 모듈 초기화 실패 |
| **캐시된 오래된 JS** | 🟡 높음 | 빌드 후에도 같은 동작, `?v=2`로 확인 |
| **`crossorigin` 에러 마스킹** | 🟡 높음 | 빈 "Script error." 메시지 |
| **의존성 API 키 만료/차단** | 🟡 중간 | TMDB API 키 revocation |
| **CORS 정책 위반** | 🟢 낮음 | 콘솔에 명확한 CORS 오류 표시 |
| **Service Worker 캐싱** | 🟢 낮음 | 오프라인/캐시 우선 SW가 오래된 앱 제공 |

## 핵심 교훈

> **`crossorigin` 속성이 빈 "Script error."의 가장 흔한 원인이다.**
> Same-origin JS에서는 `crossorigin`을 제거해야 실제 오류 메시지를 볼 수 있다.
>
> **env 변수 누락은 SPA 초기화 실패의 가장 흔한 근본 원인이다.**
> `import.meta.env.VITE_*` 변수가 build 타임에 인라인된다는 점을 항상 기억하라.
