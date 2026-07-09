# PHP/Laravel Minima RPC 통합 (Port 9005)

MDS (port 9003) 대신 RPC (port 9005)를 직접 호출하는 PHP 패턴.

## MinimaRpcService

```php
<?php

namespace App\Services;

use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Log;

class MinimaRpcService
{
    protected string $host;
    protected int $port;
    protected string $password;
    protected bool $ssl;

    public function __construct()
    {
        $this->host = config('minima.rpc_host', '172.20.0.1');
        $this->port = (int) config('minima.rpc_port', 9005);
        $this->password = config('minima.rpc_password', '');
        $this->ssl = (bool) config('minima.rpc_ssl', true);
    }

    protected function baseUrl(): string
    {
        $scheme = $this->ssl ? 'https' : 'http';
        return "{$scheme}://{$this->host}:{$this->port}";
    }

    public function sendCommand(string $command, array $params = []): ?array
    {
        $url = $this->baseUrl() . '/' . $command;
        try {
            $response = Http::timeout(10)
                ->withOptions(['verify' => false])
                ->withBasicAuth($this->password, '')
                ->post($url, $params);
            if ($response->successful()) return $response->json();
            Log::error('Minima RPC error', [
                'command' => $command,
                'status' => $response->status(),
                'body' => $response->body(),
            ]);
        } catch (\Exception $e) {
            Log::error('Minima RPC exception', [
                'command' => $command,
                'error' => $e->getMessage(),
            ]);
        }
        return null;
    }

    public function sendDada(string $toAddress, int $amount, string $tokenId): ?array
    {
        return $this->sendCommand('send', [
            'address' => $toAddress,
            'amount' => $amount,
            'tokenid' => $tokenId,
        ]);
    }

    public function getBalance(): ?array
    {
        return $this->sendCommand('balance');
    }

    public function newAddress(): ?string
    {
        $result = $this->sendCommand('newaddress');
        return $result['response'] ?? null;
    }
}
```

## .env

```
MINIMA_RPC_HOST=172.20.0.1
MINIMA_RPC_PORT=9005
MINIMA_RPC_PASSWORD=privseairpc
MINIMA_RPC_SSL=true
```

## RPC vs MDS 차이

| | RPC (9005) | MDS (9003) |
|---|---|---|
| 프로토콜 | HTTP POST | HTTPS + long-poll |
| 인증 | HTTP Basic Auth | URL param `pwd=` |
| 응답 | 즉시 JSON | 스트리밍 JSON (개행 구분) |
| 실행 조건 | `-rpc` 플래그 필요 | `-mdsenable` 플래그 필요 |
| PHP 연동 | 간단 (Http facade) | 복잡 (스트림 파싱 필요) |

## 주의사항

- Minima 자체서명 인증서: `verify => false` 필수
- RPC는 Docker 내부 Minima의 IP가 호스트와 다름 (보통 `172.20.0.1`)
- RPC 명령어는 key=value 형식: `send tokenid:0x... address:0x... amount:100`
- Console/tmux 명령어는 positional args: `send 0x... 100 TOKEN_NAME`
