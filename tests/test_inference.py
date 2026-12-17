import asyncio
import json
import os
import subprocess
import sys
import unittest
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from typing import TypedDict
from unittest.mock import patch

from langchain_core.load import dumpd
from langgraph.graph import END, START, StateGraph
from openai import APIStatusError

from assistant.grading import GradingRequest, create_grader
from data.prompt_config import load_grading_request
from data.prompts import GradeProposal
from inference.config import load_inference_config
from inference.models import create_chat_model

ROOT = Path(__file__).resolve().parents[1]
PROFILES = ROOT / "src/inference/configs"
PROPOSAL = {
    "total": 4,
    "rationale": "The expansion proves the required parity property.",
    "rule_ids": ["q2.proof_points"],
    "example_ids": [],
}


@contextmanager
def model_server(content: str, stop_reason: str = "stop", redirect_to: str | None = None):
    """Record real provider-client requests and answer in either protocol."""
    requests = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            requests.append((self.path, self.headers.get("Authorization"), body))
            if redirect_to is not None:
                self.send_response(307)
                self.send_header("Location", redirect_to)
                self.end_headers()
                return
            message = {"role": "assistant", "content": content}
            if self.path == "/api/chat":
                response = {
                    "model": body["model"], "message": message, "done": True, "done_reason": stop_reason,
                    "prompt_eval_count": 5, "eval_count": 10,
                }
                content_type = "application/x-ndjson"
            else:
                response = {
                    "id": "test-completion", "object": "chat.completion", "created": 0, "model": body["model"],
                    "choices": [{"index": 0, "message": message, "finish_reason": stop_reason}],
                    "usage": {"prompt_tokens": 5, "completion_tokens": 10, "total_tokens": 15},
                }
                content_type = "application/json"
            encoded = (json.dumps(response) + "\n").encode()
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)

        def log_message(self, format, *args) -> None:
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}", requests
        finally:
            server.shutdown()
            thread.join()


class GradingState(TypedDict):
    request: GradingRequest
    proposal: GradeProposal


