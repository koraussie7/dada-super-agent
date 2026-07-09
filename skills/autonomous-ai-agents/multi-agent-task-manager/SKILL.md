---
name: multi-agent-task-manager
description: Task Manager for 4 tmux-based Hermes worker agents. Receive tasks from Danang, delegate to agents 1-4, check status, report back.
---

# Multi-Agent Task Manager

## Architecture
- **Main Hermes (me)** — Task Manager: receives requests from Danang, delegates, checks results
- **4 Worker Agents** — agent-1 ~ agent-4 running in tmux
  - Profiles: `agent-1` through `agent-4` (cloned from default)
  - Each runs `hermes -p agent-N chat` inside a tmux session

## Commands

### Delegate a task to a specific agent
```bash
~/delegate.sh <1-4> "task description"
```
Or via terminal:
```bash
tmux send-keys -t agent-<N> "task" Enter
```

### Check agent status / output
```bash
~/agent-status.sh        # All agents
~/agent-status.sh <N>    # Specific agent
```
Or via terminal:
```bash
tmux capture-pane -t agent-<N> -p | tail -10
```

### Broadcast task to all agents
```bash
~/agent-broadcast.sh "task for everyone"
```

### Attach to an agent's tmux session
```bash
~/agent-attach.sh <N>
```
Or: `tmux attach-session -t agent-<N>`

### One-shot task (used in cron)
```bash
hermes -p agent-<N> chat -q "task"
```

## Workflow for Task Manager

When Danang gives a task:

1. **Assess** — Is this a simple task I can do myself, or should I delegate?
   - Simple: handle directly
   - Complex / parallel: delegate

2. **Delegate** — Send task to an available agent
   - Check which agents are free via `~/agent-status.sh`
   - Use `~/delegate.sh <N> "task"` to send
   
3. **Monitor** — Check progress
   - Use `~/agent-status.sh` periodically
   - For long tasks, notify Danang of progress

4. **Report** — Summarize results to Danang

## Cron-based parallel execution
For scheduling parallel tasks via cron:
```bash
hermes -p agent-1 chat -q "task1" &
hermes -p agent-2 chat -q "task2" &
hermes -p agent-3 chat -q "task3" &
hermes -p agent-4 chat -q "task4" &
wait
```

## Pitfalls
- Agents should not receive new tasks while still processing
- Check agent status before delegating — if still processing, wait or use a different agent
- Agents use the same model/provider as default profile
- Long tasks may need the cron-based approach instead of tmux send-keys
- For `hermes -p agent chat -q` one-shot tasks, the response goes to stdout (not tmux)

### 🔴 Cross-Agent Code Divergence
When multiple agents independently implement code for the same feature (e.g., agent-2 writes a `HotelService`, agent-4 writes a UI screen that consumes it), their APIs WILL diverge. One may use `HotelBid` and `selectBid()`, the other may use `Booking` and `confirmBooking()`. This causes `Type 'HotelBid' not found` at build time.

**Prevention:** Before delegating related tasks to different agents, define the shared service contract first: class names, method signatures, getter names. Write it to a shared context file that all agents can reference.

**Detection:** Run `flutter build web --release 2>&1 | grep -i \"Error:\" | head -20` after all agents finish — it catches all API mismatches at once.

**Fix:** Pick ONE agent's service implementation (preferably the one sent by the user) and reconcile the other agent's UI code to match. Use `write_file` to overwrite the service file with the user's canonical version.

### 📝 TeamChat Task Protocol
Danang often sends tasks through TeamChat (`https://privseai.com/teamchat/`) with this pattern:
1. A message like `"agent2 task"` or `"agent3 task"` as the header
2. A subsequent message with the code blob (can be 3000-7000+ chars)
3. Agent-number prefix in the message tells you which agent it's for

**Reading TeamChat messages:**
```bash
python3 -c "
import json
with open('/var/www/privseai/puter-apps/teamchat/messages.json') as f:
    msgs = json.load(f)
for m in msgs[-5:]:
    print(f'[{m[\"time\"]}] {m[\"author\"]}: {m[\"text\"][:100]}')
"
```

