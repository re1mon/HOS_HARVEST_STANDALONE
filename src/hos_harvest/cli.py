from __future__ import annotations

import argparse
from pathlib import Path

from .models import HarvestConfig
from .pipeline import harvest_folder, harvest_video


def main() -> int:
    parser = argparse.ArgumentParser(description="HOS HARVEST standalone video frame harvesting")
    parser.add_argument("input", type=Path, help="input video or folder")
    parser.add_argument("output", type=Path, help="output folder")
    parser.add_argument("--threshold", type=float, default=3.5)
    parser.add_argument("--scene-length", type=float, default=4.0)
    parser.add_argument("--increment", type=int, default=4)
    parser.add_argument("--frames-per-scene", type=int, default=1)
    args = parser.parse_args()
    input_dir = args.input if args.input.is_dir() else args.input.parent
    config = HarvestConfig(input_dir=input_dir, output_dir=args.output, scene_threshold=args.threshold, scene_length_seconds=args.scene_length, increment=args.increment, frames_per_scene=args.frames_per_scene)
    callback = lambda name, done, total: print(f"[{done}/{total}] {name}")
    if args.input.is_file():
        results = [harvest_video(args.input, config, progress=callback)]
    else:
        results = harvest_folder(config, progress=callback)
    print(f"Completed {len(results)} video(s); {sum(len(item.items) for item in results)} frame(s) saved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

