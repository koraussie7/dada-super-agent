# 외부 통합 패턴: Hyperspace / ISEK / AGiXT

## 통합 아키텍처 패턴

모든 외부 서비스 통합은 동일한 **서버-프록시 패턴** 사용:

```
Flutter App → server.py /<service>/* → 외부 서비스 API
```

| 서비스 | server.py 프록시 | 외부 대상 |
|--------|-----------------|-----------|
| Hyperspace | `/hyperspace/*` | hyperspace CLI (localhost:8080 agent API, localhost:8545 RPC) |
| ISEK | `/isek/*` | Python isek package (libp2p relay, A2A protocol) |
| AGiXT | `/agixt/*` | AGiXT Docker (port 7437) or api.agixt.com |

## Flutter 서비스 패턴

각 통합은 3개의 Flutter 레이어로 구성:

```
lib/services/<service>_service.dart   — ChangeNotifier + HTTP calls
lib/services/<service>_fusion_service.dart — DADA agent sync/bridge
lib/screens/<service>_*.dart          — UI screens
```

## Provider 등록 패턴 (main.dart)

```dart
ChangeNotifierProvider(create: (_) => HyperspaceService()),
ChangeNotifierProvider(create: (_) => HyperspacePodService()),
ChangeNotifierProvider(create: (_) => HyperspacePaymentService()),
ChangeNotifierProvider(create: (_) => HyperspaceEarningsService()),
ChangeNotifierProvider(create: (_) => ISEKService()),
ChangeNotifierProvider(create: (_) => ISEKFusionService()),
ChangeNotifierProvider(create: (_) => AGiXTService()),
ChangeNotifierProvider(create: (_) => AGiXTFusionService()),
```

## 하단 내비게이션 패턴

외부 통합용 Flutter 화면은 **DS (Dashboard) Launcher**에서 접근:

```
Bottom Nav: 홈 / Loops / Market / 연락처 / DS / Reward / 설정
                                    ↓
                           DS Launcher 화면
                           ├── Puter Apps (새 탭)
                           ├── Flutter Screens (앱 내 이동)
                           │   ├── Hyperspace
                           │   ├── ISEK Agents
                           │   └── AGiXT
                           └── Server Status
```

## TeamChat → Code 실행 워크플로우

Danang이 TeamChat에 코드 명세를 올리면:

1. `messages.json`에서 최신 메시지 읽기
2. Coder 번호별 코드 추출 (2a, 2b, ... 3a, 3b, ...)
3. `delegate_task`로 병렬 실행 (컨텍스트에 전체 코드 포함)
4. 완료 후 main.dart Provider + bottom_nav 업데이트
5. Flutter build + 배포

## Puter 서브도메인 설정

Puter는 subdomain_offset=3 사용:
```
puter.privseai.com
├── api.puter.privseai.com → localhost:4100
├── js.puter.privseai.com  → localhost:4100
├── dav.puter.privseai.com → localhost:4100
└── puter.privseai.com     → localhost:4100
```

config.json 필수 설정:
```json
{
  "domain": "puter.privseai.com",
  "protocol": "https",
  "subdomain_offset": 3
}
```