**Code blob delivery:** TeamChat truncates messages at ~6880 chars. For large code files:
1. The complete code may not be in TeamChat — parts may be missing
2. Tell the receiving agent: "코드가 중간에 잘렸어. 빠진 부분은 네가 완성해줘"
3. Or fetch from TeamChat and save to a temp file, then tell the agent to read it:
   ```bash
   python3 -c "..." > /tmp/code_blob.txt
   tmux send-keys -t agent-<N> "Code saved at /tmp/code_blob.txt. Read and create the file." Enter
   ```

### ⏹️ Interrupting a Stuck Agent
When an agent runs a very broad search (e.g., `os.walk(\"/root\")` looking for files) that takes too long:
```bash
tmux send-keys -t agent-<N> C-c   # Send Ctrl+C interrupt
sleep 2
tmux send-keys -t agent-<N> "Task 취소! 다시 정확히 알려줄게: <specific context>" Enter
```

### 🔄 Building After Agent Tasks Complete
After all agents finish their code work:
1. **Reconcile APIs** — Check for mismatches between service and screen files
2. **Fix imports** — Add missing imports (e.g., `hotel_bid_screen.dart` needs `import 'hotel_bid_screen.dart'` in the referring file)
3. **Fix navigation** — Named routes may not be registered. Use direct `Navigator.push(MaterialPageRoute(...))` instead
4. **Build** — `flutter build web --release 2>&1 | grep -i \"Error:\"` — fix all errors, rebuild
5. **Deploy** — Copy build output to Caddy root, purge Cloudflare cache

## Additional References

- **references/external-integration-pattern.md** — Reusable pattern for Hyperspace/ISEK/AGiXT integrations: server.py proxy, Flutter service/screen layers, Provider registration, DS launcher navigation, Puter subdomain setup.
- **references/cronjob-worker-pattern.md** — Async background workers via cronjob tool: run independent tasks without blocking the main conversation. Preferred when Danang wants background work + instant responses.

### Interrupting a Stuck Agent
When an agent is running a very broad search (e.g., `os.walk("/root")` looking for FastAPI files) that takes too long:
```bash
tmux send-keys -t agent-<N> C-c   # Send Ctrl+C interrupt
sleep 2
tmux send-keys -t agent-<N> "More focused task description" Enter
```

### Task Refinement
If an agent goes down the wrong path, interrupt and provide more precise context:
```bash
tmux send-keys -t agent-<N> C-c
sleep 1
tmux send-keys -t agent-<N> "Task 취소! 더 정확한 정보: <specific details>" Enter
```

### Delegating TeamChat Tasks — Server Team Chat (messages.json)
Danang distinguishes between the Web UI (`privseai.com/teamchat/`) and the **서버팀챗 (server team chat)** = the raw `messages.json` file. When Danang says "서버팀챗" or "여기말고 서버팀챗", read programmatically from the file — NOT the browser.

#### Pattern A: tmux Agent Delegation (simple single-file tasks)
1. Read messages from `messages.json`:
   ```bash
   python3 -c "import json; msgs=json.load(open('/var/www/privseai/puter-apps/teamchat/messages.json')); print(msgs[-1]['text'])"
   ```
2. Check which agent the task is for (Danang prefixes with "agent1 task", "agent2 task", etc.)
3. Extract code and delegate via `~/delegate.sh <N> "task"`
4. If code blobs are truncated (~6880 char limit), tell agent to reconstruct missing parts

#### Pattern B: Parallel delegate_task (multi-file code tasks) — PREFERRED
For complex multi-file tasks (e.g., "Coder 2: 4 services" + "Coder 3: 5 screens"):
1. Read messages.json for exact code specs — extract complete code blocks following each file header
2. Assess file dependencies — split into groups that don't share the same files
3. For specs > 10K chars, save to `/tmp/<name>_spec.txt` and have the subagent read it, rather than embedding in context
4. Launch `delegate_task` with `tasks=[...]` — one subagent per independent group
5. Include the EXACT code from Danang in each task's context — do NOT modify
6. For truncated messages (< 6880 chars), complete the missing part following the same style
7. For unspecified screens (e.g., "5 screens" but only 3 provided), create reasonable ones using existing service patterns
8. Wait for all subagents to complete
9. Run `flutter analyze` to verify (ignore pre-existing errors)
10. Report: files created, files modified, analyze result, build signal

**See `references/parallel-code-delegation.md` for full workflow, toolsets, and key rules.**
