# Google Places API (New) — Place Data Scraping Reference

Reference for using Google Places API (New) v1 to search, retrieve details, and import place data. Based on analysis of the TREK travel planner project at `/root/trek-src/server/`.

## Overview

The Google Places API (New) v1 uses REST endpoints with API keys and field masks. Unlike the deprecated Places API, the new version requires explicit field masks in the `X-Goog-FieldMask` header — without this, responses include minimal data.

## Setup

```bash
# Get an API key from Google Cloud Console
# 1. Create project: https://console.cloud.google.com/
# 2. Enable "Places API (New)"
# 3. Create API key under Credentials
# 4. (Optional) Restrict key to specific IPs/endpoints

# No SDK needed — just HTTP + API key
```

## Endpoints

### 1. Text Search (`searchPlaces`)

**URL:** `POST https://places.googleapis.com/v1/places:searchText`
**Purpose:** Search places by text query (name, address, category)

```bash
curl -s -X POST "https://places.googleapis.com/v1/places:searchText" \
  -H "Content-Type: application/json" \
  -H "X-Goog-Api-Key: $API_KEY" \
  -H "X-Goog-FieldMask: places.id,places.displayName,places.formattedAddress,places.location,places.rating,places.websiteUri,places.nationalPhoneNumber,places.types" \
  -d '{"textQuery": "다낭 한식당", "languageCode": "ko"}'
```

**Response shape:**
```json
{
  "places": [{
    "id": "ChIJ...",
    "displayName": { "text": "식당 이름" },
    "formattedAddress": "Da Nang, Vietnam",
    "location": { "latitude": 16.068, "longitude": 108.22 },
    "rating": 4.3,
    "websiteUri": "https://...",
    "nationalPhoneNumber": "+84...",
    "types": ["restaurant", "point_of_interest", "food"]
  }]
}
```

**Key:** Each place gets a `google_place_id` (`data.places[].id`) that can be used for detail lookups.

### 2. Place Details (`getPlaceDetails`)

**URL:** `GET https://places.googleapis.com/v1/places/{placeId}?languageCode=ko`
**Purpose:** Get opening hours, photos, reviews, editorial summary for a specific place

```bash
curl -s "https://places.googleapis.com/v1/places/ChIJ...?languageCode=ko" \
  -H "X-Goog-Api-Key: $API_KEY" \
  -H "X-Goog-FieldMask: id,displayName,formattedAddress,location,rating,userRatingCount,websiteUri,nationalPhoneNumber,regularOpeningHours,googleMapsUri"
```

**Expanded details** (adds `reviews`, `editorialSummary`):
```bash
-X-Goog-FieldMask: '...,reviews(5),editorialSummary'
```

### 3. Place Autocomplete

**URL:** `POST https://places.googleapis.com/v1/places:autocomplete`
**Purpose:** Search-as-you-type suggestions

```bash
curl -s -X POST "https://places.googleapis.com/v1/places:autocomplete" \
  -H "Content-Type: application/json" \
  -H "X-Goog-Api-Key: $API_KEY" \
  -d '{"input": "다낭 카페", "languageCode": "ko"}'
```

With location bias (rectangle bounding box):
```json
{
  "input": "다낭 카페",
  "languageCode": "ko",
  "locationBias": {
    "rectangle": {
      "low": { "latitude": 16.00, "longitude": 108.10 },
      "high": { "latitude": 16.10, "longitude": 108.30 }
    }
  }
}
```

### 4. Place Photos

**Two-step process:**

```bash
# Step 1: Get photo name from place details
# (requires photos field in field mask)
curl -s "https://places.googleapis.com/v1/places/ChIJ...?languageCode=ko" \
  -H "X-Goog-Api-Key: $API_KEY" \
  -H "X-Goog-FieldMask: photos(name)"

# Step 2: Fetch photo media
curl -s "https://places.googleapis.com/v1/places/ChIJ.../photos/photo_name/media?maxHeightPx=400" \
  -H "X-Goog-Api-Key: $API_KEY" -o /tmp/photo.jpg
```

