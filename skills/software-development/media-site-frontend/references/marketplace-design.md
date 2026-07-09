# Marketplace / E-Commerce Clone Design Reference

## Overview
Full design plan for a 헬로마켓-style C2C secondhand marketplace with USDT TRC-20 escrow payments. Built with Next.js 15 + Prisma + Tailwind.

## 8 Pages Design

| # | Page | Route | Key Components |
|---|------|-------|---------------|
| 1 | 메인 홈 | `/` | ProductCard grid, CategoryBar, SearchBar |
| 2 | 상품 상세 | `/products/[id]` | ImageSlider, SellerInfo, EscrowCTA |
| 3 | 상품 등록 | `/products/new` | ImageUpload, Form Fields, CategoryPicker |
| 4 | 에스크로 결제 | `/checkout/[id]` | USDT Payment, Escrow Status, WalletConnect |
| 5 | 채팅 | `/chat/[room]` | RealTime Chat, ProductCard Mini, SendLink |
| 6 | 마이페이지 | `/mypage` | Tabs (sold/bought/wish), InProgress, Settings |
| 7 | 회원가입/로그인 | `/auth` | Email/Password, SocialLogin, WalletRegister |
| 8 | 관리자 | `/admin` | Dashboard stats, EscrowManagement, Reports |

## Prisma Data Models

### User
- id (cuid), email (unique), passwordHash, nickname, location, avatarUrl
- rating (Float, default 5.0), reviewCount (Int, default 0)
- usdtWallet (String?), TRC-20 wallet address
- role: "user" | "admin"
- relations: products, chats, transactions

### Product
- id, title, description, price (Int, KRW), priceUsdt (Float?)
- category, images (String[]), location, status
- status: "active" | "reserved" | "sold" | "deleted"
- escrowOnly (Boolean, default false)
- sellerId → User

### Chat & Message
- Chat: productId, buyerId, sellerId → User
- Message: content, isSystem (Boolean), senderId, chatId

### Transaction (Escrow)
- amountKrw (Int), amountUsdt (Float)
- status: "pending" → "escrow_held" → "shipping" → "buyer_confirmed" → "completed"
- OR: "refund_requested" → "refunded"
- escrowTxHash, refundTxHash, releaseTxHash (TRC-20 tx hashes)
- escrowAddress (String), the escrow wallet address
- productId, buyerId, sellerId

## USDT Escrow Flow

```
Buyer → sends USDT to Platform Escrow Wallet
        → DB: status = "escrow_held"
Seller → ships item
        → DB: status = "shipping"
Buyer → confirms receipt
        → Platform releases USDT to Seller wallet
        → DB: status = "completed"
```

### TRC-20 Integration Points
- Monitor USDT transfers to escrow wallet (scan tronscan API or full node)
- Generate escrow wallet per transaction (deterministic or hot wallet)
- Release funds via signed transaction when buyer confirms
- Handle refund: return USDT to buyer minus network fee

## Tech Stack

| Layer | Choice |
|-------|--------|
| Framework | Next.js 15 App Router |
| Language | TypeScript 5.x |
| CSS | Tailwind CSS v4 |
| DB | PostgreSQL 16 |
| ORM | Prisma 6.x |
| Storage | Cloudflare R2 (image upload) |
| Auth | NextAuth.js v5 |
| Chat | WebSocket (socket.io or Pusher) |
| Escrow | USDT TRC-20 via tronweb or tronpy |
| Deploy | 225 server (Docker + Nginx) |

## Implementation Order (8 Days)

| Phase | Days | What |
|-------|------|------|
| 1 | 1 | Project setup, DB schema, Layout |
| 2 | 1 | Auth (NextAuth + social + wallet) |
| 3 | 2 | Product CRUD + Image upload + Search |
| 4 | 1 | Chat (WebSocket) + Product linking |
| 5 | 2 | USDT Escrow (send, hold, release) |
| 6 | 1 | Deploy + domain + SSL |

## Key UX Patterns
- Mobile-first responsive (C2C is mobile-heavy)
- Grid layout for product cards (responsive: 2→3→4 cols)
- Infinite scroll or pagination
- Real-time chat status badges
- Escrow status progress bar (pending → held → shipped → done)
