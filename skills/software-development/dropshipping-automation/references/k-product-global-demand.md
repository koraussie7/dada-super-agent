# Korean Product Global Demand Reference

>*Reference data for the `dropshipping-automation` skill — 22-country × 20-product demand matrix*

## K-Beauty Exports 2025: $11.43B (+12.3%)

### Top Export Destinations

| Rank | Country | Value | Growth |
|------|---------|-------|--------|
| 1 | 🇺🇸 USA | **$2.2B** | +15.1% |
| 2 | 🇨🇳 China | $2.0B | -19.2% |
| 3 | 🇯🇵 Japan | $1.1B | +5.0% |
| 4 | 🇭🇰 Hong Kong | $705M | +21.6% |
| 🔥 | 🇧🇷 Brazil | ~$225M | **+115.1%** |
| 🔥 | 🇲🇽 Mexico | ~$170M | **+149.9%** |

### Product Category

| Category | Value | % Total | Growth |
|----------|-------|---------|--------|
| Skin Care | $8.54B | 74.7% | +12% |
| Color Cosmetics | $1.51B | 13.2% | +12% |
| Body Cleansing | $590M | 5.2% | +27.3% |
| Fragrance | $57M | 0.5% | **+46.2%** |

### Diversification
US+China share fell from 43.1% (2024) to 36.7% (2025) — K-Beauty expanding into Europe, Middle East, Latin America.

## K-Food Exports Q1 2026

| Category | Value | Growth |
|----------|-------|--------|
| Ramyeon | $434.5M | +26.4% |
| Snacks | $193.9M | +11.4% |
| Beverages | $163.7M | +4.5% |
| Ice cream | $31.2M | +18.0% |

### By Region

| Region | Value | Growth |
|--------|-------|--------|
| Greater China | $568.9M | +14.5% |
| North America | $508.9M | +6.3% |
| ASEAN | $481.9M | +2.2% |
| EU | $233.4M | +4.9% |
| GCC (Middle East) | $106.9M | **+32.3%** |

## Regional Demand Scores (1-10)

| Region | Beauty | Food | Fandom | Best Product |
|--------|--------|------|--------|-------------|
| 🇺🇸 USA | 10 | 9 | 8 | 선세럼 + 스네일뮤신 |
| 🇨🇦 Canada | 6 | 5 | 5 | K-뷰티 (US derivative) |
| 🇯🇵 Japan | 9 | 8 | 7 | 시트마스크 + 립슬리핑 |
| 🇹🇼 Taiwan | 8 | 7 | 8 | K-뷰티 + K-POP |
| 🇻🇳 Vietnam | 8 | 7 | 9 | K-POP 포카 + 스네일뮤신 |
| 🇹🇭 Thailand | 7 | 8 | 8 | K-드라마 효과 |
| 🇮🇩 Indonesia | 7 | 6 | 8 | K-POP 팬덤 |
| 🇬🇧 UK | 7 | 6 | 6 | K-뷰티 프리미엄 |
| 🇫🇷 France | 7 | 6 | 7 | K-뷰티 급성장 |
| 🇦🇪 UAE | 7 | 6 | 5 | 프리미엄 K-뷰티 |
| 🇧🇷 Brazil | 8 | 4 | 6 | K-뷰티 (성장률 115%) |
| 🇲🇽 Mexico | 7 | 5 | 5 | K-뷰티 (성장률 150%) |

## Top 5 K-Products by Global Demand

| Product | Avg Demand | Avg Margin | Best Markets |
|---------|-----------|-----------|-------------|
| COSRX Snail 96 Mucin | 8.1/10 | 53% | USA, Japan, SE Asia |
| BOJ Relief Sun SPF50+ | 8.0/10 | 51% | USA, Europe, Middle East |
| K-POP Photo Cards(5장) | 7.9/10 | **65%** | SE Asia, South America |
| Mediheal Sheet Mask(10장) | 7.5/10 | 44% | Japan, SE Asia |
| Laneige Lip Sleeping Mask | 7.3/10 | 53% | Japan, Europe |

## Database

Run data collection:
```bash
python3 /root/scripts/k-global-data.py
```

DB tables: `k_products` (20 products), `k_global_demand` (product×country 440 combos), `k_country_insight` (22 countries with demand scores).

Output: `/root/obsidian-vault/Dropship/K-Global/`

## Sources
- MFDS (Ministry of Food and Drug Safety) — cosmetics export data  
- KITA (Korea International Trade Association) — trade statistics  
- Ministry of Agriculture, Food and Rural Affairs — food export data  
- Yonhap News — K-beauty export articles (Jan 2026)
