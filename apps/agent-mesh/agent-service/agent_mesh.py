"""
DADA Agent Mesh v2 - ASI Alliance Integration
Combines:
- fetchai/uAgents: Agent orchestration
- SingularityNET: AI Marketplace + MeTTa knowledge graph
- Liberty Reach (dada-minima-node): P2P messaging
- OpenCode Gateway: AI inference
- MeTTa (hyperon): Symbolic knowledge graph reasoning
"""

import os
import json
import asyncio
import logging
from typing import Optional
from contextlib import asynccontextmanager

import httpx
from dotenv import load_dotenv
from pydantic import BaseModel
from fastapi import FastAPI, HTTPException
from uagents import Agent, Context, Model

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("dada-agent-mesh")

# ─── Configuration ───────────────────────────────────────────────────────────

GATEWAY_URL = os.getenv("GATEWAY_URL", "http://localhost:8643")
GATEWAY_MODEL = os.getenv("GATEWAY_MODEL", "deepseek-v4-flash")
P2P_API_URL = os.getenv("P2P_API_URL", "http://localhost:8081")
AGENT_SEED = os.getenv("AGENT_SEED", "dada-agent-mesh-seed")

# ─── ASI Alliance Integration ────────────────────────────────────────────────

try:
    from snet_client import get_client as get_snet_client, SingularityNETClient
    SNET_AVAILABLE = True
except ImportError:
    SNET_AVAILABLE = False
    SingularityNETClient = None
    get_snet_client = lambda: None

try:
    from metta_knowledge import get_knowledge as get_kg, MeTTaKnowledge
    METTA_AVAILABLE = True
except ImportError:
    METTA_AVAILABLE = False
    MeTTaKnowledge = None
    get_kg = lambda: None

# ─── Agent Models ────────────────────────────────────────────────────────────

class ChatRequest(Model):
    content: str
    sender: str = "user"

class ChatResponse(Model):
    content: str
    sender: str = "assistant"
    agent: str = "dada"

class P2PMessage(Model):
    type: str = "chat"
    sender: str
    content: str
    timestamp: str

# ─── Gateway Client ──────────────────────────────────────────────────────────

