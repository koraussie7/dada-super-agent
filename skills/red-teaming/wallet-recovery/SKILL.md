---
name: wallet-recovery
description: Recover cryptocurrency wallets from encrypted QR codes, backup files, and corrupted data — Terra Station, Cosmos, and EVM patterns
version: 1.0.0
---

# Wallet Recovery — Encrypted QR / Backup Decryption

## When to use
- User has an encrypted wallet QR code (Terra Station format: `terrastation://wallet_recover/?payload=...`)
- User has a corrupted/partial base64 blob from a wallet backup
- User has an encrypted private key needing password brute-force
- User needs to extract seed phrase or private key from app backup

## Terra Station Wallet Format

QR payload is base64-encoded JSON:
```json
{
  "name": "wallet_name",
  "address": "terra1...",
  "encrypted_key": "hex_salt_iv_base64_ciphertext"
}
```

**Encryption scheme:**
- PBKDF2: SHA1, 100 iterations, 256-bit key
- AES-256-CBC with PKCS7 padding
- `encrypted_key` = 32 hex (salt) + 32 hex (IV) + base64 (ciphertext)

## Decryption Script (Node.js + crypto-js)

```javascript
const CryptoJS = require('crypto-js');
const wallet = JSON.parse(atob(payload_b64)); // or JSON directly

const encKey = wallet.encrypted_key;
const salt = CryptoJS.enc.Hex.parse(encKey.substring(0, 32));
const iv = CryptoJS.enc.Hex.parse(encKey.substring(32, 64));
const ct = encKey.substring(64);

const key = CryptoJS.PBKDF2(password, salt, {
  keySize: 256/32, iterations: 100, hasher: CryptoJS.algo.SHA1
});

const decrypted = CryptoJS.AES.decrypt(ct, key, {
  iv: iv, padding: CryptoJS.pad.Pkcs7, mode: CryptoJS.mode.CBC
});

const privateKeyHex = decrypted.toString(CryptoJS.enc.Utf8);
```

## QR Code Extraction (Server)

```bash
# Read QR from image
zbarimg -q /path/to/image.jpg | sed 's/QR-Code://'

# Then parse the payload
# Terra Station format: terrastation://wallet_recover/?payload=BASE64
```

## Pitfalls & Edge Cases

- **Telegram/copy-paste corruption**: base64 often gets mangled during text transmission. Always ask for the QR IMAGE file, not the text.
- **Multiple wallets, one seed**: Different Terra Station wallet names can use DIFFERENT derivation paths from the SAME seed. QR export gives the private key, NOT the master seed.
- **Valid BIP39 mnemonic ≠ correct seed**: A valid checksum mnemonic derived from a private key hex is coincidental (1/16 for 12 words). The hex is likely a raw private key, not BIP39 entropy.
- **Vultisig limitation**: Vultisig only imports 24-word seed phrases, NOT raw hex private keys. Use Station Desktop, Cosmostation, or Keplr instead.
- **Password brute-force**: When testing passwords, add context-specific variants (usernames, dates, project names, common patterns from the user's environment).

## Post-Recovery Steps

1. Import private key into Station Desktop / Cosmostation / Keplr
2. Check all connected chains (Terra Classic for LUNC, Phoenix for LUNA)
3. Claim any pending staking rewards
4. Verify the derived address matches what the user expects
