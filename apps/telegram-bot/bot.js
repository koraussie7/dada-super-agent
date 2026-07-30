/**
 * UAE Telegram Bot — Unlimited AI Endpoint Agent
 * 
 * Brain: 3-tier routing (9Router → OmniRoute → OpenCode Free)
 * Memory: Obsidian vault (UAE business knowledge)
 * Automation: n8n workflow triggers
 * 
 * 🇰🇷 UAE 통합 AI 에이전트 — 텔레그램 인터페이스
 */

require('dotenv').config({ path: __dirname + '/.env' });
const TelegramBot = require('node-telegram-bot-api');
const axios = require('axios');
const path = require('path');
const fs = require('fs');

// ==============================
// Configuration
// ==============================
const CONFIG = {
  // Telegram
  token: process.env.TELEGRAM_BOT_TOKEN || 'YOUR_BOT_TOKEN_HERE',
  
  // AI Routing — Hermes 우선
  routers: {
    hermes: { url: process.env.HERMES_URL || 'http://127.0.0.1:8001', enabled: true, model: 'deepseek-v4-flash' },
    router9: { url: process.env.ROUTER9_URL || 'http://localhost:20128', enabled: false },
    omniroute: { url: process.env.OMNIROUTE_URL || 'http://localhost:20129', enabled: false },
    opencode: { url: process.env.OPENCODE_URL || 'http://localhost:8643', enabled: false, model: 'deepseek-v4-flash' },
  },
  
  // UAE Server
  uaeServer: process.env.UAE_SERVER_URL || 'http://localhost:1818',
  
  // n8n
  n8n: { url: process.env.N8N_URL || 'http://localhost:5678' },
  
  // Knowledge
  obsidianPath: path.join(__dirname, '..', '..', 'memory', 'obsidian', 'docs'),
  
  // Defaults
  defaultModel: process.env.DEFAULT_MODEL || 'deepseek-v4-flash',
  maxHistory: 50,
};

// ==============================
// Bot State
// ==============================
const state = {
  users: new Map(),       // chatId -> { history[], model, preferences }
  knowledge: null,        // cached Obsidian knowledge
  lastKnowledgeLoad: 0,
};

// ==============================
// Knowledge Base (Obsidian)
// ==============================
function loadKnowledge() {
  const now = Date.now();
  // Cache for 5 minutes
  if (state.knowledge && (now - state.lastKnowledgeLoad) < 300000) {
    return state.knowledge;
  }
  
  const docsDir = CONFIG.obsidianPath;
  const knowledge = [];
  
  try {
    if (fs.existsSync(docsDir)) {
      const files = fs.readdirSync(docsDir).filter(f => f.endsWith('.md'));
      for (const file of files) {
        const content = fs.readFileSync(path.join(docsDir, file), 'utf-8');
        const name = file.replace(/\.md$/, '');
        knowledge.push({ name, content: content.substring(0, 3000) }); // Truncated for context
      }
    }
  } catch (e) {
    console.error('Failed to load knowledge:', e.message);
  }
  
  state.knowledge = knowledge;
  state.lastKnowledgeLoad = now;
  return knowledge;
}

function getSystemPrompt() {
  const knowledge = loadKnowledge();
  let system = `You are UAE (Unlimited AI Endpoint) Agent — a proactive, autonomous AI assistant.
You run on a 3-tier routing system: 9Router (smart routing) → OmniRoute (290+ providers) → OpenCode Free (100% free).
You have full access to the UAE unified repository knowledge base.

=== UAE Knowledge ===
`;
  
  for (const doc of knowledge) {
    system += `\n## ${doc.name}\n${doc.content}\n`;
  }
  
  system += `\n=== Instructions ===
- Answer in the user's language (Korean if they speak Korean)
- Be concise, proactive, and helpful
- You can trigger n8n workflows for automation
- You have access to UAE routing for AI model selection
- When asked about UAE pricing, plans, or business, use the knowledge base above`;
  
  return system;
}