class GatewayClient:
    """Client for OpenCode Gateway AI inference."""

    def __init__(self, base_url: str = GATEWAY_URL, model: str = GATEWAY_MODEL):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.client = httpx.AsyncClient(timeout=120.0)

    async def generate(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        try:
            resp = await self.client.post(
                f"{self.base_url}/v1/chat/completions",
                json={
                    "model": self.model,
                    "messages": messages,
                    "max_tokens": 2048,
                    "temperature": 0.7,
                },
            )
            resp.raise_for_status()
            data = resp.json()
            msg = data["choices"][0]["message"]
            # Handle reasoning_content fallback (OpenCode Gateway behavior)
            content = msg.get("content") or ""
            reasoning = msg.get("reasoning_content") or ""
            return content or reasoning or "(no response)"
        except Exception as e:
            logger.error(f"Gateway error: {e}")
            return f"[Error contacting AI gateway: {e}]"

    async def health(self) -> bool:
        try:
            resp = await self.client.get(f"{self.base_url}/v1/models")
            return resp.status_code == 200
        except Exception:
            return False

    async def close(self):
        await self.client.aclose()

# ─── P2P Bridge Client ───────────────────────────────────────────────────────

class P2PBridgeClient:
    """Client for the Liberty Reach Rust P2P backend."""

    def __init__(self, base_url: str = P2P_API_URL):
        self.base_url = base_url.rstrip("/")
        self.client = httpx.AsyncClient(timeout=30.0)

    async def send_message(self, content: str, peer_id: Optional[str] = None) -> bool:
        try:
            payload = {"content": content}
            if peer_id:
                payload["peer_id"] = peer_id
            resp = await self.client.post(
                f"{self.base_url}/api/send",
                json=payload,
            )
            return resp.status_code == 200
        except Exception as e:
            logger.error(f"P2P bridge error: {e}")
            return False

    async def get_peers(self) -> list:
        try:
            resp = await self.client.get(f"{self.base_url}/api/peers")
            if resp.status_code == 200:
                return resp.json().get("peers", [])
            return []
        except Exception:
            return []

    async def close(self):
        await self.client.aclose()

# ─── uAgents Setup ──────────────────────────────────────────────────────────

# Create the main orchestrator agent
orchestrator = Agent(name="dada-orchestrator", seed=AGENT_SEED)

# Global state
gateway = GatewayClient()
p2p_bridge = P2PBridgeClient()
snet = get_snet_client()
knowledge = get_kg()

# ─── Agent Behaviors ─────────────────────────────────────────────────────────

@orchestrator.on_interval(period=30.0)
async def health_check(ctx: Context):
    """Periodic health check of connected services."""
    gw_ok = await gateway.health()
    ctx.logger.info(f"Gateway health: {'✓' if gw_ok else '✗'}")
    try:
        peers = await p2p_bridge.get_peers()
        ctx.logger.info(f"P2P peers: {len(peers)} connected")
    except Exception:
        ctx.logger.warning("P2P bridge not reachable")

    if SNET_AVAILABLE and snet:
        snet_health = await snet.health()
        ctx.logger.info(
            f"SingularityNET: {'configured' if snet_health.get('configured') else 'not configured'}"
        )

@orchestrator.on_message(model=ChatRequest)
async def handle_chat(ctx: Context, sender: str, msg: ChatRequest):
    """Handle incoming chat messages via uAgents protocol."""
    ctx.logger.info(f"Chat from {sender}: {msg.content[:50]}...")

    system_prompt = (
        "You are DADA Agent Mesh, a decentralized AI agent running on "
        "a libp2p mesh network. Respond concisely and helpfully."
    )
    response = await gateway.generate(msg.content, system_prompt)

    await ctx.send(sender, ChatResponse(content=response))
    ctx.logger.info(f"Response sent to {sender}")

# ─── FastAPI Application ────────────────────────────────────────────────────

app = FastAPI(
    title="DADA Agent Mesh",
    description="Merged service: fetchai uAgents + Liberty Reach P2P",
    version="0.1.0",
)

agent_task: Optional[asyncio.Task] = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Start/stop uAgents alongside FastAPI."""
    global agent_task
    agent_task = asyncio.create_task(orchestrator.run_async())
    logger.info("DADA Agent Mesh started")
    yield
    if agent_task:
        agent_task.cancel()
    await gateway.close()
    await p2p_bridge.close()
    logger.info("DADA Agent Mesh stopped")

app.router.lifespan_context = lifespan

# ─── Knowledge Graph RAG ───────────────────────────────────────────────────

# Terms to detect in user messages mapped to MeTTa query functions
_KNOWN_AGENTS = {
    "uagent": "uagents",
    "fetch": "fetchai",
    "singularitynet": "singularitynet",
    "snet": "singularitynet",
    "akash": "akash",
    "lilypad": "lilypad",
    "cudos": "cudos",
    "minima": "minima",
    "asi": "asi-alliance",
    "liberty reach": "minima",
}

_KNOWN_WORKFLOWS = {
    "pipeline": "dai-pipeline",
    "workflow": "dai-pipeline",
    "dai": "dai-pipeline",
}


def _detect_known_terms(message: str) -> dict:
    """Scan a message for known agent/workflow names. Returns {type: [names]}."""
    msg_lower = message.lower()
    found = {"agents": set(), "workflows": set()}

    for keyword, agent in _KNOWN_AGENTS.items():
        if keyword in msg_lower:
            found["agents"].add(agent)

    for keyword, wf in _KNOWN_WORKFLOWS.items():
        if keyword in msg_lower:
            found["workflows"].add(wf)

    return {k: list(v) for k, v in found.items() if v}


def _build_rag_context(terms: dict) -> str:
    """Query the knowledge graph and format results as text context."""
    lines = []

    for agent in terms.get("agents", []):
        caps = knowledge.get_capabilities(agent)
        if caps:
            lines.append(f"- {agent} capabilities: {', '.join(caps)}")

        # Check integrations too
        integ_result = knowledge.query(f'(get-integrations {agent})')
        if integ_result and len(integ_result) > 0:
            targets = []
            for item in integ_result[0]:
                # (Cons target via) format
                parts = item.strip("()").split(None, 2)
                if len(parts) == 3 and parts[0] == "Cons":
                    targets.append(f"{parts[1]} (via {parts[2].strip('\"')})")
            if targets:
                lines.append(f"- {agent} integrations: {', '.join(targets)}")

    for wf in terms.get("workflows", []):
        steps = knowledge.get_workflow(wf)
        if steps:
            lines.append(f"- {wf} workflow:")
            for s in steps:
                lines.append(f"    {s['step']}. {s['description']}")

    return "\n".join(lines)


async def enrich_with_knowledge(message: str) -> str:
    """Run MeTTa knowledge graph enrichment in a thread (subprocess is blocking)."""
    if not METTA_AVAILABLE or not knowledge:
        return ""
    terms = _detect_known_terms(message)
    if not terms:
        return ""
    return await asyncio.to_thread(_build_rag_context, terms)


# ─── REST Endpoints ──────────────────────────────────────────────────────────

class ChatRequestBody(BaseModel):
    message: str
    agent: str = "dada"

@app.get("/health")
async def health():
    gw = await gateway.health()
    return {
        "status": "ok",
        "gateway": gw,
        "model": GATEWAY_MODEL,
    }

@app.post("/chat")
async def chat(body: ChatRequestBody):
    """Chat with the DADA agent mesh - enriched with knowledge graph context."""
    kg_context = await enrich_with_knowledge(body.message)
    system_prompt = (
        "You are DADA Agent Mesh, a decentralized AI agent. "
        "Respond helpfully and concisely."
    )
    if kg_context:
        system_prompt += (
            "\n\nYou have access to the following knowledge:\n"
            + kg_context
        )
    response = await gateway.generate(body.message, system_prompt)
    return {"response": response, "agent": body.agent, "kg_context": kg_context}

@app.get("/peers")
async def peers():
    """Get connected P2P peers from the Liberty Reach backend."""
    p2p_peers = await p2p_bridge.get_peers()
    return {"peers": p2p_peers}

@app.post("/broadcast")
async def broadcast(body: ChatRequestBody):
    """Broadcast a message to the P2P network."""
    ok = await p2p_bridge.send_message(body.message)
    return {"sent": ok, "message": body.message}

# ─── SingularityNET Endpoints ──────────────────────────────────────────────

@app.get("/snet/health")
async def snet_health():
    """SingularityNET SDK connection status."""
    if not SNET_AVAILABLE or not snet:
        return {"available": False, "message": "snet-sdk not installed"}
    return await snet.health()

@app.get("/snet/services")
async def snet_services():
    """Discover available SingularityNET marketplace services."""
    if not SNET_AVAILABLE or not snet:
        raise HTTPException(503, "SingularityNET SDK not available")
    services = await snet.discover_services()
    return {"services": services, "count": len(services)}

@app.post("/snet/call")
async def snet_call(body: dict):
    """Call a SingularityNET marketplace service.

    Body: {"org_id": "samples", "service_id": "calculator",
           "method": "mul", "args": {"a": 20, "b": 3}}
    """
    if not SNET_AVAILABLE or not snet:
        raise HTTPException(503, "SingularityNET SDK not available")
    org_id = body.get("org_id")
    service_id = body.get("service_id")
    method = body.get("method")
    args = body.get("args", {})
    if not all([org_id, service_id, method]):
        raise HTTPException(400, "org_id, service_id, method required")
    result = await snet.call_service(org_id, service_id, method, **args)
    return result

# ─── MeTTa Knowledge Graph Endpoints ───────────────────────────────────────

@app.get("/metta/health")
async def metta_health():
    """MeTTa knowledge graph engine status."""
    if not METTA_AVAILABLE or not knowledge:
        return {"available": False, "message": "hyperon not installed"}
    return {"available": True}

@app.post("/metta/query")
async def metta_query(body: dict):
    """Query the MeTTa knowledge graph.

    Body: {"query": "(capability uagents $cap)"}
    Returns: List of matched results.
    """
    if not METTA_AVAILABLE or not knowledge:
        raise HTTPException(503, "MeTTa knowledge graph not available")
    query = body.get("query", "")
    if not query:
        raise HTTPException(400, "query required")
    results = knowledge.query(query)
    return {"query": query, "results": results}

@app.get("/metta/capabilities/{agent}")
async def metta_capabilities(agent: str):
    """Get capabilities for a specific agent/system."""
    if not METTA_AVAILABLE or not knowledge:
        raise HTTPException(503, "MeTTa knowledge graph not available")
    caps = knowledge.get_capabilities(agent)
    return {"agent": agent, "capabilities": caps}

@app.get("/metta/workflow/{name}")
async def metta_workflow(name: str):
    """Get workflow steps by name."""
    if not METTA_AVAILABLE or not knowledge:
        raise HTTPException(503, "MeTTa knowledge graph not available")
    steps = knowledge.get_workflow(name)
    return {"workflow": name, "steps": steps}

# ─── Entrypoint ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run("agent_mesh:app", host="0.0.0.0", port=port, reload=False)
