# HOS HARVEST — Standalone

A portable Windows tool for turning movie footage into organized visual reference.

HOS HARVEST processes one or more videos, detects scenes, extracts representative frames, filters images by sharpness and contrast, compresses and renames the results, and generates a contact sheet for quick browsing.

It can also export the selected images as a PureRef scene.

The application is completely independent of Houdini and requires no Python installation, administrator privileges, or internet connection.

## Use

1. Download `HOS_HARVEST_windows_x64.zip` from Releases.
2. Extract the ZIP to any folder.
3. Double-click `HOS_HARVEST.exe`.

Keep `HOS_HARVEST.exe` beside the `_internal` folder after extracting the ZIP.

## Interface

![HOS HARVEST interface](assets/screenshots/interface.png)

## Main options

- **Scene detection** — finds cuts and divides the video into scenes.
- **Images per scene** — extracts one or more representative frames.
- **Sharpness and contrast** — filters out weak or unusable frames.
- **Collection increment** — keeps every Nth accepted image.
- **Board columns** — controls the contact-sheet layout.
- **Thumbnail width** — controls the image size on the contact sheet.
- **PNG compression** — controls the generated file size.
- **PureRef export** — optionally creates a `.pur` scene from the final images.

## Features

- Video scene detection and frame extraction.
- Sharpness and contrast filtering.
- Image compression and sequential naming.
- Contact-sheet generation.
- Optional PureRef `.pur` export.
- Progress reporting, cancellation, and saved settings.

Third-party notices are included with the application distribution.
