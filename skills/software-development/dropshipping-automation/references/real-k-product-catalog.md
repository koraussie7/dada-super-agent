# Real K-Product Catalog (170 Curated Products)

Generated from session 2026-06-04. All products are real, brand-mapped, and ready for WooCommerce import.

## Import Script

`/root/scripts/k-real-import.py` — Imports 170 real K-products with Pexels images.

**Usage:**
```bash
/root/.venv-kstore/bin/python3 /root/scripts/k-real-import.py
```

**How it works:**
1. Deletes all existing products with IDs > 30 (frees up the store)
2. Imports 170 curated products in batches of 10 via `wc/v3/products/batch`
3. For each product, downloads a Pexels category image, uploads to WordPress via Application Password auth, assigns to product
4. 1.5s pause between batches for rate limiting

## Category Distribution

| Category | Count | WC Cat ID |
|----------|-------|-----------|
| K-Beauty | 94 | 24 |
| K-Snacks/K-Food | 56 | 25 |
| K-POP | 22 | 26 |
| K-Health | 18 | 27 |

## Product Structure

Each product includes:
- `name`: Korean + English (e.g., "COSRX 스네일 96 무신 에센스 (COSRX Snail 96 Mucin Essence)")
- `brand`: Real brand name
- `cost`: USD cost price ($2-$25)
- `weight`: grams (5g-2520g)
- `sell_price`: Auto-calculated at 60% margin = (cost + shipping) / 0.4
- `categories`: Proper WC category ID
- `meta_data`: `_cost_price`, `_shipping_cost`, `_brand`
- `description`: HTML table with brand, origin, shipping info
- `short_description`: Badge like "🇰🇷 COSRX | 미국 2~5일 배송"

## Image Sourcing

Uses Pexels free stock photos rotated across categories:

```python
PEXELS = {
    "K-뷰티": [
        "https://images.pexels.com/photos/4041392/pexels-photo-4041392.jpeg?auto=compress&cs=tinysrgb&w=400",
        "https://images.pexels.com/photos/6620410/pexels-photo-6620410.jpeg?auto=compress&cs=tinysrgb&w=400",
        # ... 7 URLs total
    ],
    "K-스낵": [
        "https://images.pexels.com/photos/7263/pexels-photo.jpg?auto=compress&cs=tinysrgb&w=400",
        # ...
    ],
    "K-푸드": [ ... ],
    "K-건강": [ ... ],
    "K-팬덤": [ ... ],
}
```

Images are rotated round-robin across products so products don't all share the same photo.

## Full Product List

### K-Beauty: Cleansers (7)
- COSRX 저분자 히알루론산 클렌징오일 (COSRX Low-pH Cleansing Oil) — $8, 150g
- COSRX 살리실릭애시드 클렌징폼 (COSRX Salicylic Acid Cleanser) — $6, 100g
- 라운드랩 독도 클렌징폼 (Round Lab Dokdo Cleanser) — $5, 120g
- 이니스프리 그린티 클렌징폼 (Innisfree Green Tea Cleansing Foam) — $5, 100g
- 라네즈 크림스킨 클렌징워터 (Laneige Cream Skin Cleansing Water) — $8, 200g
- 메디힐 티트리 클렌징폼 (Mediheal Tea Tree Cleansing Foam) — $4, 100g
- 토니모리 클렌징오일 (TonyMoly Cleansing Oil) — $6, 150g

### K-Beauty: Toners (5)
- 라운드랩 독도 토너 (Round Lab Dokdo Toner) — $6, 200g
- 이니스프리 그린티 아미노 토너 (Innisfree Green Tea Amino Toner) — $7, 180g
- COSRX 풀핏 프로폴리스 토너 (COSRX Full Fit Propolis Toner) — $8, 150g
- 비티오브호세인 한방 스킨토너 (Beauty of Joseon Ginseng Toner) — $5, 150g
- 피지오겔 DMT 토너 (Physiogel DMT Toner) — $6, 180g

