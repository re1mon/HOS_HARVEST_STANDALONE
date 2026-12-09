from __future__ import annotations

from pathlib import Path
from threading import Event


class SceneDetectionCancelled(Exception):
    """Raised when the user cancels during frame-by-frame scene detection."""


def detect_scenes(
    video_path: Path,
    threshold: float,
    min_scene_len_frames: int,
    cancel: Event | None = None,
):
    """Detect scenes with a cancellation check for every decoded frame."""
    from scenedetect import AdaptiveDetector, SceneManager, open_video

    video = open_video(str(video_path))
    manager = SceneManager()
    manager.add_detector(AdaptiveDetector(adaptive_threshold=threshold, min_scene_len=min_scene_len_frames))

    def check_cancel(_frame_image, _timecode):
        if cancel is not None and cancel.is_set():
            raise SceneDetectionCancelled

    try:
        manager.detect_scenes(video=video, callback=check_cancel)
        return manager.get_scene_list()
    finally:
        video.close()

