# Terra Station Encrypted Wallet Decryption — Working Script

```javascript
const CryptoJS = require('crypto-js');

const wallet = {
  name: "real",
  address: "terra1typfk2fecpqqqwku6ffpttd6zr7a8c7guy307a",
  encrypted_key: "d3bb0b00e668a5c7f6176ee7337e1f3b5846a0b08bff11d0b8303578f83e93afHA+6jsB49HpUIv/auZes4IV5/MSEeunyzV/eZFkmG/D3OzH+t0lejxTUgqZI+Na6MFCTXvZ0rjn9Amf4dXKnypZgZgs3OeIZarhmlOIVdIE="
};

function decrypt(pass) {
  const encKey = wallet.encrypted_key;
  const salt = CryptoJS.enc.Hex.parse(encKey.substring(0, 32));
  const iv = CryptoJS.enc.Hex.parse(encKey.substring(32, 64));
  const ct = encKey.substring(64);

  const key = CryptoJS.PBKDF2(pass, salt, {
    keySize: 256/32,
    iterations: 100,
    hasher: CryptoJS.algo.SHA1
  });

  const decrypted = CryptoJS.AES.decrypt(ct, key, {
    iv: iv,
    padding: CryptoJS.pad.Pkcs7,
    mode: CryptoJS.mode.CBC
  });

  return decrypted.toString(CryptoJS.enc.Utf8);
}

// Test with known password
const result = decrypt("K-d~zGg1069111");
console.log("Private Key:", result);
// → 7b89cc3c8121efb505f143281f30e756b5b1745ef364b152b3861cba963a76ff
```

## Verified Tricky Points

- **encrypted_key format**: hex(32) = salt + hex(32) = iv + rest = base64 ciphertext
- **PBKDF2 params**: 100 iterations (NOT 100000), SHA1, keySize 256/32
- **AES mode**: CBC with PKCS7 padding
- **Output**: 64-char hex string (raw private key, NOT BIP39 seed entropy)
- **Password context**: The password that worked was `K-d~zGg1069111` for the "real" wallet

## This Worked After Failed Attempts

The user initially tried to paste the base64 payload via Telegram (corrupted). The fix was:
1. Get the QR IMAGE file instead of text
2. Use `zbarimg` to scan QR from image
3. Extract the clean payload URL
4. Base64 decode → JSON parse → PBKDF2 decrypt
