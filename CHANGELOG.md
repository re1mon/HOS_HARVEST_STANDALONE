# Changelog

## [1.0.4] — Output reuse and cancellation
### Changed
- Board and PureRef output changes now reuse existing harvested frames when the
  source and video-processing settings are unchanged.
- Completion manifests separate video-processing settings from output settings.
- Cancellation now stops batch traversal and reports an interrupted run instead
  of marking it as complete.
- Retained PNG frames are renumbered sequentially after collection filtering.

## [1.0.3] — Interface label update
### Changed
- Corrected the visible tool title to `HOS HARVEST STANDALONE`.
- Added a small version label in the lower-right corner of the interface.

## [1.0.2] — Improved batch processing

### Added

- Explicit input browsing choices for a single video file or a video folder.
- Batch processing documentation for folders containing multiple videos.
- **Skip completed videos** option with source and settings validation.
- Completion manifests stored inside each finished video output folder.

## [1.0.1] — Initial public release

### Added

- Portable Windows application.
- Single and multiple video processing.
- Scene detection with PySceneDetect.
- Sharpness and contrast filtering with OpenCV.
- Sequential image export and PNG compression.
- Contact-sheet generation with board-column and thumbnail-size controls.
- Optional PureRef `.pur` export.
- Progress reporting and cancellation.
- Saved application settings.
- MIT license and third-party dependency notices.
