from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment

from src.evaluate import read_boxes


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--results", type=Path, required=True)
    parser.add_argument("--threshold", type=float, default=60.0)
    args = parser.parse_args()

    gt = read_boxes(args.data / "ground_truth.csv", "track_id")
    pred = read_boxes(args.results / "tracks.csv", "track_id")
    last: dict[int, int] = {}
    for frame in sorted(gt):
        truth, est = gt[frame], pred.get(frame, [])
        if not truth or not est:
            continue
        cost = np.linalg.norm(np.stack([t[1] for t in truth])[:, None] - np.stack([e[1] for e in est])[None], axis=2)
        rows, cols = linear_sum_assignment(cost)
        for r, c in zip(rows.tolist(), cols.tolist()):
            if cost[r, c] > args.threshold:
                continue
            g, p = truth[r][0], est[c][0]
            if g in last and last[g] != p:
                cx, cy = truth[r][1]
                print(f"frame {frame:4d}  GT {g}: track {last[g]} -> {p}   gt center ({cx:.0f}, {cy:.0f})  dist {cost[r, c]:.1f}")
            last[g] = p


if __name__ == "__main__":
    main()
