# K-WooCommerce Import Script Pattern

## Architecture

```
SQLite DB (k_products) → k-woo-import.py → WooCommerce REST API → WordPress/WooCommerce
```

## Script Location

`/root/scripts/k-woo-import.py`

## Dependencies

- Python 3 + `requests` library (inside `/root/.venv-kstore/`)
- WooCommerce API keys (consumer key + secret)
- SQLite DB at `/root/.dropship/global.db`

## Run Command

```bash
/root/.venv-kstore/bin/python3 /root/scripts/k-woo-import.py
```

## Output Example (Successful Run — 20 Products)

```
📦 총 20개 K-제품 준비됨
==========================================================================================
제품명                                 카테고리                   원가      판매가     마진         상태
==========================================================================================
COSRX 스네일뮤신                         K-뷰티(에센스)          $5     $20     62.5%       ✅ 등록
K-POP 포토카드 5장                       K-팬덤(포카)           $5     $20     62.5%       ✅ 등록
Beauty of Joseon 선세럼                K-뷰티(선케어)          $6     $21     59.5%       ✅ 등록
...
==========================================================================================
✅ 완료! 생성=20건 / 중복=0건 / 실패=0건
```

## API Key Configuration

Keys are generated once via wp-cli (see `dropshipping-automation` skill → WooCommerce REST API Key Generation section) and hardcoded in the script:

```python
WP_URL = "https://k-store.privseai.com"
WC_CONSUMER_KEY = "ck_..."
WC_CONSUMER_SECRET = "cs_..."
AUTH = (WC_CONSUMER_KEY, WC_CONSUMER_SECRET)
```

## Category Mapping

The script maps Korean category names to English WooCommerce categories:

```python
cat_map = {
    "K-뷰티(선케어)": "K-Beauty Sun Care",
    "K-뷰티(에센스)": "K-Beauty Essence",
    "K-뷰티(마스크)": "K-Beauty Mask",
    "K-뷰티(패치)": "K-Beauty Patches",
    "K-뷰티(클렌징)": "K-Beauty Cleansing",
    "K-뷰티(미스트)": "K-Beauty Mist",
    "K-뷰티(립)": "K-Beauty Lip",
    "K-뷰티(토너)": "K-Beauty Toner",
    "K-뷰티(번들)": "K-Beauty Bundles",
    "K-뷰티(여행용)": "K-Beauty Travel",
    "K-팬덤(포카)": "K-POP Photo Cards",
    "K-팬덤(의류)": "K-POP Apparel",
    "K-건강(홍삼)": "K-Health Ginseng",
    "K-푸드(김)": "K-Food Seaweed",
    "K-푸드(스낵)": "K-Food Snacks",
    "K-푸드(밀키트)": "K-Food Meal Kits",
    "K-푸드(라면)": "K-Food Ramen",
}
```

Categories are auto-created if they don't exist.

## Key Behaviors

1. **Duplicate detection**: Searches by product name before creating. If a product with the same name exists, it's skipped with `⏭️ 중복` status.
2. **Stock**: All products created with `stock_quantity: 50`, `stock_status: 'instock'`.
3. **Meta data**: Each product gets `_cost_price` and `_margin_pct` custom fields for profit tracking.
4. **Description**: Auto-generated HTML with Korean name, English name, origin badge, and shipping info.
5. **Error handling**: Failed products show `❌ 실패` with the API error in the `result` field.

## Extending for Supply Site API Integration

To connect to K-Dropshipping API directly (instead of local DB), modify the data source:

```python
# Instead of SQLite query:
def fetch_from_kd_api():
    """Fetch products from K-Dropshipping API"""
    # TODO: Add K-Dropshipping API credentials
    # KD_API = "https://api.k-dropshipping.com/v1"
    # response = requests.get(f"{KD_API}/products", 
    #     headers={"Authorization": f"Bearer {KD_TOKEN}"})
    # return response.json()
    pass
```

Same WooCommerce REST API post logic applies — only the data source changes.
