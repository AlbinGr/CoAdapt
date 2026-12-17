"""Validated per-model inference profiles."""

from collections.abc import Iterable
from pathlib import Path
from typing import Annotated, Literal

from pydantic import AnyHttpUrl, BaseModel, ConfigDict, Field, PositiveInt, StringConstraints, TypeAdapter

from data.config import read_yaml_settings

Identifier = Annotated[str, StringConstraints(pattern=r"^\S+$")]
DEFAULT_MLMP_KEY = "BFH_LLM_API_KEY"


class ModelSettings(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)

    model: Identifier
    base_url: AnyHttpUrl
    timeout_seconds: Annotated[float, Field(strict=True, allow_inf_nan=False, gt=0)] = 120.0
    temperature: Annotated[float, Field(strict=True, allow_inf_nan=False, ge=0, le=2)] = 0.0
    max_tokens: PositiveInt | None = None
    response_format: Literal["prompt", "json"] = "prompt"


class MlmpSettings(ModelSettings):
    backend: Literal["mlmp"]
    api_key_env: Annotated[str, StringConstraints(pattern=r"^[A-Za-z_][A-Za-z0-9_]*$")] = DEFAULT_MLMP_KEY
    env_file: Path | None = None


class OllamaSettings(ModelSettings):
    backend: Literal["ollama"]
    num_gpu: Annotated[int, Field(ge=0)] | None = None
    num_ctx: PositiveInt | None = None


InferenceConfig = Annotated[MlmpSettings | OllamaSettings, Field(discriminator="backend")]


def load_inference_config(path: Path, overrides: Iterable[str] = ()) -> InferenceConfig:
    """Load one provider profile and validate overrides before building its client."""
    settings = TypeAdapter(InferenceConfig).validate_python(read_yaml_settings(path, overrides))
    if isinstance(settings, MlmpSettings) and settings.env_file is not None:
        settings = settings.model_copy(update={"env_file": path.absolute().parent / settings.env_file})
    return settings
