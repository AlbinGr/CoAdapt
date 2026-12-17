# Inference

Use a per-model YAML profile to select the backend, endpoint, model, timeout, temperature, output budget, and response format. The bundled profiles cover [BFH MLMP](configs/mlmp-gpt-oss-120b.yaml) and local Ollama with [Qwen3 30B-A3B](configs/ollama-qwen3-30b-a3b.yaml) or [Qwen2.5 1.5B](configs/ollama-qwen2.5-1.5b.yaml).

## MLMP credential

Set `BFH_LLM_API_KEY` in the process environment or enter it directly in the private `src/inference/.env` file. The bundled profile reads that file when the process variable is absent. On Linux and macOS, set its permissions with `chmod 600 src/inference/.env`.

```dotenv
BFH_LLM_API_KEY=your_key_here
```

The loader reads the selected variable without expanding references or adding it to the process environment. The client uses the key for HTTPS authentication. The default variable is bound to the BFH MLMP host, and the client rejects redirects. For a different endpoint, configure a separate `api_key_env` name. [BFH MLMP API example](https://infra.pages.ti.bfh.ch/mlmp/src/en/usage_examples/) · [python-dotenv](https://bbc2.github.io/python-dotenv/)

Git and distribution builds exclude dotenv files. Tools running under your account can still read files you own. For separation from the workspace, set `env_file` to a private absolute path outside the repository. Set `env_file: null` to use process credentials only. Relative paths resolve from the model profile. [uv build exclusions](https://docs.astral.sh/uv/reference/settings/#source-exclude)

## Create a chat client

```python
from pathlib import Path

from inference.config import load_inference_config
from inference.models import create_chat_model

settings = load_inference_config(Path("src/inference/configs/ollama-qwen3-30b-a3b.yaml"))
client = create_chat_model(settings)
reply = client.invoke('Return a JSON object with a "status" field.')
```

The factory returns a LangChain chat model with `invoke()`, `ainvoke()`, and native response metadata. The same client can be used in a LangGraph node. The `prompt` response format leaves formatting to the prompt. The `json` format requests provider JSON mode. Applications own their response schemas and validation. [LangChain OpenAI integration](https://docs.langchain.com/oss/python/integrations/chat/openai) · [Ollama structured outputs](https://docs.ollama.com/capabilities/structured-outputs) · [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/graph-api)

## Ollama GPU settings

Ollama's per-request `num_gpu` setting defaults to `null`, which leaves placement to the server. Use `--inference-set num_gpu=0` to request CPU-only operation. Set `num_ctx` when the model needs a specific context window. To restrict the physical devices visible to Ollama, configure the server process, for example with `CUDA_VISIBLE_DEVICES` on NVIDIA hosts. MLMP manages its own accelerator placement. [LangChain Ollama options](https://reference.langchain.com/python/langchain-ollama/chat_models/ChatOllama) · [Ollama GPU selection](https://docs.ollama.com/gpu)
