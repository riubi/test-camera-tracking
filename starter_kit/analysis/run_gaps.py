from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

GAPS = (0, 5, 10, 15, 20, 25, 30)


def run(cmd: list[str]) -> None:
    print(" ".join(cmd))
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)


def confirmed_ids(tracks_csv: Path) -> list[int]:
    ids = set()
    with tracks_csv.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["confirmed"] == "1":
                ids.add(int(row["track_id"]))
    return sorted(ids)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--variants", type=Path, default=Path("../data/gap_experiment"))
    parser.add_argument("--results", type=Path, default=Path("results/gaps"))
    parser.add_argument("--config", type=Path, default=Path("configs/easy.yaml"))
    args = parser.parse_args()

    rows = []
    for gap in GAPS:
        name = f"gap_{gap:02d}"
        data, out = args.variants / name, args.results / name
        run([sys.executable, "-m", "src.main", "--data", str(data), "--output", str(out), "--config", str(args.config)])
        run([sys.executable, "-m", "src.evaluate", "--data", str(data), "--results", str(out)])
        m = json.loads((out / "metrics.json").read_text(encoding="utf-8"))
        with (out / "events.csv").open(newline="", encoding="utf-8") as f:
            events = [f"{r['frame']}:{r['track_id']}:{r['event'][:2]}" for r in csv.DictReader(f)]
        ids = confirmed_ids(out / "tracks.csv")
        rows.append({
            "gap": gap,
            "entered": m["reported_entered"],
            "exited": m["reported_exited"],
            "error": m["entry_count_error"] + m["exit_count_error"],
            "id_switches": m["id_switches"],
            "recovered": m["reported_recovered_tracks"],
            "confirmed_ids": " ".join(map(str, ids)),
            "events": " ".join(events),
        })

    table = args.results / "gap_table.csv"
    with table.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    for r in rows:
        print(r)

    fig, ax = plt.subplots(figsize=(6, 3.5))
    ax.plot([r["gap"] for r in rows], [r["error"] for r in rows], "o-")
    ax.axvline(9, color="gray", ls="--", lw=1)
    ax.text(9.3, 0.1, "max_missed + 1 = 9", color="gray", fontsize=8)
    ax.set_xlabel("длина пропуска, кадров (начиная с кадра 40)")
    ax.set_ylabel("ошибка IN + ошибка OUT")
    ax.set_title("debug, easy.yaml: ошибка подсчёта от длины пропуска")
    ax.set_xticks(GAPS)
    ax.set_yticks(range(0, max(r["error"] for r in rows) + 2))
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(args.results / "gap_error.png", dpi=120)
    print("saved", table, args.results / "gap_error.png")


if __name__ == "__main__":
    main()
