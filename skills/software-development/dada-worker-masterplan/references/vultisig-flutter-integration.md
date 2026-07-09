# Vultisig → Flutter 지갑 통합 아키텍처

## 개요

현재 DADA-AI 앱의 포인트/지갑 시스템을 Vultisig 멀티체인 월렛과 통합하여 Flutter 앱 지갑메뉴에서 모든 포인트 코인을 조회/관리할 수 있게 하는 아키텍처.

## 현재 상태 (2026-05-24)

### 포인트 시스템 (Dual)
```
사용자 액션 (시청/AI챗)
    ↓
POST /blockchain/reward (platform_routes.py)
    ↓
├── ✅ SQLite user_points (leaderboard.db)
│     → 리더보드 (GET /leaderboard/*)
│     → 항상 기록됨
│
└── ⬜ Minima → DADAPOINT (legacy_routes.py)
      → minima_cmd("send <addr> <points> DADAPOINT")
      → Minima 노드 localhost:9005
      → 실패해도 무시됨 (fallback 없음)
```

### Vultisig 상태 (Server only)
```
Vultisig CLI (@vultisig/cli v0.24.1)
    ↓
FastAPI /wallet/* 라우터 (wallet_routes.py)
    ↓
"dada-agent" vault (2-of-2 MPC, DKLS)
    ↓
체인: BTC | ETH | SOL | BSC | THORChain
```

### Flutter 지갑 상태
| 항목 | 상태 |
|------|------|
| `wallet_screen.dart` | Minima 기반 DADA Coin 지갑 (구버전) |
| `vultisig_wallet_screen.dart` | ⬜ 빈 파일 |
| `vultisig_register_screen.dart` | ✅ 회원가입 시 Vultisig 생성 |
| `wallet_service.dart` | `/blockchain/*` 호출 (스터브 응답) |
| `reward_service.dart` | `/blockchain/reward` POST |
| bottom_nav index 2 | `RewardScreen` (지갑 아님!) |

## 통합 아키텍처

### 선택: A. 서버 프록시 + Flutter 커스텀 UI

Vultisig는 Flutter SDK가 없으므로, 서버에 Vultisig CLI 프록시 API를 만들고 Flutter에서 자체 UI 구현.

```
┌─ Flutter App ─────────────────────┐
│                                   │
│  지갑메뉴 (bottom_nav index 2)     │
│       ↓                          │
│  VultisigWalletScreen            │
│  ├── 체인별 주소 목록              │
│  ├── 잔액 표시 (SOL, ETH, BTC...) │
│  ├── 송금/스왑                    │
│  └── QR 코드 표시                 │
│       ↓ HTTP                     │
└───────┬──────────────────────────┘
        │
┌───────▼───── DADA-AI Server ─────┐
│                                   │
│  /wallet/* FastAPI 라우터          │
│  ├── GET /wallet/addresses        │
│  ├── GET /wallet/balance          │
│  ├── GET /wallet/portfolio        │
│  ├── POST /wallet/send            │
│  ├── POST /wallet/swap            │
│  └── POST /wallet/create          │
│       ↓                          │
│  Vultisig CLI wrapper            │
│  subprocess.run(["vultisig",..]) │
│       ↓                          │
│  "dada-agent" vault              │
│  (Solana, ETH, BTC, BSC...)      │
└───────────────────────────────────┘
```

### 포인트 통합 방안

**단기 (Phase 5a):**
- 기존 SQLite 리더보드 유지
- VultisigWalletScreen에서 사용자별 포인트 잔액을 SQLite에서 읽어 표시
- `/blockchain/reward`는 그대로 유지 (Minima + SQLite)

**중기 (Phase 5b):**
- Solana SPL 토큰으로 DADAPOINT 민팅
- Vultisig vault가 Solana SPL 토큰 보유
- POST /blockchain/reward → Minima + Solana SPL 동시 발행

**장기:**
- Minima 제거 가능성 (모든 포인트를 Solana SPL로 통일)
- 크로스체인 스왑 (Vultisig swap 기능 활용)

## Flutter 구현 가이드

