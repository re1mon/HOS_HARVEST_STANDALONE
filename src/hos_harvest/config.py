from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from .models import HarvestConfig


def config_to_json(config: HarvestConfig) -> dict:
    data = asdict(config)
    data["input_dir"] = str(config.input_dir)
    data["output_dir"] = str(config.output_dir)
    return data


def save_config(config: HarvestConfig, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(config_to_json(config), indent=2), encoding="utf-8")


def load_config(path: Path) -> HarvestConfig:
    data = json.loads(path.read_text(encoding="utf-8"))
    data["input_dir"] = Path(data["input_dir"])
    data["output_dir"] = Path(data["output_dir"])
    return HarvestConfig(**data)

