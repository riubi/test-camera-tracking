from __future__ import annotations

import argparse
from pathlib import Path

import cv2
import numpy as np

from src.video_reader import read_video


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--video", type=Path, required=True)
    parser.add_argument("--frames", type=int, nargs="+", required=True)
    parser.add_argument("--crop", type=int, nargs=4, metavar=("X0", "Y0", "X1", "Y1"))
    parser.add_argument("--scale", type=float, default=2.0)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    wanted = set(args.frames)
    tiles = {}
    for frame, image in read_video(args.video):
        if frame not in wanted:
            continue
        if args.crop:
            x0, y0, x1, y1 = args.crop
            image = image[y0:y1, x0:x1]
        image = cv2.resize(image, None, fx=args.scale, fy=args.scale, interpolation=cv2.INTER_NEAREST)
        cv2.putText(image, f"frame {frame}", (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2, cv2.LINE_AA)
        tiles[frame] = image
    row = [tiles[f] for f in args.frames]
    sep = np.full((row[0].shape[0], 4, 3), 255, dtype=np.uint8)
    strip = row[0]
    for tile in row[1:]:
        strip = np.hstack([strip, sep, tile])
    args.out.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(args.out), strip)
    print("saved", args.out)


if __name__ == "__main__":
    main()