### VultisigWalletScreen.dart 구조
```dart
class VultisigWalletScreen extends StatefulWidget { ... }

// 주요 섹션:
// 1. 상단: 총 포트폴리오 USD 가치
// 2. 체인별 카드 (Solana, Ethereum, Bitcoin, BSC, THORChain)
//    - 아이콘 + 체인명 + 주소(축약) + 잔액
// 3. 빠른 액션: 송금, QR, 스왑, 충전
// 4. 최근 트랜잭션 (옵션)
```

### API 호출 패턴
```dart
// wallet_service.dart (Vultisig 버전)
Future<Map<String, dynamic>> getVultisigBalance() async {
  final resp = await http.get(
    Uri.parse('${AppConstants.apiBaseUrl}/wallet/balance'),
  );
  return jsonDecode(resp.body);
}

Future<Map<String, dynamic>> getVultisigAddresses() async {
  final resp = await http.get(
    Uri.parse('${AppConstants.apiBaseUrl}/wallet/addresses'),
  );
  return jsonDecode(resp.body);
}
```

### Provider 등록 (main.dart)
```dart
// main.dart
ChangeNotifierProvider(create: (_) => VultisigService()),
```

### Route 등록
```dart
// main.dart routes
'/wallet': (_) => const VultisigWalletScreen(),
```

### bottom_nav.dart 수정
```dart
// index 2 → RewardScreen 대신 VultisigWalletScreen
// 또는: 탭 분리 (지갑 = VultisigWalletScreen, 보상 = RewardScreen 별도)
```

## Vultisig CLI 명령어 참조

```bash
# 잔액 조회
vultisig --ci --json balance

# 특정 체인 잔액
vultisig --ci --json balance Solana

# 모든 주소
vultisig --ci --json addresses

# 포트폴리오 (USD)
vultisig --ci --json portfolio

# 송금 (preview)
vultisig --ci --json send Solana <to> <amount>

# 송금 (실행)
vultisig --ci --json send Solana <to> <amount> --confirm

# 새 vault 생성 (사용자용)
vultisig create fast --name=user_{uid} --password=<pw> --email=<email> --two-step

# vault 전환
vultisig switch <vaultNameOrId>
```

## 체인별 Vultisig 지원

| 체인 | Vultisig 지원 | DADA-AI 사용 |
|------|:-------------:|:------------:|
| Bitcoin (BTC) | ✅ | ❌ (추후) |
| Ethereum (ETH) | ✅ | ❌ (추후) |
| Solana (SOL) | ✅ | ✅ **추천** |
| BSC (BNB) | ✅ | ❌ |
| THORChain (RUNE) | ✅ | ❌ |
| Cosmos (ATOM) | ✅ | ❌ |
| Polkadot (DOT) | ✅ | ❌ |
| Mayachain (CACAO) | ✅ | ❌ |
| DASH | ✅ | ❌ |
| Kujira (KUJI) | ✅ | ❌ |
| ~~Minima~~ | ❌ | ✅ (현재) |

**Minima는 Vultisig에서 지원하지 않음** → 현재 Minima 기반 DADAPOINT는 Vultisig vault에서 직접 접근 불가. Solana SPL 토큰으로 마이그레이션 필요.

## 발견된 버그 기록

### Bug #1: wallet_service.dart 필드 불일치 (✅ 수정됨)
- Flutter `sendDada()`: `{'to': to, 'amount': amount, 'memo': memo}`
- 서버 `RewardRequest`: `{'user_id': ..., 'points': ..., 'action': ...}`
- 수정: Flutter 필드를 서버 포맷에 맞춤

### Bug #2: reward_service.dart 도메인 오류 (✅ 수정됨)
- `_baseUrl = 'https://muhantube.com'` → `'https://privseai.com'`로 수정
- `action_id` → `user_id` 필드명 맞춤

### Bug #3: /blockchain/address 엔드포인트 없음 (✅ 수정됨)
- GET `/blockchain/address` 라우트 추가 (하드코딩된 주소 반환)

### Bug #4: /blockchain/balance 항상 0 반환 (⚠️ 미수정)
- `platform_routes.py`의 `blockchain_balance()`가 항상 `{"balance": 0}` 반환
- 실제 Minima balance는 `legacy_routes.py`의 `_blockchain_balance()`에 구현되어 있음
- Vultisig 통합 시 `/wallet/balance`로 대체 권장