### 5. Google Maps Shared List Import

For importing from a publicly shared Google Maps list URL (e.g., `https://maps.app.goo.gl/...`):

```python
import requests, json, re

# Step 1: Resolve short URL
resp = requests.get("https://maps.app.goo.gl/XXXX", allow_redirects=True)
resolved_url = resp.url

# Step 2: Extract list ID
list_id = None
m = re.search(r'placelists/list/([A-Za-z0-9_-]+)', resolved_url)
if m: list_id = m.group(1)
if not list_id:
    m = re.search(r'!2s([A-Za-z0-9_-]{15,})', resolved_url)
    if m: list_id = m.group(1)

# Step 3: Fetch list data (internal Google Maps API — undocumented)
resp = requests.get(
    f"https://www.google.com/maps/preview/entitylist/getlist?"
    f"authuser=0&hl=en&gl=us&pb=!1m1!1s{list_id}!2e2!3e2!4i500!16b1",
    headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                      "AppleWebKit/537.36 Chrome/120.0.0.0"
    }
)
raw = resp.text
json_str = raw[raw.index('\n') + 1:]
data = json.loads(json_str)

# Step 4: Extract places
list_name = data[0][4]
items = data[0][8]
for item in items:
    lat = item[1][5][2]
    lng = item[1][5][3]
    name = item[2]
    note = item[3]
```

## Fallback: OpenStreetMap (No API Key Needed)

When no Google API key is available, use Nominatim (free, no key):

```bash
# Free-form search
curl -s "https://nominatim.openstreetmap.org/search?q=다낭+한식당&format=json&limit=10&accept-language=ko"

# Reverse geocode
curl -s "https://nominatim.openstreetmap.org/reverse?lat=16.068&lon=108.22&format=json"

# Lookup by OSM ID
curl -s "https://nominatim.openstreetmap.org/lookup?osm_ids=R12345&format=json"
```

**Limitations:** Nominatim has rate limits (1 req/sec), no opening hours, no ratings, no photos.

## Caching Strategy (From TREK)

```sql
-- Place details cache with 7-day TTL
CREATE TABLE place_details_cache (
    place_id TEXT,
    lang TEXT,
    expanded INTEGER,  -- 0=basic, 1=includes reviews
    payload_json TEXT,
    fetched_at INTEGER,
    PRIMARY KEY (place_id, lang, expanded)
);
```

## Korean-Language Business Scraping Patterns

For scraping Korean businesses in Da Nang:

```python
queries = [
    "다낭 한식당",
    "다낭 한국식당",
    "다낭 카페",
    "다낭 한국 업소",
    "다낭 마사지 한국",
    "다낭 관광지",
    "다낭 숙소",
]

# For each query, search → get place IDs → store in DB → get details later
for q in queries:
    results = google_text_search(q, lang="ko")
    for place in results["places"]:
        place_id = place["id"]
        name = place["displayName"]["text"]
        address = place.get("formattedAddress", "")
        lat = place["location"]["latitude"]
        lng = place["location"]["longitude"]
        rating = place.get("rating")
        # Store in DB...
```

## Key Differences from Old Places API

| Feature | Old API (deprecated) | New API (v1) |
|---------|---------------------|-------------|
| Auth | `key` query param | `X-Goog-Api-Key` header |
| Field selection | `fields` param | `X-Goog-FieldMask` header |
| Search | `nearbysearch/json` | `places:searchText` POST |
| Text search | `textsearch/json` | `places:searchText` POST |
| Place ID format | `ChIJ...` | Same |
| Photo API | `/photo` GET | `/photos/NAME/media` GET |
| Reviews | In basic response | Only with explicit field mask + expanded mode |

## Rate Limits & Quotas

- **$200/month free credit** (all Google Cloud APIs)
- Places API: ~$0.003–0.01 per request (varies by endpoint)
- Text search: ~$0.003/request
- Place details: ~$0.003/request
- Photo: ~$0.002/request
- **With $200 free credit ≈ 50,000–66,000 requests/month free**
