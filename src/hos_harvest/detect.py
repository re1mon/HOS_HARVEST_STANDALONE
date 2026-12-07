from __future__ import annotations

from pathlib import Path


def detect_scenes(video_path: Path, threshold: float, min_scene_len_frames: int):
    """Detect scenes using the adaptive detector used by TOP HARVEST."""
    from scenedetect import AdaptiveDetector, detect

    return detect(
        str(video_path),
        AdaptiveDetector(adaptive_threshold=threshold, min_scene_len=min_scene_len_frames),
    )

