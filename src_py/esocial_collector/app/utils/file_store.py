import json
from pathlib import Path


BASE_RAW = Path(__file__).resolve().parents[4] / "storage" / "raw"


def ensure_domain_folder(domain: str) -> Path:
    folder = BASE_RAW / domain
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def write_json(target: Path, payload: list[dict]) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
