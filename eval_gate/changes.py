"""Count per-item changes after matching two evidence files by unique ID."""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def _read(path: Path) -> dict[str, bool]:
    items: dict[str, bool] = {}
    with path.open(encoding="utf-8") as source:
        for number, line in enumerate(source, 1):
            row = json.loads(line)
            if not isinstance(row, dict) or not isinstance(row.get("pass"), bool):
                raise ValueError(f"{path.name}:{number}: expected boolean pass")
            key = row.get("id")
            if not isinstance(key, str) or not key.strip() or key in items:
                raise ValueError(f"{path.name}:{number}: missing or duplicate id")
            items[key] = row["pass"]
    if not items:
        raise ValueError(f"{path.name}: no evidence")
    return items


def changes(run_dir: Path) -> dict[str, object]:
    evidence = run_dir / "evidence"
    before = _read(evidence / "baseline_per_item.jsonl")
    after = _read(evidence / "per_item.jsonl")
    if before.keys() != after.keys():
        raise ValueError("different item IDs: comparison requires identical cohorts")
    lost = sorted(k for k in before if before[k] and not after[k])
    gained = sorted(k for k in before if not before[k] and after[k])
    return {"paired": len(before), "baseline_passes": sum(before.values()),
            "candidate_passes": sum(after.values()), "regressions": len(lost),
            "recoveries": len(gained), "regressed_ids": lost, "recovered_ids": gained}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(changes(args.run_dir), indent=2))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