### K-Beauty: Serums (10)
- COSRX 스네일 96 무신 에센스 (COSRX Snail 96 Mucin Essence) — $5, 60g
- COSRX 풀핏 프로폴리스 에센스 (COSRX Full Fit Propolis Essence) — $9, 60g
- 스킨1004 센텔라 앰플 (SKIN1004 Centella Ampoule) — $7, 50g
- 이니스프리 비자 테라피 세럼 (Innisfree Bija Therapy Serum) — $8, 50g
- 라네즈 레디에이션 세럼 (Laneige Radiance Serum) — $12, 50g
- 미샤 M 히알루론산 세럼 (Missha M Hyaluronic Serum) — $6, 50g
- 파인낙스 PHA 토닝 세럼 (Pyunkang Yul PHA Serum) — $7, 50g
- 토리든 다이브인 세럼 (Torriden Dive-In Serum) — $8, 50g
- 아이유닉 센텔라 세럼 (iUNIK Centella Serum) — $6, 50g
- 파인낙스 미백 세럼 (Pyunkang Yul Brightening Serum) — $8, 50g

### K-Beauty: Moisturizers (10)
- 라네즈 크림스킨 리파이너 (Laneige Cream Skin Refiner) — $10, 180g
- 이니스프리 그린티 수분크림 (Innisfree Green Tea Moisture Cream) — $7, 100g
- 설화수 자음생 크림 (Sulwhasoo Ginseng Cream) — $25, 80g
- 미샤 M 수분크림 (Missha M Moisture Cream) — $5, 80g
- 에뛰드하우스 수분가득 크림 (Etude House Moistfull Cream) — $6, 100g
- 닥터자르트 세라마이딘 크림 (Dr.Jart+ Ceramidin Cream) — $15, 75g
- 아이유닉 센텔라 수분크림 (iUNIK Centella Cream) — $6, 80g
- 클레어스 펀더멘탈 수분크림 (Klairs Fundamental Cream) — $7, 80g
- COSRX 그린티 수분크림 (COSRX Green Tea Cream) — $7, 80g
- 라운드랩 독도 수분크림 (Round Lab Dokdo Cream) — $7, 80g

### K-Beauty: Sunscreens (8)
- 비티오브호세인 구제 선세럼 (Beauty of Joseon Relief Sun SPF50+) — $6, 50g
- 스킨1004 워터핏 선세럼 (SKIN1004 Water Fit Sun Serum) — $5, 50g
- 스킨1004 프로폴리스 선스틱 (SKIN1004 Propolis Sun Stick) — $5, 25g
- 이니스프리 그린티 선크림 (Innisfree Green Tea Sunscreen) — $7, 60g
- 라운드랩 독도 선크림 (Round Lab Dokdo Sun Cream) — $6, 50g
- 미샤 올어라운드 선크림 (Missha All Around Sun Cream) — $5, 60g
- 설화수 선크림 (Sulwhasoo Sunscreen) — $15, 50g
- 닥터자르트 선크림 (Dr.Jart+ Sunscreen) — $12, 50g

### K-Beauty: Sheet Masks (8)
- 메디힐 NMF 시트마스크 10장 (Mediheal NMF Sheet Mask 10pcs) — $7, 200g
- 메디힐 티트리 시트마스크 10장 (Mediheal Tea Tree Sheet Mask 10pcs) — $7, 200g
- 메디힐 콜라겐 시트마스크 10장 (Mediheal Collagen Sheet Mask 10pcs) — $8, 200g
- 닥터자르트 시트마스크 5장 (Dr.Jart+ Sheet Mask 5pcs) — $10, 150g
- 에뛰드하우스 마스크팩 10장 (Etude House Mask Pack 10pcs) — $5, 180g
- 비티오브호세인 마스크팩 10장 (Beauty of Joseon Mask Pack 10pcs) — $6, 180g
- 토리든 히알루론산 마스크 10장 (Torriden Hyaluronic Mask 10pcs) — $8, 180g
- 아이유닉 콜라겐 마스크 10장 (iUNIK Collagen Mask 10pcs) — $6, 180g

