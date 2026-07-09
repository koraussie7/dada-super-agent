# Terra Station Wallet Recovery — QR → Private Key

## 개요

Terra Station 앱이 열리지 않을 때, QR 코드 백업에서 Private Key를 추출하는 방법.

## QR 코드 구조

Terra Station 내보내기 QR은 `terrastation://wallet_recover/?payload=<base64>` 형식의 URL을 인코딩함.

## 복호화 파이프라인

### 1. QR 스캔

```bash
# Linux
zbarimg qr_image.jpg

# 출력: QR-Code:terrastation://wallet_recover/?payload=eyJ...
```

### 2. base64 디코딩

```bash
echo "eyJ..." | base64 -d
```

출력 예:
```json
{
  "name": "wallet_name",
  "address": "terra1...",
  "encrypted_key": "d3bb0b00e668a5c7f6176ee7337e1f3b5846a0b08bff11d0b8303578f83e93afHA+..."
}
```

### 3. encrypted_key 구조

`encrypted_key`는 다음으로 구성됨:

| 부분 | 길이 | 설명 |
|:-----|:------|:------|
| Salt | 32 hex (16 bytes) | PBKDF2 salt |
| IV | 32 hex (16 bytes) | AES-CBC IV |
| Ciphertext | base64 | AES-256-CBC 암호문 |

### 4. Node.js 복호화 (CryptoJS)

```javascript
const CryptoJS = require('crypto-js');

const wallet = {
  name: "real",
  address: "terra1...",
  encrypted_key: "d3bb0b00..."
};

function decrypt(pass) {
  const encKey = wallet.encrypted_key;
  const salt = CryptoJS.enc.Hex.parse(encKey.substring(0, 32));
  const iv = CryptoJS.enc.Hex.parse(encKey.substring(32, 64));
  const ct = encKey.substring(64);

  const key = CryptoJS.PBKDF2(pass, salt, {
    keySize: 256/32,
    iterations: 100,
    hasher: CryptoJS.algo.SHA1           // ← Terra는 SHA1!
  });

  const decrypted = CryptoJS.AES.decrypt(ct, key, {
    iv: iv,
    padding: CryptoJS.pad.Pkcs7,
    mode: CryptoJS.mode.CBC
  });

  const result = decrypted.toString(CryptoJS.enc.Utf8);
  // result should be a 64-char hex private key
  if (result && /^[0-9a-fA-F]{64}$/.test(result)) {
    console.log("Private Key:", result);
  }
}
```

### 5. 복구된 Private Key 사용

```text
- Station Wallet (iOS/Chrome): "Import Wallet" → "Private Key"
- Cosmostation: "Import Wallet" → "Private Key"
- Leap Wallet: "Import existing wallet" → "Private Key"
```

## 중요 사항

1. **PBKDF2 hasher는 SHA1** (SHA256 아님) — Terra Station의 고유 방식
2. **iterations = 100** (낮음, 빠른 복호화 가능)
3. **암호문은 CBC 모드, PKCS7 패딩**
4. 비밀번호 찾기는 사전 공격(password list)으로 가능 — Terra 앱 비밀번호와 동일
5. **QR이 아닌 시드구문(24단어)이면 BIP39 복구** — 이 방법 불필요
6. `encrypted_key` 안의 hex 부분은 정확히 64자(salt 16B + iv 16B)여야 함

## 트러블슈팅

| 문제 | 원인 | 해결 |
|:-----|:------|:------|
| base64 디코딩 실패 | Telegram 전송 중 깨짐 | QR을 직접 스캔해서 raw URL 확보 |
| "name"에 이상한 문자가 있음 | base64 손상 | QR 이미지에서 zbarimg로 직접 디코딩 |
| PKCS7 패딩 에러 | 비밀번호 틀림 | 다른 비밀번호로 재시도 |
| 복호화 결과가 64자가 아님 | 비밀번호 틀림 | password list 확장 |
| CryptoJS 모듈 없음 | node_modules 미설치 | `npm install crypto-js` |

## 참고

- 실제 성공 사례: 비밀번호 `K-d~zGg1069111`로 terra1typfk2fecpqqqwku6ffpttd6zr7a8c7guy307a 복구
- 복호화 스크립트 위치: `/root/decode_wallet.cjs`
- QR 이미지 위치: `/root/.hermes/image_cache/img_9489781a277a.jpg`
