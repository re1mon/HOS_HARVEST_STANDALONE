from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable


@dataclass(slots=True)
class HarvestConfig:
    input_dir: Path
    output_dir: Path
    output_name: str = "harvest"
    scene_threshold: float = 3.5
    scene_length_seconds: float = 4.0
    image_scale: float = 0.5
    png_compression: int = 6
    frames_per_scene: int = 1
    min_sharpness: float = 0.0
    min_contrast: float = 0.0
    increment: int = 4
    dry_run: bool = False
    board_columns: int = 10
    max_image_width: int = 256
    generate_board: bool = True
    export_pureref: bool = False
    pureref_path: Path | None = None
    skip_completed: bool = True


@dataclass(slots=True)
class FrameScore:
    sharpness: float
    contrast: float


@dataclass(slots=True)
class HarvestItem:
    source: Path
    scene_index: int
    frame_number: int
    timestamp_seconds: float
    output_path: Path
    score: FrameScore


@dataclass(slots=True)
class HarvestResult:
    source: Path
    output_dir: Path
    items: list[HarvestItem] = field(default_factory=list)
    board_path: Path | None = None
    pureref_path: Path | None = None
    errors: list[str] = field(default_factory=list)
    skipped: bool = False
    reused: bool = False
    cancelled: bool = False


ProgressCallback = Callable[[str, int, int], None]

