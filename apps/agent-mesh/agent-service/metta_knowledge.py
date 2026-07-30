"""
MeTTa Knowledge Graph Integration
SingularityNET's MeTTa (Meta Type Talk) knowledge graph engine
for structured symbolic reasoning.

Architecture:
- MeTTa runs in a Python 3.12 subprocess (hyperon package)
- Knowledge bases are defined as MeTTa files (.metta)
- Queries use pattern matching via MeTTa's built-in inference
- Results can be combined with LLM RAG for hybrid reasoning

Usage:
    kg = MeTTaKnowledge()
    result = kg.query("(fact about something)")
"""

import os
import re
import json
import logging
import subprocess
from pathlib import Path
from typing import Optional

logger = logging.getLogger("dada-metta")

# Path to the Python 3.12 venv with hyperon installed
METTA_VENV_PYTHON = os.getenv(
    "METTA_VENV_PYTHON",
    str(Path(__file__).parent.parent / "metta-env" / "bin" / "python3"),
)
# Default knowledge base directory
KNOWLEDGE_DIR = os.getenv(
    "KNOWLEDGE_DIR",
    str(Path(__file__).parent / "knowledge"),
)

# ─── Default Knowledge Base (MeTTa) ─────────────────────────────────────

DEFAULT_KNOWLEDGE = """
;; DADA Agent Mesh Knowledge Base
;; Facts use direct atom assertions, not (= equality).
;; Query functions use (match &self ...) for pattern-based retrieval.

;; ===== Agent Capabilities =====
(capability uagents "agent-orchestration")
(capability uagents "multi-agent-communication")
(capability uagents "tool-use")
(capability uagents "chat-protocol")

;; ===== Service Capabilities =====
(capability singularitynet "ai-marketplace")
(capability singularitynet "decentralized-inference")
(capability singularitynet "knowledge-graph")
(capability singularitynet "publisher-portal")

;; ===== Compute Capabilities =====
(capability akash "gpu-compute")
(capability lilypad "gpu-compute")
(capability cudos "compute")

;; ===== Infrastructure =====
(infra macbook ollama "local-llm-inference")
(infra macbook opencode-gateway "ai-gateway")
(infra server-225 litellm "model-router")
(infra server-225 openclaw "agent-host")

;; ===== Integrations =====
(integration fetchai singularitynet asi-alliance)
(integration fetchai singularitynet market)
(integration minima fetchai edge-trust)
(integration singularitynet akash compute-layer)

;; ===== Workflows =====
(workflow-step "dai-pipeline" 1 "Minima edge node collects verifiable data")
(workflow-step "dai-pipeline" 2 "Fetch.ai uAgent orchestrates multi-agent plan")
(workflow-step "dai-pipeline" 3 "SingularityNET provides AI inference service")
(workflow-step "dai-pipeline" 4 "Akash/Lilypad executes heavy GPU compute")
(workflow-step "dai-pipeline" 5 "Results attested back to Minima blockchain")

;; ===== Query Functions =====
(= (get-capabilities $agent)
   (match &self (capability $agent $cap) $cap))

(= (get-integrations $from)
   (match &self (integration $from $target $via)
     (Cons $target $via)))

(= (get-workflow $name)
   (match &self (workflow-step $name $step $desc)
     (Cons $step $desc)))

(= (get-infra $location)
   (match &self (infra $location $service $purpose)
     (Cons $service $purpose)))

(= (can-do $agent $task)
   (match &self (capability $agent $task) (True)))
"""


