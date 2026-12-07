# Shared LLM inference provider

Revision: 1

This plan describes how to build `coadapt.inference`. Start with text generation, role-based chat, and structured outputs for grading and rule drafting. Use BFH MLMP for the first approved remote backend. Add Ollama for local inference and Hugging Face Transformers when a study needs direct control of weights, tokenization, or decoding. Use the [S06 implementation prompt](prompts/llm_inference/v1.md) and record progress in the [tracker](TODO.md).

## Ownership and request flow

1. The experiment runner opens a tracked run, resolves the selected YAML profile, and constructs a client bound to one role and visibility scope. It injects that client and the authorized inputs into grading, simulation, or authoring.
2. The task renders a versioned template from `instructions/prompts/runtime/` and supplies its output schema. The task owns domain checks such as grade bounds and permitted rule IDs. LangGraph owns workflow state, checkpoints, and teacher decisions.
3. The gateway validates the request, checks its context budget, records the attempt, and dispatches through the selected adapter. The adapter translates options and normalizes the response. The gateway validates structured output and records the outcome under the same request ID.

Keep provider SDKs and option translation inside `coadapt.inference`. Open and close network clients and local model workers with the application or run lifecycle. Reuse connections or loaded weights while keeping conversation state, caches, and traces scoped to the caller.

## Client interfaces

Use async `InferenceGateway.generate(GenerationRequest) -> GenerationResult` as the common execution path. The runner hands each consumer a `ScopedInference` client with its role, model profile, and visibility namespace already bound.

| Interface | Proposed client | Behavior |
| --- | --- | --- |
| Text generation | `await client.generate_text(prompt, context=..., mode="chat")` | The portable mode wraps text in one user message. An explicit `mode="completion"` requests native prompt continuation and fails preflight if the backend lacks it. Record the selected mode. |
| Chat messages | `await client.chat(messages, context=..., schema=...)` | Send an ordered sequence of typed messages. Start with system, user, and assistant roles and text content. Return a normalized assistant message and, when a schema is supplied, validated structured output. |
| LangChain | `client.as_langchain(context=...)` | Expose a gateway-backed `BaseChatModel` for `invoke`, `ainvoke`, prompt composition, and `with_structured_output` for Pydantic schemas. Convert messages and results at the boundary and use scoped local callbacks. |
| LangGraph | `Runtime[Context]` containing the scoped client | Async nodes call the chat client or LangChain adapter. Configure `StateGraph(..., context_schema=...)` and supply fresh runtime dependencies on invocation and resume. Checkpoint domain state and permitted request/result references. Keep live clients and secrets outside graph state and checkpoint configuration. |

