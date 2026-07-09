#!/usr/bin/env node
/**
 * Terra Station Wallet Decryption Tool
 * 
 * Usage:
 *   # Raw encrypted_key + passwords
 *   node decrypt_wallet.js <encrypted_key> [password1 password2 ...]
 * 
 *   # Station Wallet JSON payload (base64 of {"name":"...","address":"...","encrypted_key":"..."})
 *   node decrypt_wallet.js --payload BASE64_JSON [password1 password2 ...]
 * 
 *   # From stdin (one password per line)
 *   cat passwords.txt | node decrypt_wallet.js <encrypted_key>
 * 
 * Reads passwords from: CLI args, stdin, or embedded wordlist.
 */

const CryptoJS = require('crypto-js');
const fs = require('fs');

function decryptWallet(encryptedKey, password) {
  try {
    const salt = CryptoJS.enc.Hex.parse(encryptedKey.substring(0, 32));
    const iv = CryptoJS.enc.Hex.parse(encryptedKey.substring(32, 64));
    const ct = encryptedKey.substring(64);

    const key = CryptoJS.PBKDF2(password, salt, {
      keySize: 256 / 32,
      iterations: 100,
      hasher: CryptoJS.algo.SHA1
    });

    const decrypted = CryptoJS.AES.decrypt(ct, key, {
      iv: iv,
      padding: CryptoJS.pad.Pkcs7,
      mode: CryptoJS.mode.CBC
    });

    const result = decrypted.toString(CryptoJS.enc.Utf8);
    if (result && result.length === 64 && /^[0-9a-fA-F]{64}$/.test(result)) {
      return { success: true, privateKey: result, password };
    }
    // Also accept shorter results (some wallets have 32-byte keys)
    if (result && result.length > 10) {
      return { success: true, privateKey: result, password };
    }
  } catch (e) { }
  return { success: false };
}

// Built-in common password patterns (add more below)
/**
 * PASSWORD GENERATION PATTERNS (for building brute-force lists)
 *
 * When the user doesn't know their Terra Station wallet password, try
 * generating candidates from these patterns:
 *
 * 1. BASE + SEPARATOR + NUMBER
 *    e.g. "Interpia_0323", "Koraussie_0519", "Eric#1005"
 *
 * 2. PREFIX + BASE + NUMBER (winning pattern!)
 *    e.g. "K-d~zGg1069111" ← this succeeded!
 *    Try: short prefix (K-d~, xx-, #, @) + base name (zGg, Eric) + digits
 *
 * 3. CASE VARIANTS
 *    Eric0519, eric0519, ERIC_0519, Ericharam_074707
 *
 * 4. PHONE NUMBERS (Korean format: 010XXXXXXXX)
 *
 * 5. DATE VARIANTS: 0519 (May 19), 0323 (Mar 23), 710323 (1971-03-23)
 *
 * 6. KNOWN SERVICE PASSWORDS: people often reuse passwords across apps
 *    Check their email, social media, or previous app passwords
 *
 * 7. COMMON defaults: "0000", "1234"
 */
const DEFAULT_PASSWORDS = [
  "Interpia#3337","Interpia_0323","Interpia_3337","Interpia_0519","Interpia_0747",
  "Interpia3337","interpia0519","Interroot_0519",
  "ericharam","eric_0519","eric0519","eric0323","eric731005","eric74707",
  "Eric710323","Eric0519","Eric0323","Eric1005","eric1005",
  "Ericharam_074707","ERIC_0519",
  "Eun_710323","eun710323","EUN710323",
  "haram747","Haram747","haram1005",
  "jes1005","Jes1005","donot0989",
  "Koraussie_0519","Koraussie","koraussie","koraussie0519",
  "Koraussie_0519","koraussie@gmail.com",
  "K-d~zGg1005","K-d~zGg1588","K-d~zGg0747","K-d~zGg1069111",
  "K-d~zGg1069","K-d~zGg111",
  "01050998826","01099885711","01077933295","01090261113",
  "0000","1234","Televiet_1544","teleminer","Teleminer",
  "TeleViet","televiet","dada0723","DADA0723","dadaadmin",
  "dada2024","dada2025","dada2026","dada2027",
];

// Parse args
const args = process.argv.slice(2);
const usage = `Usage:
  node decrypt_wallet.js <encrypted_key> [password1 password2 ...]
  node decrypt_wallet.js --payload BASE64_JSON [password1 password2 ...]
  cat passwords.txt | node decrypt_wallet.js <encrypted_key>`;

if (args.length === 0) {
  console.log(usage);
  process.exit(1);
}

let encryptedKey;
let passwords = [];
let walletName = '';
let walletAddress = '';

// Check for --payload flag (base64-encoded Station Wallet JSON)
if (args[0] === '--payload' && args.length >= 2) {
  try {
    const decoded = Buffer.from(args[1], 'base64').toString('utf8');
    const wallet = JSON.parse(decoded);
    encryptedKey = wallet.encrypted_key;
    walletName = wallet.name || '';
    walletAddress = wallet.address || '';
    passwords = args.slice(2);
    console.log(`📛 Wallet: "${walletName}"`);
    console.log(`📍 Address: ${walletAddress}`);
  } catch (e) {
    console.error('❌ Invalid payload:', e.message);
    process.exit(1);
  }
} else {
  encryptedKey = args[0];
  passwords = args.slice(1);
}

console.log(`\n🔑 Terra Wallet Decryption Tool`);
console.log(`   Key length: ${encryptedKey.length} chars`);
console.log(`   Passwords to test: ${passwords.length > 0 ? passwords.length : 'reading from stdin'}`);
console.log(`   Salt: ${encryptedKey.substring(0, 32)}`);
console.log(`   IV:   ${encryptedKey.substring(32, 64)}`);
console.log();

// Read passwords from stdin if none provided via CLI
if (passwords.length === 0) {
  const readline = require('readline');
  const rl = readline.createInterface({ input: process.stdin });
  rl.on('line', (line) => {
    const pwd = line.trim();
    if (pwd) {
      const result = decryptWallet(encryptedKey, pwd);
      if (result.success) {
        console.log(`\n🎉 SUCCESS! Password: ${result.password}`);
        console.log(`Private Key (hex64):`);
        console.log(result.privateKey);
        process.exit(0);
      }
    }
  });
  rl.on('close', () => {
    console.log('❌ No matching password found.');
    process.exit(1);
  });
} else {
  for (const pwd of passwords) {
    const result = decryptWallet(encryptedKey, pwd);
    if (result.success) {
      console.log(`\n🎉 SUCCESS! Password: ${pwd}`);
      console.log(`Private Key (hex64):`);
      console.log(result.privateKey);
      process.exit(0);
    }
  }
  console.log('❌ No matching password found.');
  process.exit(1);
}