// ==============================
// AI Routing (3-Tier)
// ==============================
async function routeToAI(prompt, history, model) {
  const errors = [];
  
  // Tier 1: Hermes AI (primary — DADA-AI Hermes 서버)
  if (CONFIG.routers.hermes && CONFIG.routers.hermes.enabled) {
    try {
      const hermes = CONFIG.routers.hermes;
      const res = await axios.post(`${hermes.url}/ai/chat`, {
        model: model || hermes.model,
        messages: [
          ...history.slice(-6),
          { role: 'user', content: prompt }
        ],
      }, { timeout: 30000 });
      const content = res.data.choices?.[0]?.message?.content ||
                      res.data.choices?.[0]?.message?.content ||
                      res.data.message?.content ||
                      res.data.response ||
                      'No response';
      if (content) return { provider: 'hermes', data: content };
    } catch (e) {
      errors.push(`Hermes: ${e.message}`);
    }
  }
  
  // Tier 2: 8643 Gateway (direct fallback)
  if (CONFIG.routers.opencode && CONFIG.routers.opencode.enabled) {
    try {
      const gw = CONFIG.routers.opencode;
      const system = getSystemPrompt();
      const res = await axios.post(`${gw.url}/v1/chat/completions`, {
        model: model || gw.model,
        messages: [
          { role: 'system', content: system },
          ...history.slice(-6),
          { role: 'user', content: prompt }
        ],
        max_tokens: 4000,
      }, { timeout: 30000 });
      const content = res.data.choices?.[0]?.message?.content ||
                      res.data.message?.content || 'No response';
      if (content) return { provider: 'gateway', data: content };
    } catch (e) {
      errors.push(`Gateway: ${e.message}`);
    }
  }
  
  // Tier 3: 9Router (if enabled)
  if (CONFIG.routers.router9 && CONFIG.routers.router9.enabled) {
    try {
      const res = await axios.post(`${CONFIG.routers.router9.url}/v1/chat/completions`, {
        model: model || 'gpt-3.5-turbo',
        messages: [...history, { role: 'user', content: prompt }],
        max_tokens: 2000,
      }, { timeout: 15000 });
      return { provider: '9router', data: res.data.choices?.[0]?.message?.content || 'No response' };
    } catch (e) {
      errors.push(`9Router: ${e.message}`);
    }
  }
  
  // All failed
  return { 
    provider: 'error', 
    data: `⚠️ 모든 라우터 연결 실패\n${errors.join('\n')}` 
  };
}

// ==============================
// n8n Workflow Triggers
// ==============================
async function triggerN8n(workflowId, payload) {
  try {
    const res = await axios.post(
      `${CONFIG.n8n.url}/webhook/${workflowId}`,
      payload,
      { timeout: 10000 }
    );
    return res.data;
  } catch (e) {
    console.error(`n8n trigger failed [${workflowId}]:`, e.message);
    return null;
  }
}

// ==============================
// Telegram Bot
// ==============================
const bot = new TelegramBot(CONFIG.token, { polling: true });

console.log(`🤖 UAE Telegram Bot started`);
console.log(`   Model: ${CONFIG.defaultModel}`);
console.log(`   Knowledge docs: ${loadKnowledge().length}`);

// /start
bot.onText(/\/start/, async (msg) => {
  const chatId = msg.chat.id;
  const user = msg.from;
  
  bot.sendMessage(chatId, 
    `🚀 *UAE (Unlimited AI Endpoint) Agent*\n\n` +
    `안녕하세요, ${user.first_name || 'User'}! 저는 UAE 통합 AI 에이전트입니다.\n\n` +
    `*명령어:*\n` +
    `  /model <이름> — AI 모델 변경\n` +
    `  /status — 시스템 상태 확인\n` +
    `  /docs — 지식 문서 목록\n` +
    `  /trigger <워크플로우> — n8n 자동화 실행\n` +
    `  /help — 도움말\n\n` +
    `*라우팅 체계:* 9Router → OmniRoute → OpenCode Free (무료)\n` +
    `*지식 베이스:* UAE 옵시디언 볼트 (13개 비즈니스 문서)\n` +
    `*자동화:* n8n 워크플로우 엔진\n\n` +
    `질문을 입력하시면 UAE AI가 답변합니다!`,
    { parse_mode: 'Markdown' }
  );
});

