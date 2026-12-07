# HOS HARVEST — Standalone Edition

Portable, Houdini-independent video frame harvesting for Windows.

This repository contains source code and build instructions. It does not contain
source footage, generated boards, Houdini scenes, certificates, or packaged
executables.

## Current status

Phase 1 establishes the Python engine and a first PySide6 interface. PureRef
integration, fixture-based Houdini parity tests, and installer/distribution polish
remain staged next.

## Layout

```text
src/hos_harvest/
  config.py       JSON settings and presets
  models.py       typed run configuration and result records
  detect.py       PySceneDetect integration
  quality.py      OpenCV sharpness/contrast scoring
  imaging.py      Pillow compression and contact sheets
  pipeline.py     cancellable orchestration with progress events
  cli.py          headless smoke/automation entry point
  app.py          PySide6 desktop interface
```

## Portable Windows build

Run `build.ps1` from PowerShell after installing Python 3.11+. It creates a
PyInstaller `onedir` build under `dist/HOS_HARVEST/` and writes a SHA-256 file.
The folder can be zipped directly; do not modify the generated executable after
signing. To sign the executable with a certificate installed in Windows:

```powershell
.\build.ps1 -Sign -CertificateThumbprint YOUR_CERTIFICATE_THUMBPRINT
```

The build intentionally uses `onedir` instead of `onefile` to reduce temporary
self-extraction behavior and make security review easier.

## Dependencies and CI

Dependencies are installed by the build and CI environments; they are not
committed into Git. The Windows workflow runs tests, creates a portable build,
copies third-party notices, creates a ZIP artifact, and publishes a SHA-256 file.
The project license is intentionally not selected yet; choose that before making
the repository public.

## Development setup

Use Python 3.11+ on Windows. The application is designed to run offline after
dependencies are installed or bundled:

```text
py -3.11 -m venv .venv
.venv\Scripts\activate
python -m pip install -e .
python -m hos_harvest --help
```

The engine keeps third-party imports inside the features that need them, so a
configuration or help command can still run when optional media packages are not
installed.

## Important parity note

The source Houdini TOP HARVEST artifact is now available at
`D:\_Houdini\SIDEFX\IntroToPdg\PySceneDetect_Run\`. The recovered contract is
documented in the engine fields: 4-second minimum scene length, UI threshold 3.5,
0.5 image scale, PNG compression 6, representative frames per scene, OpenCV
Laplacian/standard-deviation filtering, increment reduction, and contact sheets.
The threshold requires a parity test: PySceneDetect's Python API uses a detector
threshold whose units may differ from the original `scenedetect.exe` invocation.

