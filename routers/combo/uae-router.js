/**
 * UAE Unified AI Router — 9Router + OmniRoute + OpenCode 통합
 * 
 * 라우팅 체계:
 *   Tier 1: 9Router (구독 모델 + RTK 절약)
 *   Tier 2: OmniRoute (290개 프로바이더 fallback)
 *   Tier 3: OpenCode Free (완전 무료)
 */
class UAERouter {
  constructor(config = {}) {
    this.config = {
      '9router_port': 20128,
      'omniroute_port': 20129,
      'opencode_endpoint': 'https://api.opencode.ai/v1',
      fallback_timeout: 30000,
      ...config
    };
  }

  /**
   * 메인 라우팅: 9Router → OmniRoute → OpenCode
   */
  async route(model, messages, options = {}) {
    const errors = [];

    // Tier 1: 9Router
    try {
      const result = await this._call9Router(model, messages, options);
      if (result.success) return result;
    } catch (e) {
      errors.push({ tier: 1, error: e.message });
    }

    // Tier 2: OmniRoute
    try {
      const result = await this._callOmniRoute(model, messages, options);
      if (result.success) return result;
    } catch (e) {
      errors.push({ tier: 2, error: e.message });
    }

    // Tier 3: OpenCode Free
    try {
      const result = await this._callOpenCode(messages, options);
      if (result.success) return result;
    } catch (e) {
      errors.push({ tier: 3, error: e.message });
    }

    return { success: false, error: 'All tiers failed', errors };
  }

  /**
   * 9Router 호출
   */
  async _call9Router(model, messages, options) {
    const port = this.config['9router_port'];
    const url = `http://localhost:${port}/v1/chat/completions`;
    
    const response = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        model: model || 'auto',
        messages,
        temperature: options.temperature || 0.7,
        stream: options.stream || false,
        routing: 'smart' // 9Router 스마트 라우팅
      }),
      signal: AbortSignal.timeout(this.config.fallback_timeout)
    });

    if (!response.ok) throw new Error(`9Router: ${response.status}`);
    return { success: true, provider: '9router', data: await response.json() };
  }

  /**
   * OmniRoute 호출
   */
  async _callOmniRoute(model, messages, options) {
    const port = this.config['omniroute_port'];
    const url = `http://localhost:${port}/v1/chat/completions`;
    
    const response = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        model: model || 'auto',
        messages,
        temperature: options.temperature || 0.7,
        compression: options.compression || 95 // Caveman 압축
      }),
      signal: AbortSignal.timeout(this.config.fallback_timeout)
    });

    if (!response.ok) throw new Error(`OmniRoute: ${response.status}`);
    return { success: true, provider: 'omniroute', data: await response.json() };
  }

  /**
   * OpenCode Free 호출
   */
  async _callOpenCode(messages, options) {
    const endpoint = this.config.opencode_endpoint;
    const url = `${endpoint}/v1/chat/completions`;
    
    const response = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        model: 'opencode-free',
        messages,
        temperature: options.temperature || 0.7
      }),
      signal: AbortSignal.timeout(this.config.fallback_timeout * 2)
    });

    if (!response.ok) throw new Error(`OpenCode: ${response.status}`);
    return { success: true, provider: 'opencode-free', data: await response.json() };
  }

  /**
   * 상태 확인
   */
  async health() {
    const results = {};
    
    for (const [name, cmd] of Object.entries({
      '9router': `curl -s -o /dev/null -w '%{http_code}' http://localhost:${this.config['9router_port']}/health --connect-timeout 3`,
      'omniroute': `curl -s -o /dev/null -w '%{http_code}' http://localhost:${this.config['omniroute_port']}/health --connect-timeout 3`,
      'opencode-free': `curl -s -o /dev/null -w '%{http_code}' https://api.opencode.ai/v1/models --connect-timeout 5`
    })) {
      try {
        const { execSync } = require('child_process');
        const code = execSync(cmd, { encoding: 'utf8', timeout: 5000 }).trim();
        results[name] = code === '200' || code === '0' ? 'healthy' : 'unhealthy';
      } catch {
        results[name] = 'unreachable';
      }
    }
    return results;
  }
}

module.exports = UAERouter;
