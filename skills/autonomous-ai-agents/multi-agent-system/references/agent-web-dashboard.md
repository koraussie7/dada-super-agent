---
name: agent-web-dashboard
description: Build web-based control dashboards for multi-agent systems — agent selector dropdown, CLI command bar, status monitoring, and agent chat integration via backend API
---

# Agent Web Dashboard

A reusable pattern for building a web-based control panel that lets users interact with backend AI agents through a CLI-style interface with agent selection.

## When to Use

- Building an admin control panel for a multi-agent system
- Adding a command-line interface to a web dashboard
- Creating agent ON/OFF toggles, status display, and live chat input
- Any project where users need to select a target agent and send it commands

## Core Architecture

```
┌─────────────────────────────────────────────────────┐
│  Agent Selector Dropdown  [Clear]    Mode Badge     │
│  ┌───────────────────────────────────────────────┐  │
│  │ $ / agent_name >  input [Enter]              │  │
│  └───────────────────────────────────────────────┘  │
│  Output Panel (agent replies, status messages)      │
├─────────────────────────────────────────────────────┤
│  Agent List (clickable rows with status/tokens)     │
│  Summary / Token Usage / Blackboard                 │
└─────────────────────────────────────────────────────┘
```

## Key Components

### 1. Agent Selector Dropdown
- Dropdown `<select>` populated from backend `/agents/dashboard` API
- Visual mode indicator badge: `⌨ CLI` mode vs `▶ agent_name` mode
- ✕ Clear button to return to CLI mode
- Clicking an agent row in the list auto-selects it
- Quick-switch via `@agent_name` syntax in the CLI

### 2. CLI Command Bar
- Text input fires on Enter
- Arrow key history navigation (separate from terminal history)
- Dynamic prompt: `$` in CLI mode, `agent_name >` in agent mode
- Placeholder text changes based on mode

### 3. Agent Chat Integration
- Posts to `POST /agents/chat` with `{user_id, message, session_id, language, direct_domain}`
- Displays agent reply formatted in output panel
- Graceful error handling for unknown domains, disabled agents, network failures

### 4. Agent System Management
- Toggle ON/OFF via `POST /agents/{id}/toggle`
- Set instructions via `POST /agents/{id}/instructions`
- Create sub-agents via `POST /agents/create`
- Real-time status updates (5-second polling interval)

### 5. Fallback Routing
- Unknown CLI commands route to the first enabled agent
- `@agent_name message` syntax for quick one-shot messages

## Typical API Contract

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/agents/dashboard` | Full dashboard state (agents, tokens, blackboard) |
| POST | `/agents/{id}/toggle` | Enable/disable agent |
| POST | `/agents/{id}/instructions` | Set work instruction |
| POST | `/agents/create` | Register new sub-agent |
| POST | `/agents/chat` | Send message to an agent |

## Pitfalls

### ❌ CSS inside `<script>` tag
The biggest hidden trap: placing CSS selectors (`.class-name{...}`) inside a `<script>` tag causes an **Uncaught SyntaxError** that kills the entire JavaScript block silently. The dashboard appears to load (HTML renders) but nothing works — no agent selection, no CLI input. Always verify CSS is in `<style>` tags, not inside `<script>`.

### ❌ Direct domain routing vs supervisor fallback
When `direct_domain` is set in the chat request but the agent isn't in the backend's `DOMAIN_AGENTS` map, the request falls through to the supervisor classifier. This is fine for general queries but won't give you the specific agent's specialized behavior. Design your API to handle both routing modes.

### ❌ Agent list click propagation
When making agent rows clickable (for select-on-click), stop propagation on toggle buttons to prevent double-firing: `event.stopPropagation()` on the button click handler.

### ❌ Polling vs WebSocket
5-second polling via `setInterval(loadDashboard, 5000)` works for moderate traffic but doesn't scale. For higher-frequency updates, implement WebSocket or Server-Sent Events.

## Verification

- Open dashboard → agent list populates with correct names and statuses
- Select agent from dropdown → prompt changes to `agent_name >`
- Type message + Enter → reply appears in output panel within a few seconds
- Toggle ON/OFF → state reflects immediately
- Quick `@agent_name message` → switches and sends in one step
- Browser console has zero JavaScript errors
