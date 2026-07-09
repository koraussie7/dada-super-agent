# Hermes Config — Local LLM Provider Example

Found on `privseai` server (Danang's DADA infra). Add to `~/.hermes/config.yaml`.

## Ollama Provider

```yaml
providers:
  ollama-launch:
    api: http://127.0.0.1:11434/v1
    default_model: qwen2.5:1.5b
    models:
      - gemma4
      - hermes3:8b
      - gemma4:latest
      - gemma2:2b
      - qwen2.5:1.5b
      - qwen2.5:3b
      - qwen2.5:7b
    name: Ollama
```

## LocalAI Provider

```yaml
providers:
  localai:
    api: http://127.0.0.1:8081/v1
    default_model: gemma-4-e4b-it
    models:
      - gemma-4-e4b-it
      - gpt-4
      - gpt-4o
      - minicpm-v-2.6
    name: LocalAI
```

## Notes

- Ollama binary location on this server: `/usr/local/bin/ollama`
- Ollama must be started manually: `ollama serve &`
- No models were pulled at time of discovery (December 2025)
- LocalAI port 8081 was not responding — may need restart
- Hermes config also has: OpenRouter (credential pool), Cerebras, OpenCode providers