The request context contains run, stream, step, span, and sample IDs, plus prompt and input version/hash references. Each request carries a prompt or messages and an optional schema/version. Each result carries text or an assistant message, parsed output for structured calls, finish status, model provenance, token usage and its source, timing, and a scoped raw-response reference when retention permits. The LangChain wrapper maps normalized failures to sanitized exceptions with the same request ID. [LangChain model interfaces](https://docs.langchain.com/oss/python/langchain/models) · [LangGraph runtime context](https://docs.langchain.com/oss/python/langgraph/graph-api#runtime-context)

The intended LangChain usage is `await (prompt_template | client.as_langchain(context=context).with_structured_output(GradeOutput)).ainvoke(values)`. The task checks grade bounds and cited rules after schema validation. Use one model response in the baseline. Select native schema constraints before dispatch when verified for the endpoint and model. Otherwise request JSON in the prompt and parse and validate it locally. A timeout, truncated response, or validation failure leaves the case pending review. Any later retry mechanism uses the gateway's attempt budget. [Grading workflow](docs/workflows.md#langchain-tasks-and-provider-integration)

## Backends

### BFH MLMP

- Use the BFH Machine Learning Management Platform's OpenAI-compatible chat-completions interface. Obtain a personal API key through the MLMP access portal and supply it to the adapter as a bearer credential. Configure the base URL with `BFH_LLM_BASE_URL`. BFH's worked SDK example uses `https://inference.mlmp.ti.bfh.ch/api/v1`. Confirm the API base for the deployment and network. Use the approved MLMP host or proxy with TLS verification enabled. [BFH MLMP access and models](https://mlmp.ti.bfh.ch/en/llm/) · [BFH API examples](https://mlmp.ti.bfh.ch/en/usage_examples/)
- Use `langchain-openai` `ChatOpenAI` inside the adapter with an explicit base URL, key, model ID, and timeout. Use Chat Completions and disable SDK retries for the baseline. Probe the chosen model with synthetic input for supported roles, output limits, usage fields, and native schema options. Record the served model alias and deployment revision. A confirmatory run requires verified model identity. Enforce the configured concurrency limit and handle rate limits separately from credential and connection failures. [LangChain ChatOpenAI integration](https://docs.langchain.com/oss/python/integrations/chat/openai) · [BFH MLMP rate limits](https://mlmp.ti.bfh.ch/en/llm/#rate-limits)
- Send synthetic or otherwise approved, non-sensitive inputs. Keep personal and sensitive data out of MLMP requests, including rendered prompts and attachments. Record a service failure against the configured run. Switching to a local backend requires an explicit profile selection and a new run. [BFH MLMP data guidance](https://mlmp.ti.bfh.ch/en/llm/)

### Local Ollama

- Run Ollama on loopback with cloud features disabled and use an installed model. Configure the native adapter with `http://127.0.0.1:11434`. Use `/api/chat` for chat and portable text generation and `/api/generate` for explicit completion mode. Start with non-streaming responses. Record the Ollama version, model tag and resolved digest, effective context window, and generation settings. The loopback API needs no token. [Ollama API overview](https://docs.ollama.com/api/introduction) · [Ollama local-only settings](https://docs.ollama.com/faq#how-do-i-disable-ollamas-cloud-features)
- Verify role support and JSON schema behavior for the selected model. Map `prompt_eval_count` and `eval_count` to input and output token counts. Keep server timing separate from end-to-end client latency. [Ollama chat API](https://docs.ollama.com/api/chat) · [Ollama generation API](https://docs.ollama.com/api/generate) · [Ollama structured outputs](https://docs.ollama.com/capabilities/structured-outputs)

### Local Hugging Face Transformers

- Add a `transformers_local` backend as an optional uv extra. Stage an approved model and tokenizer snapshot at a pinned Hub commit or from a checked local artifact. Keep weights and caches outside the repository. A separate download step may use a read-only `HF_TOKEN` for gated models. Load staged files with `local_files_only=True` and set `HF_HUB_OFFLINE=1` for offline runs. Use `trust_remote_code=False` for the first supported models. [Transformers offline mode](https://huggingface.co/docs/transformers/installation#offline-mode)
- For chat, apply the pinned tokenizer's chat template with an assistant generation prompt where the template requires it. For completion mode, tokenize the plain prompt. Decode only newly generated tokens and count usage from the input and output token IDs. Record revisions, template, device, dtype, quantization, and generation settings. Use prompt-based JSON validation until native constrained decoding is implemented and tested. Bound concurrent jobs and enforce generation deadlines in the local worker. [Hugging Face chat templates](https://huggingface.co/docs/transformers/chat_templating)

## YAML configuration and secrets

Use the four sections in the [repository configuration design](PLAN.md#41-one-inference-configuration-four-named-sections). `backends` holds endpoints, authentication references, timeouts, and capabilities. `models` holds model identity, revisions, tokenizer, and context limit. `generation` holds decoding settings. `roles` binds those IDs to an authorized scope. Experiment YAML selects role bindings and pins them in the run manifest. Validate all references and resolve credentials only for the selected backends.

This proposed `configs/inference.yaml` fragment shows the backend entries. Model IDs and role bindings belong in the sibling sections.

```yaml
backends:
  bfh:
    protocol: openai_compatible
    base_url: "${BFH_LLM_BASE_URL}"
    api_key_env: BFH_LLM_API_KEY
    timeout_seconds: 120
    structured_output: false
  ollama:
    protocol: ollama
    base_url: "http://127.0.0.1:11434"
    timeout_seconds: 120
    structured_output: false
  hf_local:
    protocol: transformers_local
    timeout_seconds: 120
    structured_output: false
```

- Put only credential variable names in committed YAML. Inject secret values into the process environment from an approved local secret store or the CI secret store. If using a local env file, keep it outside shared or synchronized folders and exclude it from version control. Replace expired or revoked credentials in the store and rebuild the affected clients.
- Read the credential at client construction. Fail startup for a missing selected credential and report only the variable name. Keep secrets out of command arguments, prompts, exception payloads, checkpoints, HTTP debug output, callback metadata, caches, and manifests. Serialize run settings from an explicit allowlist and redact authorization headers before diagnostic export.
- Validate endpoints alongside model and role references. Bind MLMP credentials to the approved endpoint and reject cross-origin redirects. Keep local backends credential-free at runtime. Apply the assistant, simulator, and evaluation visibility scopes to stored messages, caches, and framework traces.

## Run records and failure handling

Record each request and physical attempt with backend and model identity, tokenizer revision, prompt and schema hashes, generation mode and settings, run/span IDs, timing, and sanitized outcome. Prefer provider-reported usage and label local counts or estimates with their source. Keep unknown usage visible, including after a timeout. Use the [existing exact-request cache and replay rules](PLAN.md#43-shared-execution-behavior) so a resumed case can reuse a recorded result and independent samples stay distinct.

Normalize authentication, connectivity, timeout, rate limit, context overflow, unsupported capability, and invalid output. Keep authorization of grades and inferred rules in the workflow. [Repository telemetry requirements](PLAN.md#8-mandatory-telemetry-tokens-time-resources-and-energy)

## Implementation and acceptance

1. **S06 offline checks.** Implement validated settings, scoped clients, schema validation, and attempt recording. Use a fake backend to test text, chat, and typed LangChain responses on the same path. Cover missing credentials, unauthorized roles, invalid output, timeouts, and redaction. Connect to the existing tracked run path.
2. **S06 approved endpoint check.** Use an opt-in synthetic MLMP request to verify model identity, structured response behavior, timeout, and usage mapping. Check that the run manifest identifies the effective model and backend.
3. **S11 graph integration.** Verify interrupt and resume with a scoped client. Check that graph and chain events link to the same gateway attempts and that shared traces and checkpoints exclude secrets and private inputs.
4. **F01 and F02 local adapters.** Run the shared fixture against an explicit Ollama profile and verify native completion. For optional Transformers, test text and chat on a staged checkpoint with network disabled. Check that missing files fail before dispatch, usage derives from the pinned tokenizer, and the manifest identifies the loaded snapshot.

Manage dependencies and the virtual environment with uv. Once the project and lockfile exist, use `uv sync --locked` for setup and `uv run --locked` for checks. Run fake-backend tests in routine CI and make live MLMP and local-model smoke tests opt-in.