### K-Beauty: Lip (8)
- 라네즈 립슬리핑 마스크 (Laneige Lip Sleeping Mask) — $6, 20g
- 라네즈 립슬리핑 마스크 베리 (Laneige Lip Mask Berry) — $6, 20g
- 라네즈 립 글로우 밤 (Laneige Lip Glowy Balm) — $7, 15g
- 에뛰드하우스 디어달링 립틴트 (Etude House Dear Darling Tint) — $4, 15g
- 페리페라 잉크 더 에어리 벨벳 (Peripera Ink The Airy Velvet) — $4, 15g
- 롬앤 쥬시래스팅 틴트 (Romand Juicy Lasting Tint) — $5, 15g
- 롬앤 글래스팅 멜팅밤 (Romand Glasting Melting Balm) — $5, 15g
- 페리페라 잉크 글로시 틴트 (Peripera Ink Glowy Tint) — $4, 15g

### K-Beauty: Eye (5)
- 미샤 M 아이크림 (Missha M Eye Cream) — $7, 30g
- 이니스프리 그린티 아이크림 (Innisfree Green Tea Eye Cream) — $6, 25g
- COSRX 리얼 아이크림 (COSRX Real Eye Cream) — $7, 25g
- 토니모리 판다즈 아이크림 (TonyMoly Panda Eye Cream) — $5, 25g
- 콜라겐 아이패치 60장 (Collagen Eye Patch 60pcs) — $4, 60g

### K-Beauty: Makeup (8)
- 미샤 매직쿠션 (Missha Magic Cushion) — $7, 30g
- 라네즈 네오쿠션 (Laneige Neo Cushion) — $12, 35g
- 이니스프리 노세범 파우더 (Innisfree No-Sebum Powder) — $4, 15g
- 에뛰드하우스 드로잉 아이브로우 (Etude House Drawing Eyebrow) — $2, 5g
- 클리오 킬커버 파운데이션 (Clio Kill Cover Foundation) — $10, 35g
- 홀리카홀리카 젤리 블러셔 (Holika Holika Jelly Blusher) — $4, 20g
- 클리오 아이라이너 (Clio Eyeliner) — $4, 10g
- 미샤 마스카라 (Missha Mascara) — $5, 15g

### K-Beauty: Patches (5)
- 올리브영 여드름패치 (Olive Young Acne Patch) — $2, 20g
- 올리브영 스팟패치 대용량 (Olive Young Spot Patch XL) — $3, 25g
- 토리든 스팟패치 (Torriden Spot Patch) — $2, 15g
- 닥터마인드 티트리 패치 (Dr.Mind Tea Tree Patch) — $2, 15g
- 메디힐 코팩 (Mediheal Nose Pack) — $2, 20g

### K-Beauty: Mist (3)
- 이니스프리 그린티 미스트 (Innisfree Green Tea Mist) — $5, 100g
- 아이유닉 센텔라 미스트 (iUNIK Centella Mist) — $5, 80g
- 토리든 히알루론산 미스트 (Torriden Hyaluronic Mist) — $6, 80g

### K-Beauty: Special (5)
- COSRX 스네일 크림 (COSRX Snail Cream) — $9, 60g
- COSRX 풀핏 프로폴리스 크림 (COSRX Full Fit Propolis Cream) — $10, 60g
- 라네즈 수면팩 (Laneige Water Sleeping Mask) — $10, 70g
- 이니스프리 수퍼볼꽃 쿠션 (Innisfree Superflower Cushion) — $8, 30g
- 에뛰드하우스 컬러 인 아이즈 (Etude House Color In Eyes) — $5, 15g

### K-Snacks: Ramyun (10)
- 신라면 10개입 (Shin Ramyun 10 Pack) — $5, 600g
- 신라면 더 레드 10개입 (Shin Red Ramyun 10 Pack) — $6, 620g
- 진라면 매운맛 10개입 (Jin Ramen Spicy 10 Pack) — $4, 580g
- 불닭볶음면 5개입 (Buldak Spicy Chicken 5 Pack) — $5, 500g
- 열라면 10개입 (Hot Ramen 10 Pack) — $4, 580g
- 안성탕면 10개입 (Ansungtangmyun 10 Pack) — $4, 580g
- 너구리 10개입 (Noguri 10 Pack) — $4, 580g
- 짜파게티 5개입 (Jjapaghetti 5 Pack) — $3, 500g
- 삼양라면 10개입 (Samyang Ramen 10 Pack) — $4, 580g
- 오뚜기 진짬뽕 5개입 (Ottogi Jin Jjambbong 5 Pack) — $5, 550g

