"""Load YAML settings with optional dotted-key overrides."""

from collections.abc import Iterable
from pathlib import Path

import yaml


def read_yaml_settings(path: Path, overrides: Iterable[str] = ()) -> dict:
    """Read a YAML mapping and apply dotted-key overrides in order."""
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("configuration must be a YAML mapping")
    for override in overrides:
        key, separator, value = override.partition("=")
        parts = key.split(".")
        if not separator or not all(parts):
            raise ValueError(f"expected KEY=VALUE override: {override!r}")
        section = data
        for part in parts[:-1]:
            section = section.setdefault(part, {})
            if not isinstance(section, dict):
                raise ValueError(f"override {key!r} crosses a non-mapping setting")
        section[parts[-1]] = yaml.safe_load(value)
    return data
