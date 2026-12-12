"""예제 2: JSON·CSV·TOML 읽고 쓰기"""

import csv
import json
import tomllib
from pathlib import Path
from tempfile import TemporaryDirectory

with TemporaryDirectory() as tmp:
    base = Path(tmp)

    data = {"id": "HB-1", "amount": 1000, "tags": ["급행"]}
    (base / "order.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print((base / "order.json").read_text(encoding="utf-8"))

    rows = [{"id": "HB-1", "amount": 1000}, {"id": "HB-2", "amount": 2500}]
    with (base / "orders.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["id", "amount"])
        writer.writeheader()
        writer.writerows(rows)

    with (base / "orders.csv").open(encoding="utf-8", newline="") as f:
        parsed = [{"id": r["id"], "amount": int(r["amount"])} for r in csv.DictReader(f)]
    print(parsed, sum(r["amount"] for r in parsed))

    (base / "config.toml").write_text(
        '[project]\nname = "programming-hub"\nversion = "0.1"\n',
        encoding="utf-8",
    )
    with (base / "config.toml").open("rb") as f:
        config = tomllib.load(f)
    print(config["project"]["name"], config["project"]["version"])

    print("json default:", json.dumps({"when": "2026-12-13"}, ensure_ascii=False))
