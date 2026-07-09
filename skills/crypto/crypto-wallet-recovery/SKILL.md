---
name: crypto-wallet-recovery
description: Recover Terra/Cosmos wallet private keys from encrypted backups — QR codes, Station Wallet JSON files, and encrypted_key PBKDF2+AES-CBC decryption. Includes password brute-force with Node.js CryptoJS.
version: 1.1.0
author: Hermes Agent
tags:
  - terra
  - cosmos
  - wallet-recovery
  - private-key
  - qr-code
  - crypto-js
  - pbkdf2
  - lunc
---

# Crypto Wallet Recovery — Terra/Cosmos

## When to use

User has a Terra Station wallet backup (QR code, encrypted JSON, or terrastation://wallet_recover/?payload=... URL) and needs to extract the raw hex private key.

## Prerequisites

```bash
apt-get install -y zbar-tools
npm install -g crypto-js
```

## Step 1: Extract payload from QR

```bash
zbarimg -q /path/to/qr.jpg 2>/dev/null | sed 's/QR-Code://'
# Returns: terrastation://wallet_recover/?payload=BASE64STRING
PAYLOAD=$(zbarimg -q image.jpg 2>/dev/null | sed 's/QR-Code:terrastation:\/\/wallet_recover\/?payload=//')
echo "$PAYLOAD" | base64 -d
```

## Step 2: Parse the JSON

```json
{
  "name": "wallet-name",
  "address": "terra1...",
  "encrypted_key": "HEXHEX...BASE64"
}
```

## Step 3: Decrypt the encrypted_key

Format: 32 hex chars (16-byte salt) + 32 hex chars (16-byte IV) + base64 ciphertext

Use the bundled script:
```bash
# Full payload
node scripts/decrypt_wallet.js --payload BASE64_JSON PASSWORD1 PASSWORD2...

# Or raw encrypted_key
node scripts/decrypt_wallet.js HEX_BASE64_KEY PASSWORD1 PASSWORD2...

# Or from stdin
cat passwords.txt | node scripts/decrypt_wallet.js HEX_BASE64_KEY
```

Decryption parameters:
- PBKDF2: SHA1, 100 iterations, 256-bit key
- AES: CBC mode, PKCS7 padding
- Salt: first 16 bytes (32 hex chars) of encrypted_key
- IV: next 16 bytes (32 hex chars)
- Ciphertext: remaining base64 portion

## Step 4: Verify the recovered key

```bash
# Station Wallet (Chrome) - "Import Existing Wallet" > "Private Key"
# Cosmostation - "Import Wallet" > "Private Key"
# CLI:
terrad keys add recovered-wallet --recover
terrad query bank balances terra1xxx...
```

## Troubleshooting

**"Not my address" — Imported private key shows different address**
The JSON address field is metadata set by Station Wallet at export time. If the user exported from a different wallet or renamed it, the address may differ. Always verify by importing into a wallet app.

**"Invalid seed key" in Station Wallet**
Two import modes - must select "Private Key" mode, NOT "Seed Phrase (24 words)". A 64-char hex private key CANNOT be imported as a seed phrase.

**Private key != BIP39 seed — critical insight**
The decrypted 64-char hex is a raw EC private key for a single address, NOT a BIP39 master seed. Attempting BIP44 derivation (coin types 330 or 118) will produce DIFFERENT addresses. Each Terra Station wallet name ("real", "teleminer") has its own independent private key — they are NOT different derivation paths. Each needs its own QR backup.

**Telegram corrupts base64**
QR payloads sent via Telegram often get corrupted (bytes shifted, \x96 appearing where quotes should be). Always ask for the original QR image file.

**Vultisig cannot import external private keys**
Vultisig uses MPC Vaults and does not support importing external private keys. Use CEX transfer, THORChain swap, or liquid staking tokens (ampLUNC).

**Staked LUNC movement**
- Undelegate: 21-day unbonding period, then freely transferable
- Redelegate: changes validator only, not wallet address
- Claim rewards: instant, no unbonding needed
- Query unclaimed: GET https://lcd.terra-classic.info/cosmos/distribution/v1beta1/delegators/{addr}/rewards

**Station Wallet multi-wallet architecture**
Each wallet name in Terra Station has its own independent key pair. If the user had "real" and "teleminer" wallets, they are NOT derived from a shared seed. The backup of one does NOT recover the other. Each wallet name needs its own separate QR export.

## Real-World Example (2026-06-10)

### Wallet "real" — terra1typfk2fecpqqqwku6ffpttd6zr7a8c7guy307a

Decoded JSON:
```json
{"name":"real","address":"terra1typfk2fecpqqqwku6ffpttd6zr7a8c7guy307a","encrypted_key":"d3bb0b00e668a5c7f6176ee7337e1f3b5846a0b08bff11d0b8303578f83e93afHA+6jsB49HpUIv/auZes4IV5/MSEeunyzV/eZFkmG/D3OzH+t0lejxTUgqZI+Na6MFCTXvZ0rjn9Amf4dXKnypZgZgs3OeIZarhmlOIVdIE="}
```

Decryption: Password=K-d~zGg1069111, PrivateKey=7b89cc3c8121efb505f143281f30e756b5b1745ef364b152b386cba963a76ff

### Wallet "teleminer" — terra1mc7xvezt75c7shtm9u7e3pa8s36lfwx2wsu9wr

Contained ~61M LUNC (41K available + 47.9M staked + 13.75M rewards) on Columbus-5. QR not backed up — only "real" wallet had QR export.

## Password generation patterns

1. Base name + separator + number: Interpia + # + 3337, Koraussie + _ + 0519
2. Prefix + base + number: K-d~zGg + various digits (1005, 1588, 0747, 1069111)
3. Case variants: ericharam, Ericharam, Ericharam_074707
4. Phone numbers: 010XXXXXXXX (Korean format)
5. Date variants: 0519 (May 19), 0323 (Mar 23), 710323 (1971-03-23)
6. Known app/service passwords reused across services

## Chain endpoints

- Terra Phoenix (LUNA): https://phoenix-lcd.terra.dev/cosmos/bank/v1beta1/balances/{address}
- Terra Classic (LUNC): https://lcd.terra-classic.info/cosmos/bank/v1beta1/balances/{address}
- Terra Finder (web): https://finder.terra.money/mainnet/address/{address}
- Classic Finder: https://finder.terra.money/classic/address/{address}
- Staking: https://lcd.terra-classic.info/cosmos/staking/v1beta1/delegations/{delegator_addr}
- Rewards: https://lcd.terra-classic.info/cosmos/distribution/v1beta1/delegators/{addr}/rewards
