#!/usr/bin/env python3
"""Export public prompt templates to the prompts directory."""

from __future__ import annotations

from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pace.prompt_inventory import PROMPTS


def main() -> None:
    target = ROOT / "prompts"
    target.mkdir(exist_ok=True)
    for name, content in PROMPTS.items():
        (target / name).write_text(content.strip() + "\n", encoding="utf-8")
    print(f"Exported {len(PROMPTS)} public prompt templates.")


if __name__ == "__main__":
    main()
