# Food Delivery & Ride Hailing Clone Repos — Common Patterns

## FoodPanda Clone Patterns (HovVathana series)

The HovVathana FoodPanda clone suite consists of **4 separate Flutter repos**, all using **Firebase BaaS**:

| App | Repo | Role |
|-----|------|------|
| User | FoodPanda-Flutter-Clone-User | Customer ordering |
| Rider | FoodPanda-Flutter-Clone-Rider | Delivery person |
| Seller | FoodPanda-Flutter-Clone-Seller | Restaurant owner |
| Admin | FoodPanda-Flutter-Clone-Admin | Platform admin |

**Common deps**: firebase_core, firebase_auth, cloud_firestore, provider, shared_preferences  
**Additional deps per role**: Rider/Seller add firebase_storage, image_picker, google_maps_flutter  
**Target**: Flutter (Android + iOS + web + linux + macos + windows)

## Other FoodPanda Clones

| Repo | Author | Backend | Notes |
|------|--------|---------|-------|
| FoodPanda-Clone | irfanzahoor | ❌ None | Pure Flutter UI |
| Flutter-Food-Panda-Ui-Clone | axiftaj | ❌ None | Pure Flutter UI |

## inDrive Clone Patterns

| Repo | Author | Backend | Notes |
|------|--------|---------|-------|
| indriver_clone_flutter | various | ❌ None | Flutter UI only |

## Full-Stack Ride Hailing

| Repo | Author | Backend | Notes |
|------|--------|---------|-------|
| doz-app | (Go) | ✅ Go (7 microservices) | Gateway, Auth, User, Ride, Location, Notification, Rating. PostgreSQL + PostGIS, Redis. Rider/Driver Flutter apps + Next.js web app. Docker-compose ready. |

## Other Travel/Hotel Clones

| Repo | Author | Backend | Notes |
|------|--------|---------|-------|
| trivago_clone | jeet858 | ❌ None | Pure Flutter UI — maps, date picker, location search. No networking deps. |
| Staywise-AI-Travel-Planner | 28siddh | ✅ Node.js + Express + AI | Full-stack: MongoDB (Mongoose), Passport auth, Cloudinary, Mapbox. AI via Claude/Gemini/Groq SDKs. EJS templates. Needs .env with API keys. |

## Detection Heuristics

For food/ride clone repos, check pubspec.yaml in this order:
1. `firebase_core` → Firebase project (needs Firebase setup)
2. `cloud_firestore` → Firebase NoSQL DB
3. `google_maps_flutter` → uses maps (delivery/ride tracking)
4. `http` only → may call external API but server code not in this repo
5. No networking deps at all → UI-only

## AI SDK Detection

For AI-augmented apps (travel planners, chatbots, etc.), the presence of AI SDKs in `package.json` (or `requirements.txt`) does NOT mean they're actively used. Always verify with:

```bash
# Check if AI SDKs are actually imported
grep -rn "require('@anthropic-ai/sdk')\|require('@google/generative')\|require('groq-sdk')" controllers/routes/models/ --include="*.js"

# The actual AI call may use raw https.request to an OpenAI-compatible endpoint
# Example: Staywise project had 3 AI SDKs installed but 0 imported
# The real AI call was raw https to api.groq.com/openai/v1/chat/completions
```
