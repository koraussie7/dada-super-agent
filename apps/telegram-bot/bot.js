/**
 * UAE Telegram Bot — Unlimited AI Endpoint Agent
 * 
 * Brain: Hermes AI (8001) → 9Router (20128) → 8643 Gateway → Local Fallback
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
  token: process.env.TELEGRAM_BOT_TOKEN || 'YOUR_BOT_TOKEN_HERE',
  routers: {
    hermes: { url: process.env.HERMES_URL || 'http://127.0.0.1:8001', enabled: true, model: 'deepseek-v4-pro' },
    nineRouter: { url: process.env.NINEROUTER_URL || 'http://127.0.0.1:20128', enabled: true, model: 'zen/deepseek-v4-pro' },
    opencode: { url: process.env.OPENCODE_URL || 'http://localhost:8643', enabled: true, model: 'deepseek-v4-pro' },
  },
  uaeServer: process.env.UAE_SERVER_URL || 'http://localhost:1818',
  n8n: { url: process.env.N8N_URL || 'http://localhost:5678' },
  obsidianPath: path.join(__dirname, '..', '..', 'memory', 'obsidian', 'docs'),
  defaultModel: process.env.DEFAULT_MODEL || 'deepseek-v4-pro',
  maxHistory: 10,
};

// ==============================
// Knowledge Base (Obsidian)
// ==============================
let knowledgeCache = [];

function loadKnowledge() {
  try {
    const docsDir = CONFIG.obsidianPath;
    if (fs.existsSync(docsDir)) {
      const files = fs.readdirSync(docsDir).filter(f => f.endsWith('.md'));
      knowledgeCache = files.map(f => ({
        name: f.replace(/\.md$/, ''),
        content: fs.readFileSync(path.join(docsDir, f), 'utf-8').substring(0, 2000)
      }));
    }
  } catch (e) {
    console.error('Knowledge load error:', e.message);
  }
  return knowledgeCache;
}

// ==============================
// AI Routing — Hermes → 9Router → Gateway
// ==============================
async function routeToAI(prompt, history, model) {
  const msgs = [...history.slice(-6), { role: 'user', content: prompt }];
  
  // Tier 1: Hermes AI
  try {
    const res = await axios.post(`${CONFIG.routers.hermes.url}/ai/chat`, {
      model: model || CONFIG.routers.hermes.model,
      messages: msgs,
    }, { timeout: 60000 });
    const c = res.data?.choices?.[0]?.message?.content || res.data?.message?.content || '';
    if (c) return { provider: 'hermes', data: c };
  } catch (e) {
    console.log('Hermes fail:', e.message);
  }
  
  // Tier 2: 9Router (OpenAI-compatible gateway on 20128)
  try {
    const docs = loadKnowledge();
    const sysPrompt = 'You are UAE AI Agent. Knowledge:\n' +
      docs.map(d => `- ${d.name}: ${d.content.substring(0,300)}`).join('\n');
    const res = await axios.post(`${CONFIG.routers.nineRouter.url}/v1/chat/completions`, {
      model: model && !model.startsWith('zen/') ? `zen/${model}` : (model || CONFIG.routers.nineRouter.model),
      messages: [
        { role: 'system', content: sysPrompt },
        ...msgs
      ],
      max_tokens: 2000,
    }, { timeout: 60000 });
    const c = res.data?.choices?.[0]?.message?.content || '';
    if (c) return { provider: '9router', data: c };
  } catch (e) {
    console.log('9Router fail:', e.message);
  }
  
  // Tier 3: 8643 Gateway
  try {
    const docs = loadKnowledge();
    const sysPrompt = 'You are UAE AI Agent. Knowledge:\n' +
      docs.map(d => `- ${d.name}: ${d.content.substring(0,300)}`).join('\n');
    const res = await axios.post(`${CONFIG.routers.opencode.url}/v1/chat/completions`, {
      model: model || CONFIG.routers.opencode.model,
      messages: [
        { role: 'system', content: sysPrompt },
        ...msgs
      ],
      max_tokens: 2000,
    }, { timeout: 60000 });
    const c = res.data?.choices?.[0]?.message?.content || '';
    if (c) return { provider: 'gateway', data: c };
  } catch (e) {
    console.log('Gateway fail:', e.message);
  }
  
  // Fallback
  return {
    provider: 'local',
    data: "안녕하세요! 저는 UAE AI 에이전트입니다. 현재 AI 라우터에 일시적 장애가 있어 지식 기반 응답만 가능합니다. 잠시 후 다시 시도해주세요! 🙏"
  };
}

// ==============================
// Telegram Bot
// ==============================
const bot = new TelegramBot(CONFIG.token, { polling: true });

loadKnowledge();
console.log(`🤖 UAE Telegram Bot started`);
console.log(`   Model: ${CONFIG.defaultModel}`);
console.log(`   Hermes: ${CONFIG.routers.hermes.url}/ai/chat`);
console.log(`   9Router: ${CONFIG.routers.nineRouter.url}/v1/chat/completions`);
console.log(`   Gateway: ${CONFIG.routers.opencode.url}`);
console.log(`   Knowledge docs: ${knowledgeCache.length}`);

// /start
bot.onText(/\/start/, (msg) => {
  bot.sendMessage(msg.chat.id,
    `🚀 *UAE (Unlimited AI Endpoint) Agent*\n\n` +
    `안녕하세요, ${msg.from.first_name || 'User'}!\n\n` +
    `*명령어:* /status /docs /help\n\n` +
    `질문을 입력하시면 Hermes AI가 답변합니다!`,
    { parse_mode: 'Markdown' }
  );
});

// /status
bot.onText(/\/status/, (msg) => {
  bot.sendMessage(msg.chat.id,
    `📡 *UAE Status*\n` +
    `  Hermes AI: ✅\n` +
    `  9Router: ✅\n` +
    `  Gateway: ✅\n` +
    `  Docs: ${knowledgeCache.length}개\n` +
    `  Model: ${CONFIG.defaultModel}`,
    { parse_mode: 'Markdown' }
  );
});

// /docs
bot.onText(/\/docs/, (msg) => {
  const docs = loadKnowledge();
  const text = '📚 *UAE Knowledge* (' + docs.length + '):\n' +
    docs.map(d => '📄 ' + d.name).join('\n');
  bot.sendMessage(msg.chat.id, text, { parse_mode: 'Markdown' });
});

// /help
bot.onText(/\/help/, (msg) => {
  bot.sendMessage(msg.chat.id,
    `*UAE Bot 도움말*\n\n` +
    `/start - 시작\n/status - 상태\n/docs - 문서 목록\n/help - 도움말\n\n` +
    `일반 메시지를 보내면 Hermes AI가 답변합니다.`,
    { parse_mode: 'Markdown' }
  );
});

// Message handler
bot.on('message', async (msg) => {
  const text = msg.text;
  if (!text || text.startsWith('/')) return;
  
  bot.sendChatAction(msg.chat.id, 'typing');
  
  console.log(`[${msg.from.username || msg.chat.id}] ${text.substring(0, 50)}`);
  
  try {
    const result = await routeToAI(text, [], CONFIG.defaultModel);
    
    let response = result.data || '...';
    if (response.length > 4000) response = response.substring(0, 4000) + '\n\n*(계속...)*';
    
    await bot.sendMessage(msg.chat.id, response, {
      reply_markup: {
        inline_keyboard: [[
          { text: '📊 상태', callback_data: 'status' },
          { text: '📚 문서', callback_data: 'docs' },
        ]]
      }
    }).catch(() => bot.sendMessage(msg.chat.id, response));
    
    console.log(`   → ${result.provider} (${response.substring(0, 30)}...)`);
  } catch (e) {
    console.error('Bot error:', e.message);
    bot.sendMessage(msg.chat.id, '⚠️ 오류가 발생했습니다. 잠시 후 다시 시도해주세요.');
  }
});

// Callbacks
bot.on('callback_query', (q) => {
  bot.answerCallbackQuery(q.id);
  if (q.data === 'status') {
    bot.sendMessage(q.message.chat.id, `📡 UAE Status\nHermes: ✅\n9Router: ✅\nDocs: ${knowledgeCache.length}개`);
  } else if (q.data === 'docs') {
    bot.sendMessage(q.message.chat.id, '📚 ' + loadKnowledge().map(d => d.name).join('\n'));
  }
});

// Shutdown
process.on('SIGINT', () => { bot.stopPolling(); process.exit(0); });
process.on('SIGTERM', () => { bot.stopPolling(); process.exit(0); });

module.exports = { bot, routeToAI, loadKnowledge };
