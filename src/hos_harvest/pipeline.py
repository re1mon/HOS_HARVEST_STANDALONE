from __future__ import annotations

import json
from pathlib import Path
from threading import Event

from .detect import detect_scenes
from .imaging import make_contact_sheet, save_frame
from .models import HarvestConfig, HarvestItem, HarvestResult, ProgressCallback
from .pureref import export_scene
from .quality import score_frame


COMPLETION_FILE = ".hos_harvest_complete.json"


def _completion_data(video_path: Path, config: HarvestConfig) -> dict:
    stat = video_path.stat()
    return {
        "version": 1,
        "source": {
            "name": video_path.name,
            "size": stat.st_size,
            "modified_ns": stat.st_mtime_ns,
        },
        "settings": {
            "scene_threshold": config.scene_threshold,
            "scene_length_seconds": config.scene_length_seconds,
            "image_scale": config.image_scale,
            "png_compression": config.png_compression,
            "frames_per_scene": config.frames_per_scene,
            "min_sharpness": config.min_sharpness,
            "min_contrast": config.min_contrast,
            "increment": config.increment,
            "board_columns": config.board_columns,
            "max_image_width": config.max_image_width,
            "generate_board": config.generate_board,
            "export_pureref": config.export_pureref,
        },
    }


def _is_completed(video_path: Path, output_dir: Path, config: HarvestConfig) -> bool:
    marker = output_dir / COMPLETION_FILE
    if not marker.is_file():
        return False
    try:
        return json.loads(marker.read_text(encoding="utf-8")) == _completion_data(video_path, config)
    except (OSError, ValueError):
        return False


def _write_completion_marker(video_path: Path, output_dir: Path, config: HarvestConfig) -> None:
    marker = output_dir / COMPLETION_FILE
    marker.write_text(json.dumps(_completion_data(video_path, config), indent=2) + "\n", encoding="utf-8")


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
    if config.skip_completed and _is_completed(video_path, output_dir, config):
        result.skipped = True
        if progress:
            progress(f"{video_path.name} — skipped (already completed)", 1, 1)
        return result
    capture = cv2.VideoCapture(str(video_path))
    if not capture.isOpened():
        raise OSError(f"Could not open video: {video_path}")
    fps = capture.get(cv2.CAP_PROP_FPS) or 30.0
    min_scene_len_frames = max(1, int(round(config.scene_length_seconds * fps)))
    if progress:
        progress(f"{video_path.name} — detecting scenes", 0, 0)
    scenes = detect_scenes(video_path, config.scene_threshold, min_scene_len_frames)
    try:
        total = len(scenes)
        samples_total = max(1, total * max(1, config.frames_per_scene))
        samples_done = 0
        if progress:
            progress(f"{video_path.name} — extracting images", 0, samples_total)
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
                samples_done += 1
                if progress:
                    progress(f"{video_path.name} — extracting images", samples_done, samples_total)
                if not ok:
                    continue
                score = score_frame(frame)
                if score.sharpness < config.min_sharpness or score.contrast < config.min_contrast:
                    continue
                output_path = output_dir / f"frame_{len(result.items) + 1:05d}.png"
                if not config.dry_run:
                    save_frame(frame, output_path, config.png_compression, config.image_scale)
                result.items.append(HarvestItem(video_path, scene_index, frame_number, frame_number / fps, output_path, score))
        if not config.dry_run and config.increment > 1:
            if progress:
                progress(f"{video_path.name} — filtering images", 0, 0)
            kept = result.items[::config.increment]
            kept_ids = {id(item) for item in kept}
            for item in result.items:
                if id(item) not in kept_ids:
                    item.output_path.unlink(missing_ok=True)
            result.items = kept
        if config.generate_board and result.items and not cancel.is_set() and not config.dry_run:
            if progress:
                progress(f"{video_path.name} — generating contact sheet", 0, 0)
            result.board_path = output_dir / "contact_sheet.jpg"
            make_contact_sheet([item.output_path for item in result.items], result.board_path, config.board_columns, config.max_image_width)
        if config.export_pureref and result.items and not cancel.is_set() and not config.dry_run:
            if progress:
                progress(f"{video_path.name} — exporting PureRef scene", 0, 0)
            try:
                result.pureref_path = export_scene(
                    [item.output_path for item in result.items],
                    output_dir / f"{video_path.stem}_harvest.pur",
                    config.pureref_path,
                )
            except Exception as exc:  # noqa: BLE001 - optional integration must not lose harvested images
                result.errors.append(f"PureRef export failed: {exc}")
        if not config.dry_run and not cancel.is_set() and not result.errors:
            _write_completion_marker(video_path, output_dir, config)
    finally:
        capture.release()
    return result


def harvest_folder(config: HarvestConfig, cancel: Event | None = None, progress: ProgressCallback | None = None) -> list[HarvestResult]:
    extensions = {".mp4", ".mov", ".m4v", ".avi", ".mkv", ".webm"}
    videos = sorted(path for path in config.input_dir.iterdir() if path.suffix.lower() in extensions)
    return [harvest_video(path, config, cancel, progress) for path in videos]

