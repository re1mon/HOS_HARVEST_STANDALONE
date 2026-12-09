from __future__ import annotations

import sys
from pathlib import Path
from threading import Event

from . import __version__
from .models import HarvestConfig
from .pipeline import harvest_folder, harvest_video



def run() -> int:
    from PySide6.QtCore import QObject, QSettings, QThread, QTimer, Qt, Signal, Slot, QPoint
    from PySide6.QtGui import QFont, QIcon, QPixmap
    from PySide6.QtWidgets import (
        QApplication, QFileDialog, QFormLayout, QHBoxLayout, QLabel,
        QLineEdit, QMainWindow, QMessageBox, QPushButton, QProgressBar,
        QSpinBox, QDoubleSpinBox, QTextEdit, QPlainTextEdit, QCheckBox, QVBoxLayout, QWidget,
    )

    class Worker(QObject):
        progress = Signal(str, int, int)
        completed = Signal(object)
        failed = Signal(str)

        def __init__(self, source: Path, output: Path, config: HarvestConfig):
            super().__init__()
            self.source = source
            self.output = output
            self.config = config
            self.cancel_event = Event()

        @Slot()
        def process(self):
            try:
                callback = lambda name, done, total: self.progress.emit(name, done, total)
                if self.source.is_file():
                    results = [harvest_video(self.source, self.config, self.cancel_event, callback)]
                else:
                    results = harvest_folder(self.config, self.cancel_event, callback)
                self.completed.emit(results)
            except Exception as exc:  # noqa: BLE001 - surfaced in the UI
                self.failed.emit(f"{type(exc).__name__}: {exc}")

    class Window(QMainWindow):
        def __init__(self):
            super().__init__()
            self.setWindowTitle("HOS HARVEST — Standalone")
            self.resize(640, 950)
            self.setFixedWidth(640)
            self.thread = None
            self.worker = None
            self.settings = QSettings("Houdini Oversimplified", "HOS HARVEST")
            self.progress_seconds = 0
            self.progress_phase = "Preparing"
            self.progress_timer = QTimer(self)
            self.progress_timer.setInterval(1000)
            self.progress_timer.timeout.connect(self._update_progress_timer)

            self.source = QLineEdit()
            self.output = QLineEdit()
            self.threshold = QDoubleSpinBox(); self.threshold.setRange(0.0, 4.0); self.threshold.setValue(3.5)
            self.scene_length = QDoubleSpinBox(); self.scene_length.setRange(0.0, 60.0); self.scene_length.setValue(4.0)
            self.image_scale = QDoubleSpinBox(); self.image_scale.setRange(0.05, 1.0); self.image_scale.setSingleStep(0.05); self.image_scale.setValue(0.5)
            self.png_compression = QSpinBox(); self.png_compression.setRange(0, 9); self.png_compression.setValue(6)
            self.frames = QSpinBox(); self.frames.setRange(1, 10); self.frames.setValue(1)
            self.sharpness = QDoubleSpinBox(); self.sharpness.setRange(0.0, 100000.0); self.sharpness.setValue(3.0)
            self.contrast = QDoubleSpinBox(); self.contrast.setRange(0.0, 255.0); self.contrast.setValue(2.0)
            self.increment = QSpinBox(); self.increment.setRange(1, 100); self.increment.setValue(4)
            self.board_columns = QSpinBox(); self.board_columns.setRange(1, 20); self.board_columns.setValue(10)
            self.thumbnail_width = QSpinBox(); self.thumbnail_width.setRange(16, 1024); self.thumbnail_width.setValue(256)
            self.export_pureref = QCheckBox("Export PureRef scene (.pur)")
            self.skip_completed = QCheckBox("Skip completed videos")
            self.skip_completed.setChecked(True)
            self.status = QLabel("Ready")
            self.progress_bar = QProgressBar(); self.progress_bar.setRange(0, 1); self.progress_bar.setValue(0); self.progress_bar.setFormat("Ready"); self.progress_bar.setMinimumHeight(24)
            self.log = QTextEdit(); self.log.setReadOnly(True)
            self.footer = QLabel(
                'Gerardo Justel  ·  '
                '<a href="https://www.instagram.com/re1mon/">@re1mon</a>  ·  '
                '<a href="https://x.com/GerardoJustel">X / GerardoJustel</a>'
            )
            self.footer.setOpenExternalLinks(True)
            self.footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.footer.setStyleSheet("QLabel{color:#8f8f8f;padding:4px 0;} QLabel a{color:#ffffff;text-decoration:none;} QLabel a:hover{text-decoration:underline;}")
            self.version_label = QLabel(f"v{__version__}")
            self.version_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.version_label.setStyleSheet("QLabel{color:#6f6f6f;font-size:8px;padding:0 2px 2px 0;}")
            self.start_button = QPushButton("START HARVEST")
            self.cancel_button = QPushButton("CANCEL")
            self.cancel_button.setEnabled(False)
            self.header = QWidget()
            header_layout = QVBoxLayout(self.header)
            header_layout.setContentsMargins(8, 8, 8, 8)
            header_layout.setSpacing(6)
            self.logo = QLabel()
            self.logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
            logo_root = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[2]))
            logo_path = logo_root / "assets" / "logo_linkedin.png"
            logo = QPixmap(str(logo_path))
            self.logo.setPixmap(logo.scaled(560, 250, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
            self.title_label = QLabel("HOS HARVEST STANDALONE — MOVIE REFERENCE TOOL")
            self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.title_label.setStyleSheet("QLabel{color:#ffffff;font-weight:600;letter-spacing:1px;}")
            header_layout.addWidget(self.logo, 1)
            header_layout.addWidget(self.title_label)
            self.header.setFixedHeight(330)
            self.header.setStyleSheet("QWidget{background:#000000;border:none;}")

            form = QFormLayout()
            form.setContentsMargins(0, 0, 0, 0)
            form.setHorizontalSpacing(12)
            form.setVerticalSpacing(5)
            form.addRow("Input video or folder", self._path_row(self.source, False))
            form.addRow("Output folder", self._path_row(self.output, True))
            form.addRow("Adaptive threshold", self.threshold)
            form.addRow("Minimum scene length (s)", self.scene_length)
            form.addRow("Image scale", self.image_scale)
            form.addRow("PNG compression (0–9)", self.png_compression)
            form.addRow("Images per scene", self.frames)
            form.addRow("Sharpness threshold", self.sharpness)
            form.addRow("Contrast threshold", self.contrast)
            form.addRow("Collection increment", self.increment)
            form.addRow("Board columns", self.board_columns)
            form.addRow("Thumbnail width (px)", self.thumbnail_width)
            form.addRow("PureRef", self.export_pureref)
            form.addRow("Batch processing", self.skip_completed)

            buttons = QHBoxLayout(); buttons.setContentsMargins(0, 0, 0, 0); buttons.setSpacing(6); buttons.addWidget(self.start_button); buttons.addWidget(self.cancel_button)
            footer_layout = QHBoxLayout(); footer_layout.setContentsMargins(0, 0, 0, 0); footer_layout.addWidget(self.footer, 1); footer_layout.addWidget(self.version_label)
            layout = QVBoxLayout(); layout.setContentsMargins(10, 10, 10, 10); layout.setSpacing(8); layout.addWidget(self.header); layout.addLayout(form); layout.addLayout(buttons); layout.addWidget(self.status); layout.addWidget(self.progress_bar); layout.addWidget(self.log); layout.addLayout(footer_layout)
            root = QWidget(); root.setLayout(layout); self.setCentralWidget(root)
            self.setStyleSheet("QMainWindow,QWidget{background:#000000;color:#f2f2f2} QLabel{color:#e6e6e6} QLineEdit,QTextEdit,QPlainTextEdit,QDoubleSpinBox,QSpinBox{background:#0b0b0b;border:1px solid #3a3a3a;padding:4px;color:#ffffff;min-height:24px} QLineEdit:focus,QTextEdit:focus,QDoubleSpinBox:focus,QSpinBox:focus{border:1px solid #ffffff} QPushButton{background:#f0f0f0;border:1px solid #ffffff;color:#000000;padding:6px 10px;min-height:28px} QPushButton:hover{background:#ffffff} QPushButton:pressed{background:#bdbdbd} QPushButton:disabled{background:#242424;color:#888888;border:1px solid #444444} QProgressBar{background:#0b0b0b;border:1px solid #3a3a3a;text-align:center;color:#ffffff;min-height:22px} QProgressBar::chunk{background:#ffffff} QScrollBar:vertical,QScrollBar:horizontal{background:#080808} QScrollBar::handle{background:#5a5a5a}")
            self.start_button.clicked.connect(self.start)
            self.cancel_button.clicked.connect(self.cancel)

        def _path_row(self, field, output):
            row = QWidget(); box = QHBoxLayout(row); box.setContentsMargins(0, 0, 0, 0); button = QPushButton("Browse")
            box.addWidget(field); box.addWidget(button)
            button.clicked.connect(lambda: self._browse(field, output, button))
            return row

        def _restore_focus(self):
            self.showNormal()
            self.raise_()
            self.activateWindow()

        def _browse(self, field, output, browse_button=None):
            if output:
                path = QFileDialog.getExistingDirectory(self, "Choose output folder")
            else:
                from PySide6.QtWidgets import QMenu

                menu = QMenu(self)
                choose_video = menu.addAction("Choose video file")
                choose_folder = menu.addAction("Choose video folder")
                anchor = browse_button or self.sender()
                menu_position = anchor.mapToGlobal(QPoint(0, anchor.height())) if anchor else self.pos()
                selected = menu.exec(menu_position)
                if selected is choose_video:
                    path, _ = QFileDialog.getOpenFileName(
                        self,
                        "Choose video file",
                        filter="Video files (*.mp4 *.mov *.m4v *.avi *.mkv *.webm)",
                    )
                elif selected is choose_folder:
                    path = QFileDialog.getExistingDirectory(self, "Choose input folder")
                else:
                    path = ""
            if path: field.setText(path)
            QTimer.singleShot(0, self._restore_focus)

        def start(self):
            source, output = Path(self.source.text()), Path(self.output.text())
            if not source.exists() or not output:
                QMessageBox.warning(self, "HOS HARVEST", "Choose a valid input and output path first.")
                return
            pureref_path = None
            if self.export_pureref.isChecked():
                from .pureref import find_pureref

                saved_path = self.settings.value("pureref_path", "", str)
                if saved_path and Path(saved_path).is_file():
                    pureref_path = Path(saved_path)
                else:
                    pureref_path = find_pureref()
                if pureref_path is None:
                    selected, _ = QFileDialog.getOpenFileName(
                        self,
                        "Locate PureRef.exe",
                        "",
                        "PureRef executable (PureRef.exe);;Executable files (*.exe)",
                    )
                    if selected:
                        pureref_path = Path(selected)
                        self.settings.setValue("pureref_path", str(pureref_path))
                    else:
                        continue_without = QMessageBox.question(
                            self,
                            "PureRef not found",
                            "PureRef was not located. Continue without exporting a .pur scene?",
                            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                            QMessageBox.StandardButton.Yes,
                        )
                        if continue_without == QMessageBox.StandardButton.No:
                            return
                        self.export_pureref.setChecked(False)
            config = HarvestConfig(
                source if source.is_dir() else source.parent,
                output,
                scene_threshold=self.threshold.value(),
                scene_length_seconds=self.scene_length.value(),
                image_scale=self.image_scale.value(),
                png_compression=self.png_compression.value(),
                frames_per_scene=self.frames.value(),
                min_sharpness=self.sharpness.value(),
                min_contrast=self.contrast.value(),
                increment=self.increment.value(),
                board_columns=self.board_columns.value(),
                max_image_width=self.thumbnail_width.value(),
                export_pureref=self.export_pureref.isChecked(),
                pureref_path=pureref_path,
                skip_completed=self.skip_completed.isChecked(),
            )
            self.thread = QThread(self); self.worker = Worker(source, output, config); self.worker.moveToThread(self.thread)
            self.thread.started.connect(self.worker.process); self.worker.progress.connect(self.on_progress); self.worker.completed.connect(self.on_complete); self.worker.failed.connect(self.on_failed); self.worker.completed.connect(self.thread.quit); self.worker.failed.connect(self.thread.quit); self.thread.finished.connect(self.thread.deleteLater)
            self.start_button.setEnabled(False); self.cancel_button.setEnabled(True); self.log.clear(); self.status.setText("Preparing video and detecting scenes…"); self.progress_seconds = 0; self.progress_phase = "Preparing"; self.progress_bar.setRange(0, 1); self.progress_bar.setValue(0); self.progress_bar.setFormat("Preparing… 0s"); self.progress_timer.start(); self.thread.start()

        def cancel(self):
            if self.worker: self.worker.cancel_event.set(); self.status.setText("Cancelling…"); self.progress_bar.setRange(0, 1); self.progress_bar.setValue(0); self.progress_bar.setFormat("Cancelling…")

        def _update_progress_timer(self):
            self.progress_seconds += 1
            self.progress_bar.setFormat(f"{self.progress_phase}… {self.progress_seconds}s")

        def on_progress(self, name, done, total):
            phase = name.rsplit(" — ", 1)[-1].strip().capitalize()
            if total <= 0:
                self.progress_phase = phase
                self.progress_timer.start()
                self.progress_bar.setRange(0, 1); self.progress_bar.setValue(0); self.progress_bar.setFormat(f"{phase}… {self.progress_seconds}s")
                self.status.setText(f"{name}…")
                return
            self.progress_timer.stop(); self.progress_bar.setRange(0, max(1, total)); self.progress_bar.setValue(done)
            if "extracting images" in name:
                self.progress_bar.setFormat(f"Images {done} / {total}")
            else:
                self.progress_bar.setFormat(f"{phase} {done} / {total}")
            self.status.setText(f"{name} — {done}/{total}")

        def on_complete(self, results):
            self.progress_timer.stop()
            count = sum(len(result.items) for result in results)
            skipped = sum(1 for result in results if result.skipped)
            reused = sum(1 for result in results if result.reused)
            cancelled = any(result.cancelled for result in results) or bool(self.worker and self.worker.cancel_event.is_set())
            self.log.append(f"Completed {len(results)} video(s); {count} image(s) kept.")
            if skipped:
                self.log.append(f"Skipped {skipped} unchanged completed video(s).")
            if reused:
                self.log.append(f"Regenerated output(s) from existing images for {reused} video(s).")
            if cancelled:
                self.log.append("Cancellation requested; no completion marker was written for the interrupted video.")
            for result in results:
                for error in result.errors:
                    self.log.append(f"Warning: {error}")
            final_status = "Cancelled" if cancelled else "Complete"
            self.status.setText(final_status); self.progress_bar.setRange(0, 1); self.progress_bar.setValue(0 if cancelled else 1); self.progress_bar.setFormat(final_status); self.start_button.setEnabled(True); self.cancel_button.setEnabled(False)

        def on_failed(self, message):
            self.progress_timer.stop(); self.log.append(message); self.status.setText("Failed"); self.progress_bar.setRange(0, 1); self.progress_bar.setValue(0); self.progress_bar.setFormat("Failed"); self.start_button.setEnabled(True); self.cancel_button.setEnabled(False); QMessageBox.critical(self, "HOS HARVEST", message)

    app = QApplication(sys.argv)
    app_root = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[2]))
    app.setWindowIcon(QIcon(str(app_root / "assets" / "hos_harvest.ico")))
    app.setFont(QFont("Segoe UI", 10))
    window = Window()
    window.show()

    if sys.platform == "win32":
        try:
            import ctypes

            hwnd = int(window.winId())
            dwmapi = ctypes.windll.dwmapi
            black = ctypes.c_int(0x000000)
            white = ctypes.c_int(0xFFFFFF)
            dark_mode = ctypes.c_int(1)
            dwmapi.DwmSetWindowAttribute(hwnd, 35, ctypes.byref(black), ctypes.sizeof(black))
            dwmapi.DwmSetWindowAttribute(hwnd, 36, ctypes.byref(white), ctypes.sizeof(white))
            dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(dark_mode), ctypes.sizeof(dark_mode))
        except (AttributeError, OSError):
            pass

    def activate_window():
        window.showNormal()
        window.raise_()
        window.activateWindow()

    QTimer.singleShot(0, activate_window)
    QTimer.singleShot(250, activate_window)
    return app.exec()