class InferenceTests(unittest.TestCase):
    def setUp(self) -> None:
        _, context, messages = load_grading_request(ROOT / "src/data/configs/official_only.yaml")
        self.request = {"context": context, "messages": messages}

    def test_mlmp_grades_inside_a_langgraph_node(self) -> None:
        with model_server(json.dumps(PROPOSAL)) as (url, requests):
            settings = load_inference_config(
                PROFILES / "mlmp-gpt-oss-120b.yaml", (f"base_url={url}/v1", "api_key_env=TEST_MLMP_KEY"),
            )
            with patch.dict(os.environ, {"TEST_MLMP_KEY": "test-key"}):
                grader = create_grader(create_chat_model(settings))

            def grade(state: GradingState) -> dict[str, GradeProposal]:
                return {"proposal": grader.invoke(state["request"])}

            graph = StateGraph(GradingState)
            graph.add_node("grade", grade)
            graph.add_edge(START, "grade")
            graph.add_edge("grade", END)
            result = graph.compile().invoke({"request": self.request})
        self.assertEqual(result["proposal"].model_dump(mode="json"), PROPOSAL)
        [(path, auth, body)] = requests
        self.assertEqual(path, "/v1/chat/completions")
        self.assertEqual(auth, "Bearer test-key")
        self.assertEqual(body["model"], settings.model)
        self.assertEqual([item["role"] for item in body["messages"]], ["system", "user"])

    def test_ollama_uses_async_interface_and_sends_cpu_override(self) -> None:
        with model_server('{"status": "ready"}') as (url, requests):
            settings = load_inference_config(
                PROFILES / "ollama-qwen2.5-1.5b.yaml",
                (f"base_url={url}", "num_gpu=0", "num_ctx=4096", "max_tokens=256"),
            )
            client = create_chat_model(settings)
            result = asyncio.run(client.ainvoke("Reply with a status object."))
        self.assertEqual(json.loads(result.text), {"status": "ready"})
        [(path, _, body)] = requests
        self.assertEqual(path, "/api/chat")
        self.assertEqual(body["format"], "json")
        self.assertEqual(body["options"]["num_gpu"], 0)
        self.assertEqual(body["options"]["num_ctx"], 4096)
        self.assertEqual(body["options"]["num_predict"], 256)

    def test_grader_supports_async_invocation(self) -> None:
        with model_server(json.dumps(PROPOSAL)) as (url, requests):
            settings = load_inference_config(PROFILES / "ollama-qwen2.5-1.5b.yaml", (f"base_url={url}",))
            grader = create_grader(create_chat_model(settings))
            result = asyncio.run(grader.ainvoke(self.request))
        self.assertEqual(result.model_dump(mode="json"), PROPOSAL)
        self.assertEqual(len(requests), 1)

    def test_invalid_grades_fail_after_one_request(self) -> None:
        for content, reason, error in (
            ("not JSON", "stop", "grade proposal schema"),
            (json.dumps({**PROPOSAL, "total": 5}), "stop", "exceeds max_score"),
            (json.dumps({**PROPOSAL, "rule_ids": ["missing"]}), "stop", "unknown rule_ids"),
            (json.dumps(PROPOSAL), "length", "output limit"),
        ):
            with self.subTest(error=error), model_server(content, reason) as (url, requests):
                settings = load_inference_config(PROFILES / "ollama-qwen2.5-1.5b.yaml", (f"base_url={url}",))
                with self.assertRaisesRegex(ValueError, error):
                    create_grader(create_chat_model(settings)).invoke(self.request)
                self.assertEqual(len(requests), 1)

    def test_mlmp_requires_the_configured_credential(self) -> None:
        settings = load_inference_config(
            PROFILES / "mlmp-gpt-oss-120b.yaml", ("api_key_env=TEST_MLMP_CREDENTIAL",),
        )
        with patch.dict(os.environ, {"TEST_MLMP_CREDENTIAL": ""}), self.assertRaisesRegex(
            ValueError, "TEST_MLMP_CREDENTIAL",
        ):
            create_chat_model(settings)

    def test_mlmp_reads_private_dotenv_without_sending_the_key_in_messages(self) -> None:
        with TemporaryDirectory() as directory, model_server("ready") as (url, requests):
            profile = Path(directory) / "profile.yaml"
            profile.write_text(
                f"backend: mlmp\nmodel: test\nbase_url: {url}/v1\n"
                "api_key_env: TEST_DOTENV_KEY\nenv_file: .env\n"
            )
            env_file = profile.with_name(".env")
            env_file.write_text("TEST_DOTENV_KEY='fixture-key-${KEEP_LITERAL}'\n")
            env_file.chmod(0o600)
            settings = load_inference_config(profile)
            with patch.dict(os.environ, {"KEEP_LITERAL": "private-value"}, clear=True):
                client = create_chat_model(settings)
                self.assertNotIn("TEST_DOTENV_KEY", os.environ)
                self.assertNotIn("fixture-key", json.dumps(dumpd(client)))
                self.assertEqual(client.invoke("Ready?").text, "ready")
                os.environ["TEST_DOTENV_KEY"] = "process-key"
                self.assertEqual(create_chat_model(settings).invoke("Ready?").text, "ready")
                if os.name == "posix":
                    del os.environ["TEST_DOTENV_KEY"]
                    env_file.chmod(0o644)
                    with self.assertRaisesRegex(ValueError, "owner-only permissions"):
                        create_chat_model(settings)

        self.assertEqual([auth for _, auth, _ in requests], ["Bearer fixture-key-${KEEP_LITERAL}", "Bearer process-key"])
        for _, _, body in requests:
            self.assertNotIn("fixture-key", json.dumps(body))
            self.assertNotIn("process-key", json.dumps(body))

    def test_default_mlmp_credential_is_bound_to_the_bfh_endpoint(self) -> None:
        settings = load_inference_config(
            PROFILES / "mlmp-gpt-oss-120b.yaml", ("base_url=https://other.example/v1",),
        )
        with self.assertRaisesRegex(ValueError, "can only be sent"):
            create_chat_model(settings)

    def test_default_mlmp_profile_rejects_a_malformed_key_without_echoing_it(self) -> None:
        settings = load_inference_config(PROFILES / "mlmp-gpt-oss-120b.yaml")
        self.assertEqual(settings.env_file.resolve(), PROFILES.parent / ".env")
        with patch.dict(os.environ, {"BFH_LLM_API_KEY": "fixture\ninvalid"}):
            with self.assertRaisesRegex(ValueError, "single printable ASCII token") as error:
                create_chat_model(settings)
        self.assertNotIn("fixture", str(error.exception))

    def test_mlmp_does_not_follow_redirects(self) -> None:
        with model_server("redirect destination") as (destination, redirected):
            with model_server("", redirect_to=f"{destination}/v1/chat/completions") as (origin, requests):
                settings = load_inference_config(
                    PROFILES / "mlmp-gpt-oss-120b.yaml", (f"base_url={origin}/v1", "api_key_env=TEST_REDIRECT_KEY"),
                )
                with patch.dict(os.environ, {"TEST_REDIRECT_KEY": "fixture-key"}):
                    client = create_chat_model(settings)
                for invoke in (lambda: client.invoke("Ready?"), lambda: asyncio.run(client.ainvoke("Ready?"))):
                    with self.assertRaises(APIStatusError) as error:
                        invoke()
                    self.assertEqual(error.exception.status_code, 307)
        self.assertEqual(len(requests), 2)
        self.assertEqual(redirected, [])

    def test_grade_command_uses_the_selected_profile(self) -> None:
        with model_server(json.dumps(PROPOSAL)) as (url, requests):
            result = subprocess.run(
                [
                    sys.executable, "-m", "data", "grade",
                    "--config", str(ROOT / "src/data/configs/official_only.yaml"),
                    "--inference-config", str(PROFILES / "ollama-qwen2.5-1.5b.yaml"),
                    "--inference-set", f"base_url={url}",
                ],
                capture_output=True, text=True, check=True, timeout=30,
            )
        self.assertEqual(json.loads(result.stdout), PROPOSAL)
        self.assertEqual(len(requests), 1)
