# HOS HARVEST configuration

This document describes the current desktop controls and the Python
`HarvestConfig` fields used by the engine.

## Desktop controls

| Control | Default | Range / values | Meaning |
| --- | ---: | --- | --- |
| Input video or folder | — | Existing file or folder | Choose a single supported video or choose a folder containing videos. |
| Output folder | — | Existing folder | Root folder for generated images and boards. |
| Adaptive threshold | `3.50` | `0.00–4.00` | PySceneDetect adaptive scene threshold. Lower values generally detect more changes. |
| Minimum scene length (s) | `4.00` | `0–60` | Minimum duration of a detected scene. |
| Image scale | `0.50` | `0.05–1.00` | Scale applied when saving extracted PNG frames. |
| PNG compression | `6` | `0–9` | PNG compression level. Higher values reduce file size but may take longer. |
| Images per scene | `1` | `1–10` | Number of representative frames sampled from each scene. |
| Sharpness threshold | `3.00` | `0–100000` | Minimum OpenCV Laplacian-variance score. |
| Contrast threshold | `2.00` | `0–255` | Minimum grayscale standard-deviation score. |
| Collection increment | `4` | `1–100` | Keeps every Nth accepted image after extraction. `1` keeps all accepted images. |
| Board columns | `10` | `1–20` | Number of columns in the contact sheet. |
| Thumbnail width | `256` | `16–1024 px` | Maximum dimension used for contact-sheet thumbnails. |
| Export PureRef scene | Off | Checkbox | Creates a `.pur` scene from the final kept images. |
| Skip completed videos | On | Checkbox | Skips video processing when its source and processing settings match the completion manifest. Board and PureRef changes reuse the existing exported frames. |

The contact sheet preserves image aspect ratios. Rows are packed using the
actual thumbnail heights, so normal video frames do not create artificial gaps
between rows.

## Output structure

For an input video named `example.mp4` and output folder `output`:

```text
output/
└── example/
    ├── frame_00001.png
    ├── frame_00002.png
    ├── contact_sheet.jpg
    ├── example_harvest.pur       # only when PureRef export is enabled
    └── .hos_harvest_complete.json
```

When a folder is selected, the same structure is created once for each video,
using the video filename as the output subfolder name.

The completion manifest is created only after a video finishes without
cancellation or reported errors. It is an internal file used by the
**Skip completed videos** option. Delete it, delete the output subfolder, or
disable the option to force a reprocess.

When only **Board columns**, **Thumbnail width**, contact-sheet generation, or
PureRef export changes, HOS HARVEST reuses the existing `frame_*.png` files and
regenerates the requested outputs without reopening the video. Changes to the
source, scene detection, extraction, filtering, or collection settings still
run the full harvest.

The `.pur` file contains the images that remain after quality filtering and
collection increment reduction. PureRef is checked before processing begins;
if it is not detected, the user can locate `PureRef.exe`, continue without
PureRef export, or cancel the run.

Retained frame files are renumbered after collection filtering, so the final
output sequence remains gap-free even when an increment greater than one is
used.

Cancellation stops after the current detector or frame operation returns. An
interrupted video does not receive a completion marker, so it can be resumed
normally on the next run.

## Engine configuration fields

`HarvestConfig` in `src/hos_harvest/models.py` also contains:

- `output_name`: legacy/default output label (`harvest`).
- `dry_run`: process without writing generated image files.
- `generate_board`: enable or disable contact-sheet generation.
- `pureref_path`: optional path selected for `PureRef.exe`.
- `skip_completed`: skip unchanged videos with a matching completion manifest
  (default `True`).

`src/hos_harvest/config.py` can serialize a `HarvestConfig` to JSON and load it
again. The current desktop interface uses Windows application settings to
remember the selected PureRef executable path. Numeric GUI values are currently
run-specific and are not automatically persisted between launches.