class MeTTaKnowledge:
    """Knowledge graph engine using SingularityNET's MeTTa language.

    Uses a Python 3.12 subprocess to run hyperon (MeTTa interpreter)
    since hyperon requires Python <= 3.12.
    """

    def __init__(self, knowledge_base: Optional[str] = None):
        self._knowledge = knowledge_base or DEFAULT_KNOWLEDGE
        self._initialized = False
        self._check_python()

    def _check_python(self):
        """Verify the MeTTa venv Python exists."""
        py = Path(METTA_VENV_PYTHON)
        if not py.exists():
            logger.warning(
                f"MeTTa venv Python not found at {METTA_VENV_PYTHON}. "
                "Run: /usr/local/bin/python3.12 -m venv metta-env && "
                "metta-env/bin/pip install hyperon"
            )
            return
        self._initialized = True

    def run(self, code: str) -> list:
        """Execute MeTTa code and return results.

        Runs the hyperon interpreter in a Python 3.12 subprocess.
        Returns a list of result bindings.
        """
        if not self._initialized:
            return [{"error": "MeTTa venv not available"}]

        script = f"""
import json, sys
from hyperon import *

metta = MeTTa()
# Load knowledge base
try:
    metta.run({self._to_python_code(self._knowledge)})
except Exception as e:
    print(json.dumps({{"error": str(e)}}))
    sys.exit(1)

# Run query
try:
    results = metta.run({self._to_python_code(code)})
    output = []
    for r in results:
        items = []
        for item in r:
            items.append(str(item))
        output.append(items)
    print(json.dumps(output))
except Exception as e:
    print(json.dumps({{"error": str(e)}}))
"""

        try:
            proc = subprocess.run(
                [str(METTA_VENV_PYTHON), "-c", script],
                capture_output=True,
                text=True,
                timeout=30,
            )
            if proc.returncode != 0:
                logger.error(f"MeTTa error: {proc.stderr}")
                return [{"error": proc.stderr}]

            result = json.loads(proc.stdout.strip())
            if isinstance(result, dict) and "error" in result:
                logger.error(f"MeTTa query error: {result['error']}")
                return [result]
            return result if isinstance(result, list) else [result]

        except subprocess.TimeoutExpired:
            logger.error("MeTTa query timed out")
            return [{"error": "timeout"}]
        except json.JSONDecodeError as e:
            logger.error(f"MeTTa output parse error: {e}")
            return [{"error": f"parse error: {e}"}]
        except Exception as e:
            logger.error(f"MeTTa execution error: {e}")
            return [{"error": str(e)}]

    def query(self, query_code: str) -> list:
        """Shorthand: format and run a MeTTa query.

        Prepends '!' to S-expressions if not already wrapped.
        """
        q = query_code.strip()
        if q.startswith("!("):
            return self.run(q)
        if q.startswith("("):
            q = f"!{q}"
        else:
            q = f"!({q})"
        return self.run(q)

    def get_capabilities(self, agent_name: str) -> list:
        """Get all capabilities for a given agent."""
        result = self.query(f'(get-capabilities {agent_name})')
        if isinstance(result, list) and len(result) > 0:
            return [s.strip('"') for s in result[0] if isinstance(s, str)]
        return []

    def get_workflow(self, workflow_name: str) -> list:
        """Get all steps for a workflow."""
        result = self.query(f'(get-workflow "{workflow_name}")')
        if isinstance(result, list) and len(result) > 0:
            steps = []
            for item in result[0]:
                # Items are stringified Cons cells: (Cons step "description")
                parts = item.strip("()").split(None, 2)
                if len(parts) == 3 and parts[0] == "Cons":
                    steps.append({
                        "step": int(parts[1]),
                        "description": parts[2].strip('"'),
                    })
            return sorted(steps, key=lambda x: x["step"])
        return []

    def get_integration_path(
        self, from_name: str, to_name: str
    ) -> list:
        """Find integration path between two systems."""
        result = self.query(f'(get-integrations {from_name})')
        return result

    @staticmethod
    def _to_python_code(code: str) -> str:
        """Convert a string to a Python-safe repr for embedding."""
        return repr(code)


# Singleton
_knowledge: Optional[MeTTaKnowledge] = None


def get_knowledge() -> MeTTaKnowledge:
    """Get or create the global MeTTa knowledge singleton."""
    global _knowledge
    if _knowledge is None:
        _knowledge = MeTTaKnowledge()
    return _knowledge