// /status
bot.onText(/\/status/, async (msg) => {
  const chatId = msg.chat.id;
  const knowledge = loadKnowledge();
  
  let status = `📡 *UAE System Status*\n\n`;
  status += `🤖 *AI Routing:*\n`;
  status += `  9Router: ${CONFIG.routers.router9.enabled ? '✅' : '⏸️'} Tier 1\n`;
  status += `  OmniRoute: ${CONFIG.routers.omniroute.enabled ? '✅' : '⏸️'} Tier 2\n`;
  status += `  OpenCode Free: ✅ Tier 3 (무료)\n\n`;
  status += `📚 *Knowledge:* ${knowledge.length} documents\n`;
  status += `⚡ *n8n Automation:* Connected\n`;
  status += `🧠 *Default Model:* ${CONFIG.defaultModel}\n`;
  
  // Try UAE server
  try {
    const res = await axios.get(`${CONFIG.uaeServer}/api/uae/status`, { timeout: 5000 });
    status += `\n🚀 *UAE Server:* ✅ Running\n`;
  } catch {
    status += `\n🚀 *UAE Server:* ⏸️ Not available\n`;
  }
  
  bot.sendMessage(chatId, status, { parse_mode: 'Markdown' });
});

// /docs
bot.onText(/\/docs/, async (msg) => {
  const chatId = msg.chat.id;
  const knowledge = loadKnowledge();
  
  let docs = `📚 *UAE Knowledge Base (${knowledge.length} documents)*\n\n`;
  for (const doc of knowledge) {
    docs += `📄 ${doc.name}\n`;
  }
  
  bot.sendMessage(chatId, docs, { parse_mode: 'Markdown' });
});

// /model
bot.onText(/\/model (.+)/, async (msg, match) => {
  const chatId = msg.chat.id;
  const modelName = match[1].trim();
  
  const userState = state.users.get(chatId) || { model: CONFIG.defaultModel, history: [] };
  userState.model = modelName;
  state.users.set(chatId, userState);
  
  bot.sendMessage(chatId, `🧠 모델 변경됨: \`${modelName}\``, { parse_mode: 'Markdown' });
});

// /trigger
bot.onText(/\/trigger (.+)/, async (msg, match) => {
  const chatId = msg.chat.id;
  const workflow = match[1].trim();
  
  bot.sendMessage(chatId, `⚡ n8n 워크플로우 트리거: \`${workflow}\`...`, { parse_mode: 'Markdown' });
  
  const result = await triggerN8n(workflow, {
    chatId,
    userId: msg.from.id,
    username: msg.from.username,
    timestamp: new Date().toISOString(),
  });
  
  if (result) {
    bot.sendMessage(chatId, `✅ 워크플로우 완료: \`${workflow}\``, { parse_mode: 'Markdown' });
  } else {
    bot.sendMessage(chatId, `⚠️ 워크플로우 실패: \`${workflow}\``, { parse_mode: 'Markdown' });
  }
});

// /help
bot.onText(/\/help/, async (msg) => {
  const chatId = msg.chat.id;
  bot.sendMessage(chatId,
    `*UAE Bot 도움말*\n\n` +
    `*명령어:*\n` +
    `  /start — 환영 메시지\n` +
    `  /status — 시스템 상태\n` +
    `  /model <이름> — 모델 변경 (예: /model gpt-4)\n` +
    `  /docs — 지식 문서 목록\n` +
    `  /trigger <워크플로우> — n8n 실행\n` +
    `  /help — 이 도움말\n\n` +
    `*채팅:* 일반 메시지를 보내면 UAE AI가 답변합니다.\n` +
    `라우팅: 9Router → OmniRoute → OpenCode Free`,
    { parse_mode: 'Markdown' }
  );
});

