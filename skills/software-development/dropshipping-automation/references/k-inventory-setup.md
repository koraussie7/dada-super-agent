# K-Store Inventory Management Setup

## Database Schema (`/root/.dropship/inventory.db`)

```sql
CREATE TABLE inventory (
    id INTEGER PRIMARY KEY,
    name TEXT,
    sku TEXT,
    stock_quantity INTEGER,
    stock_status TEXT,
    price REAL,
    weight INTEGER,
    category TEXT,
    supplier TEXT DEFAULT 'K-Dropshipping',
    supplier_sku TEXT,
    reorder_point INTEGER,
    lead_time_days INTEGER,
    last_updated TEXT
);
```

## Category Detection Keywords

### Beauty (priority 1)
Korean: 세럼, 크림, 토너, 클렌징, 마스크, 선크림, 에센스, 미스트, 립, 패치, 팩트, 쿠션, 로션, 앰플, 스킨, 비비, 선스틱, 클렌저, 각질, 메이크업, 아이크림, 립슬리핑, 여드름, K-뷰티

Brands: cosrx, innisfree, laneige, sulwhasoo, missha, etude house, tonymoly, mizon, skin1004, round lab, mediheal, olive young, isntree, dr.jart, klairs, purito, iunik, pyunkang, apieu, beauty of joseon, goodal, manyo, neogen, abib

### Snacks (priority 2)
Korean: 라면, 과자, 캔디, 쿠키, 젤리, 스낵, 칩, 음료, 떡, 빵, 호빵, 붕어빵, 식혜, 수정과, 유자차, 신라면, 진라면, 불닭, 안성탕면, 너구리, 열라면, 짜파게티, 허니버터, 새우깡, 포카칩, 스윙칩, 고래밥, 꼬북칩, 맛동산, 오예스, 오레오, 빅파이, 초코파이, 몽쉘, 김치, 고추장, 된장, 간장, 참치, 꽁치, 스팸, 즉석밥, 컵라면, 밀키트, 김밥, 떡볶이, 잡채, 불고기, 김, 돌자반, 파래김, K-스낵, K-푸드

English: ramyun, ramen, snack, noodle, cookie, chip, honey butter, k-snack, k-food

### K-POP (priority 3)
Korean: 포카, 포토카드, 티셔츠, 후드티, 맨투맨, 배지, 키링, 스티커, 포스터, 앨범, 인형, 머그컵, K-팬덤

English: photocard, kpop, bts, blackpink, merch, album, poster, k-pop

### Health (priority 4)
Korean: 홍삼, 비타민, 유산균, 다이어트, 녹차, 둥굴레차, 보이차, K-건강

English: ginseng, vitamin, probiotic, health

## Reorder Points by Category

| Category | Reorder Point | Est. Monthly Sales | Lead Time (US WH) |
|----------|--------------|-------------------|-------------------|
| beauty | 20 | 20-40 | 2-5 days |
| snacks | 30 | 30-60 | 2-5 days |
| kpop | 25 | 15-30 | 2-5 days |
| health | 15 | 10-20 | 2-5 days |

## Supplier SKU Format

```
KD-{category_code}{product_id:05d}
KD-KB00011  → COSRX 스네일뮤신 (beauty)
KD-KS00027  → 허니버터칩 (snacks)
KD-KP00012  → K-POP 포토카드 (kpop)
KD-KH00021  → 정관장 홍삼스틱 (health)
```

## Supplier Inventory CSV Columns (`/root/.dropship/supplier-inventory.csv`)

| # | Column | Format | Example |
|---|--------|--------|---------|
| 1 | SKU | String | KB-0011 |
| 2 | Product Name | String | COSRX 스네일뮤신 |
| 3 | Category | String | beauty |
| 4 | Supplier | String | K-Dropshipping (US Warehouse) |
| 5 | Supplier SKU | String | KD-KB00011 |
| 6 | Current Stock | Integer | 50 |
| 7 | Reorder Point | Integer | 20 |
| 8 | Lead Time (Days) | Range | 2-5 |
| 9 | Cost Price | Decimal | $5.00 |
| 10 | Sell Price | Decimal | $20.00 |
| 11 | Margin % | Decimal | 60.0% |
| 12 | Est. Monthly Sales | Integer | 2-8 |
| 13 | Status | Enum | In Stock / Low Stock / Out of Stock |

## Cron Jobs (System Crontab)

```bash
# K-Store order check (every 15 min)
*/15 * * * * cd /root && /root/.venv-kstore/bin/python3 /root/scripts/k-auto-order.py >> /root/.dropship/orders/cron.log 2>&1

# Weekly price recalibration (Monday 6AM)
0 6 * * 1 cd /root && /root/.venv-kstore/bin/python3 /root/scripts/k-pricing.py --update --margin 60 >> /root/.dropship/orders/pricing-cron.log 2>&1
```

## Usage

```bash
# Sync inventory from WooCommerce
/root/.venv-kstore/bin/python3 /root/scripts/k-inventory.py --sync

# Check low stock
/root/.venv-kstore/bin/python3 /root/scripts/k-supplier-sync.py --check

# Generate order CSV for low-stock items
/root/.venv-kstore/bin/python3 /root/scripts/k-supplier-sync.py --order

# Export full supplier inventory CSV
/root/.venv-kstore/bin/python3 /root/scripts/k-supplier-sync.py --all --order
```
