"""Build the same LangChain chat interface for MLMP and Ollama."""

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_ollama import ChatOllama
from langchain_openai import ChatOpenAI
from openai import DefaultAsyncHttpxClient, DefaultHttpxClient

from .config import InferenceConfig, MlmpSettings
from .credentials import mlmp_credential


def create_chat_model(config: InferenceConfig) -> BaseChatModel:
    """Expose native LangChain sync and async calls for the configured model."""
    base_url = str(config.base_url).rstrip("/")
    if isinstance(config, MlmpSettings):
        key = mlmp_credential(config)
        return ChatOpenAI(
            base_url=base_url,
            api_key=key,
            model=config.model,
            temperature=config.temperature,
            max_tokens=config.max_tokens,
            timeout=config.timeout_seconds,
            max_retries=0,
            http_client=DefaultHttpxClient(follow_redirects=False),
            http_async_client=DefaultAsyncHttpxClient(follow_redirects=False),
            use_responses_api=False,
            model_kwargs={"response_format": {"type": "json_object"}} if config.response_format == "json" else {},
        )
    return ChatOllama(
        base_url=base_url,
        model=config.model,
        temperature=config.temperature,
        num_predict=config.max_tokens,
        num_ctx=config.num_ctx,
        num_gpu=config.num_gpu,
        format="json" if config.response_format == "json" else None,
        client_kwargs={"timeout": config.timeout_seconds},
    )
