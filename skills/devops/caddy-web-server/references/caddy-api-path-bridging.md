# API Path Bridging — Caddy Prefix Strip + Backend Adapter

When a frontend (Next.js, Vue, Flutter web) makes API calls to a backend on the **same domain** under `/api/*`, but the backend expects different paths or response formats:

## Caddy Layer: Prefix Stripping

```caddy
fan.example.com {
    # Strip /api prefix before proxying to backend
    handle /api/* {
        uri strip_prefix /api
        reverse_proxy localhost:5000
    }
    # Frontend
    reverse_proxy localhost:3001
}
```

Without `uri strip_prefix /api`, the backend receives `/api/authen/email/login` instead of `/authen/email/login` and returns 404.

## Backend Layer: Adapter Controller (NestJS)

When the frontend (built with hardcoded env vars) expects different API paths/response format than the backend provides, create an adapter:

```typescript
// authen-email.controller.ts — new controller matching frontend's expected paths
@Controller('authen/email')
export class AuthenEmailController {
  constructor(
    private readonly authService: AuthService,
    private readonly prisma: PrismaService,
  ) {}

  @Post('login')
  @HttpCode(HttpStatus.OK)
  async login(@Body() dto: AuthDto) {
    // 1. Delegate to existing backend logic
    const tokenResult: any = await this.authService.signin(dto);
    
    // 2. Fetch user data for response
    const user: any = await this.prisma.user.findUnique({
      where: { email: dto.email },
    });

    // 3. Wrap in frontend-expected format
    return {
      code: 1101,  // frontend checks this code
      data: {
        idx: user.id,
        email: user.email,
        nickname: user.firstName || user.email?.split('@')[0],
        access_token: tokenResult.access_token,
      },
    };
  }
}
```

Register in module:
```typescript
@Module({
  imports: [...],
  controllers: [AuthController, AuthenEmailController],  // ← add adapter
  providers: [...],
})
export class AuthModule {}
```

## When to Use

| Scenario | Approach |
|----------|----------|
| Frontend is **already built** (Next.js hardcoded env) | Backend adapter (no rebuild needed) |
| Frontend can be rebuilt | Update env vars and rebuild |
| Multiple frontends (mobile + web) share one backend | Add routes at the Caddy level with path rewrites |

## Pitfalls

- **Path priority:** Caddy `handle /api/*` with `uri strip_prefix /api` only strips path prefix, NOT the request body or headers. Ensure the backend can handle the body format the frontend sends.
- **Response format mismatch:** The backend may return `{ access_token: "..." }` while the frontend expects `{ code: 1101, data: { user, token } }`. The adapter controller must transform the response.
- **Prisma model mismatch:** Frontend may expect user fields (`nickname`, `img_url`, `point`) that don't exist in the DB schema. Return sensible defaults (empty string, 0) until the schema is extended.
- **NestJS type errors:** If using an older TypeScript compiler, decorator errors are pre-existing and don't affect runtime. The `nest build` command uses SWC which ignores strict type checks.