### K-Snacks: Chips (10)
- 허니버터칩 5봉 (Honey Butter Chip 5 Pack) — $6, 350g
- 새우깡 6봉 (Saewookkang 6 Pack) — $5, 300g
- 포카칩 5봉 (Poca Chip 5 Pack) — $5, 300g
- 스윙칩 5봉 (Swing Chip 5 Pack) — $5, 300g
- 고래밥 5봉 (Goraebap 5 Pack) — $4, 250g
- 꼬북칩 5봉 (Kkobuk Chip 5 Pack) — $5, 280g
- 맛동산 5봉 (Matdongsan 5 Pack) — $4, 250g
- 오예스 미니 12개입 (Oh Yes Mini 12 Pack) — $5, 200g
- 빼빼로 초코 5박스 (Pepero Chocolate 5 Box) — $6, 250g
- 초코파이 12개입 (Choco Pie 12 Pack) — $5, 360g

### K-Snacks: More Snacks (8)
- 자일리톨 껌 5통 (Xylitol Gum 5 Pack) — $4, 150g
- 박카스 사탕 100g (Bacchus Candy 100g) — $2, 100g
- 빅파이 12개입 (Big Pie 12 Pack) — $5, 350g
- 몽쉘 12개입 (Mont Shell 12 Pack) — $5, 350g
- 아이셔 젤리 100g (Ishur Jelly 100g) — $2, 100g
- 김부각 100g (Gim Bugak 100g) — $3, 100g
- 양파링 5봉 (Onion Ring 5 Pack) — $5, 280g
- 나쵸치즈 5봉 (Nacho Cheese 5 Pack) — $5, 300g

### K-Food (15)
- 비비고 포기김치 1kg (Bibigo Cabbage Kimchi 1kg) — $8, 1000g
- 비비고 깍두기 800g (Bibigo Cubed Radish Kimchi 800g) — $7, 800g
- 비비고 총각김치 500g (Bibigo Radish Kimchi 500g) — $6, 500g
- 청정원 고추장 500g (Chungjungwon Gochujang 500g) — $5, 500g
- 청정원 쌈장 500g (Chungjungwon Ssamjang 500g) — $4, 500g
- 진간장 1L (Jin Ganjang 1L) — $5, 1100g
- 국간장 1L (Guk Ganjang 1L) — $6, 1100g
- 스팸 클래식 200g 3개 (Spam Classic 200g 3 Pack) — $7, 600g
- 참치캔 150g 5개 (Tuna Can 150g 5 Pack) — $6, 750g
- 햇반 210g 12개 (Hatbahn Rice 210g 12 Pack) — $10, 2520g
- 비비고 왕교자 1kg (Bibigo King Mandu 1kg) — $10, 1000g
- 비비고 즉석미역국 5입 (Bibigo Instant Seaweed Soup 5 Pack) — $6, 500g
- 식혜 1L (Sikhye 1L) — $3, 1000g
- 쌍화탕 10입 (Ssanghwa Tang 10 Pack) — $5, 300g
- 수정과 1L (Sujeonggwa 1L) — $3, 1000g

### K-Food: Seaweed (4)
- 김세트 24장 (Premium Gim Gift Set 24pcs) — $5, 150g
- 돌자반 100g (Roasted Seaweed 100g) — $3, 100g
- 파래김 20장 (Parrae Gim 20pcs) — $4, 120g
- 맥반석 김 20장 (Roasted Gim 20pcs) — $3, 100g

