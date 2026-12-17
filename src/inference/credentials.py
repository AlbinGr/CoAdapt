"""Load the selected MLMP credential without changing process settings."""

import os
from pathlib import Path
from stat import S_IMODE, S_ISREG

from dotenv import dotenv_values
from pydantic import SecretStr

from .config import DEFAULT_MLMP_KEY, MlmpSettings

BFH_MLMP_HOST = "inference.mlmp.ti.bfh.ch"


def _read_key(env_file: Path, name: str) -> str | None:
    try:
        if not S_ISREG(env_file.stat().st_mode):
            raise ValueError("The MLMP dotenv path must point to a regular file")
        with env_file.open(encoding="utf-8") as stream:
            mode = os.fstat(stream.fileno()).st_mode
            if not S_ISREG(mode):
                raise ValueError("The MLMP dotenv path must point to a regular file")
            if os.name == "posix" and S_IMODE(mode) & 0o077:
                raise ValueError("Restrict the MLMP dotenv file to owner-only permissions (chmod 600)")
            return dotenv_values(stream=stream, interpolate=False).get(name)
    except FileNotFoundError:
        return None
    except (OSError, UnicodeError):
        raise ValueError("Unable to read the configured MLMP dotenv file") from None


def mlmp_credential(settings: MlmpSettings) -> SecretStr:
    """Resolve a credential only after validating its destination."""
    endpoint = settings.base_url
    if endpoint.username or endpoint.password or endpoint.query or endpoint.fragment:
        raise ValueError("The MLMP endpoint must omit URL credentials, queries, and fragments")
    if settings.api_key_env.upper() == DEFAULT_MLMP_KEY and (
        endpoint.scheme != "https" or endpoint.host != BFH_MLMP_HOST or endpoint.port != 443
    ):
        raise ValueError(f"{DEFAULT_MLMP_KEY} can only be sent to https://{BFH_MLMP_HOST} on port 443")
    if endpoint.scheme != "https" and endpoint.host not in {"localhost", "127.0.0.1", "[::1]"}:
        raise ValueError("MLMP credentials require HTTPS except for local loopback testing")

    key = os.environ.get(settings.api_key_env)
    if key is None and settings.env_file is not None:
        key = _read_key(settings.env_file, settings.api_key_env)
    token = key.strip() if key is not None else ""
    if not token:
        raise ValueError(f"Missing MLMP credential in {settings.api_key_env}")
    if any(not 33 <= ord(character) <= 126 for character in token):
        raise ValueError("The MLMP credential must be a single printable ASCII token")
    return SecretStr(token)
