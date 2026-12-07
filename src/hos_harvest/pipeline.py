from __future__ import annotations

from pathlib import Path
from threading import Event

from .detect import detect_scenes
from .imaging import make_contact_sheet, save_frame
from .models import HarvestConfig, HarvestItem, HarvestResult, ProgressCallback
from .quality import score_frame


def harvest_video(
    video_path: Path,
    config: HarvestConfig,
    cancel: Event | None = None,
    progress: ProgressCallback | None = None,
) -> HarvestResult:
    import cv2

    cancel = cancel or Event()
    output_dir = config.output_dir / video_path.stem
    result = HarvestResult(video_path, output_dir)
    capture = cv2.VideoCapture(str(video_path))
    if not capture.isOpened():
        raise OSError(f"Could not open video: {video_path}")
    fps = capture.get(cv2.CAP_PROP_FPS) or 30.0
    min_scene_len_frames = max(1, int(round(config.scene_length_seconds * fps)))
    scenes = detect_scenes(video_path, config.scene_threshold, min_scene_len_frames)
    try:
        total = len(scenes)
        for scene_index, (start, end) in enumerate(scenes):
            if cancel.is_set():
                break
            start_frame = start.get_frames()
            end_frame = max(start_frame, end.get_frames() - 1)
            count = max(1, config.frames_per_scene)
            if count == 1:
                frame_numbers = [start_frame + max(0, (end_frame - start_frame) // 2)]
            else:
                span = max(1, end_frame - start_frame)
                frame_numbers = [start_frame + round(span * i / (count - 1)) for i in range(count)]
            for frame_number in frame_numbers:
                if cancel.is_set():
                    break
                capture.set(cv2.CAP_PROP_POS_FRAMES, frame_number)
                ok, frame = capture.read()
                if not ok:
                    continue
                score = score_frame(frame)
                if score.sharpness < config.min_sharpness or score.contrast < config.min_contrast:
                    continue
                output_path = output_dir / f"frame_{len(result.items) + 1:05d}.png"
                if not config.dry_run:
                    save_frame(frame, output_path, config.png_compression, config.image_scale)
                result.items.append(HarvestItem(video_path, scene_index, frame_number, frame_number / fps, output_path, score))
            if progress:
                progress(video_path.name, scene_index + 1, total)
        if not config.dry_run and config.increment > 1:
            kept = result.items[::config.increment]
            kept_ids = {id(item) for item in kept}
            for item in result.items:
                if id(item) not in kept_ids:
                    item.output_path.unlink(missing_ok=True)
            result.items = kept
        if config.generate_board and result.items and not cancel.is_set() and not config.dry_run:
            result.board_path = output_dir / "contact_sheet.jpg"
            make_contact_sheet([item.output_path for item in result.items], result.board_path, config.board_columns, config.max_image_width)
    finally:
        capture.release()
    return result


def harvest_folder(config: HarvestConfig, cancel: Event | None = None, progress: ProgressCallback | None = None) -> list[HarvestResult]:
    extensions = {".mp4", ".mov", ".m4v", ".avi", ".mkv", ".webm"}
    videos = sorted(path for path in config.input_dir.iterdir() if path.suffix.lower() in extensions)
    return [harvest_video(path, config, cancel, progress) for path in videos]