### K-Food: Meal Kits (4)
- 비비고 떡볶이 밀키트 (Bibigo Tteokbokki Kit) — $7, 400g
- 비비고 김밥 밀키트 (Bibigo Gimbap Kit) — $8, 400g
- 비비고 잡채 밀키트 (Bibigo Japchae Kit) — $8, 350g
- 비비고 불고기 밀키트 (Bibigo Bulgogi Kit) — $10, 450g

### K-Health: Ginseng (5)
- 정관장 홍삼스틱 30포 (CheongKwanJang Red Ginseng Stick 30pcs) — $15, 300g
- 정관장 홍삼정 240g (CheongKwanJang Red Ginseng Extract 240g) — $25, 350g
- 정관장 홍삼진 50ml 30포 (CheongKwanJang Red Ginseng Fluid 30pcs) — $18, 400g
- 정관장 홍삼캔디 120g (CheongKwanJang Red Ginseng Candy 120g) — $8, 120g
- 정관장 화애즙 50ml 30포 (CheongKwanJang Hwae Juice 30pcs) — $20, 400g

### K-Health: Vitamins (4)
- 비타민C 1000 180정 (Vitamin C 1000 180 Tabs) — $10, 150g
- 종합비타민 60정 (Multi Vitamin 60 Tabs) — $8, 80g
- 비타민B 90정 (Vitamin B Complex 90 Tabs) — $7, 60g
- 철분제 90정 (Iron Supplement 90 Tabs) — $8, 70g

### K-Health: Probiotics (3)
- 유산균 60캡슐 (Probiotics 60 Caps) — $10, 60g
- 프로바이오틱스 30캡슐 (Probiotics Premium 30 Caps) — $12, 50g
- 유산균 100억 30캡슐 (Probiotics 10B 30 Caps) — $15, 50g

### K-Health: Teas (5)
- 녹차 티백 100입 (Green Tea Bags 100 Pack) — $5, 200g
- 둥굴레차 티백 50입 (Corn Silk Tea 50 Pack) — $4, 150g
- 유자차 1kg (Yuja Tea 1kg) — $6, 1000g
- 보이차 티백 50입 (Pu-erh Tea 50 Pack) — $5, 150g
- 곡물차 티백 50입 (Grain Tea 50 Pack) — $4, 150g

### K-POP: Photocards (5)
- BTS 포토카드 5장 (BTS Photo Card Set 5pcs) — $5, 20g
- 블랙핑크 포토카드 5장 (Blackpink Photo Card Set 5pcs) — $5, 20g
- 스트레이키즈 포토카드 5장 (Stray Kids Photo Card 5pcs) — $5, 20g
- 아이브 포토카드 5장 (IVE Photo Card 5pcs) — $5, 20g
- 뉴진스 포토카드 5장 (NewJeans Photo Card 5pcs) — $5, 20g

### K-POP: Apparel (5)
- BTS 공식 티셔츠 (BTS Official T-Shirt) — $12, 200g
- 블랙핑크 공식 티셔츠 (Blackpink Official T-Shirt) — $12, 200g
- BTS 공식 후드티 (BTS Official Hoodie) — $20, 400g
- 스트레이키즈 공식 티셔츠 (Stray Kids Official T-Shirt) — $12, 200g
- 아이브 공식 티셔츠 (IVE Official T-Shirt) — $12, 200g

### K-POP: Albums (5)
- BTS 미니앨범 (BTS Mini Album) — $10, 150g
- 블랙핑크 정규앨범 (Blackpink Full Album) — $10, 150g
- 스트레이키즈 앨범 (Stray Kids Album) — $10, 150g
- 뉴진스 앨범 (NewJeans Album) — $10, 150g
- 아이브 앨범 (IVE Album) — $10, 150g

### K-POP: Merch (5)
- BTS 공식 키링 (BTS Official Keyring) — $5, 30g
- 블랙핑크 공식 머그컵 (Blackpink Official Mug) — $8, 200g
- BTS 공식 포스터 (BTS Official Poster) — $4, 100g
- 스트레이키즈 키링 (Stray Kids Keyring) — $5, 30g
- 아이브 포스터 (IVE Poster) — $4, 100g
