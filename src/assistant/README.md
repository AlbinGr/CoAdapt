# Grading assistant

The grading assistant uses a supplied [chat client](../inference/README.md)
to propose a grade for a prepared request. It parses the response with
Pydantic and checks the score and citations against the grading context.

## Grade one answer

Run from the repository root. This example grades a bundled synthetic proof.

```sh
uv run --locked coadapt-data grade \
  --config src/data/configs/official_only.yaml \
  --inference-config src/inference/configs/ollama-qwen3-30b-a3b.yaml \
  --set answer_id=proofs-q1-complete
```

Use `--set` to override grading data and `--inference-set` to override the
model profile. Both accept repeated `KEY=VALUE` options with YAML values.
The grading config defaults to JorGPT English when `--config` is omitted.

In Python, pass a chat model to `assistant.grading.create_grader(client)`.
The returned Runnable takes the grading context and messages. It supports
`invoke()` and `ainvoke()` for direct use or inside a LangGraph node.