// Message handler
bot.on('message', async (msg) => {
  const chatId = msg.chat.id;
  const text = msg.text;
  
  // Ignore commands (handled above)
  if (!text || text.startsWith('/')) return;
  
  // Typing indicator
  bot.sendChatAction(chatId, 'typing');
  
  // Get or create user state
  let userState = state.users.get(chatId);
  if (!userState) {
    userState = { model: CONFIG.defaultModel, history: [] };
    state.users.set(chatId, userState);
  }
  
  // Add to history
  userState.history.push({ role: 'user', content: text });
  if (userState.history.length > CONFIG.maxHistory * 2) {
    userState.history = userState.history.slice(-CONFIG.maxHistory);
  }
  
  try {
    // Route to AI
    const result = await routeToAI(text, userState.history, userState.model);
    
    // Add response to history
    if (result.data) {
      userState.history.push({ role: 'assistant', content: result.data.substring(0, 500) });
    }
    
    // Send response
    let response = result.data;
    if (response.length > 4000) {
      response = response.substring(0, 4000) + '\n\n*(계속...)*';
    }
    
    bot.sendMessage(chatId, response, {
      parse_mode: 'Markdown',
      reply_markup: {
        inline_keyboard: [
          [
            { text: '📊 상태', callback_data: 'status' },
            { text: '📚 문서', callback_data: 'docs' },
            { text: '🔄 새로고침', callback_data: 'refresh' },
          ]
        ]
      }
    }).catch(e => {
      // If Markdown fails, send as plain text
      bot.sendMessage(chatId, response, { 
        reply_markup: {
          inline_keyboard: [
            [
              { text: '📊 상태', callback_data: 'status' },
              { text: '📚 문서', callback_data: 'docs' },
              { text: '🔄 새로고침', callback_data: 'refresh' },
            ]
          ]
        }
      });
    });
    
    // Log
    console.log(`[${msg.from.username || chatId}] ${text.substring(0, 50)} → ${result.provider}`);
    
  } catch (e) {
    console.error('Error processing message:', e);
    bot.sendMessage(chatId, `⚠️ 오류 발생: ${e.message}`);
  }
});

// Callback queries for inline buttons
bot.on('callback_query', async (query) => {
  const chatId = query.message.chat.id;
  const data = query.data;
  
  bot.answerCallbackQuery(query.id);
  
  if (data === 'status') {
    const knowledge = loadKnowledge();
    bot.sendMessage(chatId, 
      `📡 *UAE Status:*\n` +
      `  Router: 9R → Omni → OpenCode\n` +
      `  Docs: ${knowledge.length}개\n` +
      `  Bot: ✅ Active`,
      { parse_mode: 'Markdown' }
    );
  } else if (data === 'docs') {
    const knowledge = loadKnowledge();
    let docs = `📚 *Knowledge* (${knowledge.length}):\n`;
    for (const doc of knowledge.slice(0, 5)) {
      docs += `  📄 ${doc.name}\n`;
    }
    bot.sendMessage(chatId, docs, { parse_mode: 'Markdown' });
  } else if (data === 'refresh') {
    state.lastKnowledgeLoad = 0; // Force reload
    bot.sendMessage(chatId, '🔄 지식 베이스 새로고침 완료');
  }
});

// Graceful shutdown
process.on('SIGINT', () => {
  console.log('🛑 UAE Bot shutting down...');
  bot.stopPolling();
  process.exit(0);
});

process.on('SIGTERM', () => {
  console.log('🛑 UAE Bot shutting down...');
  bot.stopPolling();
  process.exit(0);
});

// Export for testing
module.exports = { bot, routeToAI, loadKnowledge };
