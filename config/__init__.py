import yaml
import os
from pathlib import Path

_CONFIG_PATH = Path(__file__).parent / "config.yaml"


def load_config(path: str = None) -> dict:
    p = Path(path) if path else _CONFIG_PATH
    with open(p, "r") as f:
        return yaml.safe_load(f)


CONFIG = load_config()
