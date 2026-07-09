# Da Nang Information Database (Example)

This is a concrete example of the local-info-database pattern, built for Da Nang, Vietnam, targeting Korean-speaking tourists.

## Project Location

```
/root/danang-db/
├── danang_info.db       -- SQLite database
├── search.py            -- CLI search script  
├── bot.py               -- Telegram-formatted query script
├── collector.py         -- Cron-based data collector
└── metadata.json        -- DB metadata
```

## DB Stats (at creation)

- **Total places:** 19
- **Emergency contacts:** 8
- **Categories:** restaurant (7), cafe (4), tourist_spot (4), convenience (2), massage_spa (2)

## Initial Seed Data

### Restaurants (7)
- 미꽝 (Mì Quảng) — 4.5⭐ — Da Nang's famous noodles
- 분짜 (Bún Chả) — 4.3⭐ — Grilled pork vermicelli
- 해산물 뷔페 — 4.6⭐ — Seafood hotpot buffet
- 한시장 해산물 — 4.2⭐ — Han Market seafood
- 짜오 (Cháo) 죽 — 4.0⭐ — Vietnamese porridge
- 월남쌈 (Gỏi Cuốn) — 4.3⭐ — Spring rolls
- 고기 굽는 집 (BBQ) — 4.5⭐ — Pork belly BBQ

### Cafes (4)
- 콩카페 (Cộng Cà Phê) — 4.0⭐ — Coconut coffee
- 럭키카페 (LUK Cafe) — 4.5⭐ — Dragon Bridge view
- 워크샵 카페 — 4.6⭐ — Laptop-friendly
- 호이안 로스터리 — 4.4⭐ — Pour-over coffee

### Tourist Spots (4)
- 용다리 (Cầu Rồng) — 4.6⭐ — Dragon Bridge (free)
- 바나힐 (Bà Nà Hills) — 4.5⭐ — Golden Bridge (paid)
- 미케비치 (Mỹ Khê) — 4.7⭐ — Most beautiful beach (free)
- 손짜반도 (Sơn Trà) — 4.5⭐ — Monkey sanctuary (free)

### Massage/Spas (2)
- 갤럭시 스파 — 4.5⭐ — Korean staff
- 허브 스파 — 4.3⭐ — Herbal aromatherapy

### Convenience (2)
- 롯데마트 — 4.0⭐ — Korean food section
- 비나콘다 (Vincom) — 4.2⭐ — CGV cinema

### Emergency Contacts (8)
- 경찰(113), 소방서(114), 응급실(115)
- 한국 총영사관, 관광경찰
- 다낭 종합병원, 빈멕 국제병원, 24시 약국

## Cron Job

```
Name: danang-db-collector
Schedule: every 24h
Script: cd /root/danang-db && python3 collector.py
Silent: uses [SILENT] convention when nothing new added
```

## Search Examples

```bash
python3 search.py search "바다"      # Search for beach/seafood
python3 search.py category restaurant  # List all restaurants
python3 search.py emergency           # Show emergency contacts
python3 search.py stats               # DB statistics
```

## Target Audience

- **Korean-speaking tourists** in Da Nang
- Content in Korean with Vietnamese names as secondary
- Price in VND ranges familiar to Korean travelers
- Emergency numbers formatted for easy dialing
