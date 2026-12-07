from __future__ import annotations

import sys
from pathlib import Path
from threading import Event

from .models import HarvestConfig
from .pipeline import harvest_folder, harvest_video

HOS_HEADER = r"""⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢀⣠⢖⣠⣄⡀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀ ⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⣀⣤⣾⣿⣿⠎⠀⠀⠹⡀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢀⣤⣾⣿⣿⣿⣿⢿⣤⠴⠒⢦⡇⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢀⣠⣾⣿⣿⣿⣿⠿⠛⠁⠸⡇⠀⠀⠀⡇⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⣀⣴⣿⣿⣿⣿⠿⠋⠁⠀⠀⠀⠀⣧⠀⠀⠀⡇⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢀⣤⣶⣶⠂⠾⠿⣿⣿⡿⠛⠁⠀⠀⠀⠀⠀⠀⠀⣿⠀⠀⠀⢠⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⣴⣿⣿⣿⣿⣿⣷⣤⡀⠈⠉⠑⠒⠤⢀⡀⠀⠀⠀⠀⣿⠀⠀⠀⣼⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢀⣾⣿⣿⣿⠟⠿⠿⢿⣿⣿⣆⠀⠀⠀⠀⠀⠈⠑⢄⠀⠀⣿⠀⠀⠀⡏⠀⠀⠀⠀⠀⠀⠀⠀⠀HOUDINI OVERSIMPLIFIED⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⣾⣿⣿⣿⡏⡄⠀⠀⠀⠈⠻⣿⣧⠀⠀⠀⠀⠀⠀⠀⢳⠀⣿⠀⠀⠀⡇⠀⠀⠀TOP HARVEST - STANDALONE MOVIE REFERENCE TOOL⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢸⣿⣿⣿⣿⡀⣷⠄⠀⠀⠀⠀⠙⢿⣇⡀⠀⠀⠀⠀⠀⠀⣷⡇⠀⠀⢸⡇⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀    re1mon ⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢀⣾⣿⣿⣿⡿⠐⣁⣀⣀⢀⣾⣤⢤⣶⣿⣿⣦⡀⠀⠀⠀⠀⢸⠇⠀⠀⡾⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⣠⣿⣿⣿⣿⣿⣇⣾⣿⣿⣿⡇⠀⠻⣽⣿⣿⣿⡿⠿⣦⠀⠀⠀⡟⠀⠀⢰⠇⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀ v1.0
⠀⠀⠀⠀⠀⠀⠀⠀⠀⣼⣿⣿⣿⣿⣿⣿⡟⣌⡻⠛⠁⢰⠸⡔⣤⣉⡩⠐⠁⠀⢸⡇⠀⢰⠃⠀⠀⡎⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⣾⣿⣿⣿⣿⣿⣿⣿⣇⠀⠉⠀⠀⠀⠀⠀⠈⠙⠻⣶⢶⣶⣾⠇⢀⡏⠀⠀⠰⢣⠀⠀⠀⠀⠀      Detailed guide below.⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⣼⣿⣿⢋⣿⣿⣿⣿⣿⣿⣿⣷⠀⠤⠒⠒⠓⠘⠀⢴⢏⡟⠈⣿⠀⡞⠀⠀⢀⡇⠀⠣⡀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⣼⣿⡿⠁⣸⣿⣿⣿⣿⣿⣿⣿⣿⠀⡰⠞⠛⠛⠛⠳⠶⠿⠁⣰⣿⣼⠃⠀⠀⡼⢿⣶⡀⡇⠀⢀⠔⠚⠛⢷⣄⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⣼⣿⠟⠀⠀⣿⣿⣿⣿⣿⣿⣿⣿⣿⣄⣿⠟⠋⠉⠉⠁⠀⠀⢠⣿⣿⠃⠀⠀⠰⠁⠘⢿⠔⢀⣠⠇⣶⣶⣶⢠⣆⠙⣧⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⣰⣿⡟⠀⠀⠀⠸⣿⣿⣿⣿⣿⣿⣿⣿⣏⠻⠖⠂⠈⠒⠂⢀⣠⣿⣿⠏⠀⠀⢀⣧⣶⡶⢖⣿⠇⡿⠀⣿⣿⠏⣸⣿⡆⢸⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⢠⣿⡟⠀⠀⠀⠀⠀⢻⣿⣿⣿⣿⣿⣿⣿⣿⣷⣶⣿⣏⠩⠭⣼⣿⣿⠏⠀⠀⠀⡼⠛⢉⣴⣿⠏⣸⡇⢀⣿⡏⠀⣿⣿⠇⢸⡀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⢀⣾⡟⠀⠀⠀⠀⠀⠀⠀⠻⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣶⣿⣿⣿⠏⠀⠀⠀⡼⢁⣴⣿⡿⠁⣰⣿⠁⣸⣿⠀⢀⣿⡿⠀⠀⠃⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⣸⡟⠀⠀⠀⠀⠀⠀⠀⠀⠀⠈⠛⠿⠿⠿⠛⢛⣿⣿⣿⣿⣿⣿⣿⠏⠀⠀⠀⣰⣿⣿⡿⠋⠀⣰⣿⡟⢠⣿⡇⠀⣸⣿⠃⠀⠀⠀⠆⠀⠀⠀⠀⠀⠀⠀⠀⠀"""


def run() -> int:
    from PySide6.QtCore import QObject, QThread, Signal, Slot
    from PySide6.QtWidgets import (
        QApplication, QFileDialog, QFormLayout, QHBoxLayout, QLabel,
        QLineEdit, QMainWindow, QMessageBox, QPushButton, QProgressBar,
        QSpinBox, QDoubleSpinBox, QTextEdit, QPlainTextEdit, QVBoxLayout, QWidget,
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
            self.resize(1100, 820)
            self.thread = None
            self.worker = None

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
            self.status = QLabel("Ready")
            self.progress_bar = QProgressBar(); self.progress_bar.setRange(0, 1); self.progress_bar.setValue(0); self.progress_bar.setFormat("Ready"); self.progress_bar.setMinimumHeight(24)
            self.log = QTextEdit(); self.log.setReadOnly(True)
            self.start_button = QPushButton("START HARVEST")
            self.cancel_button = QPushButton("CANCEL")
            self.cancel_button.setEnabled(False)
            self.header = QPlainTextEdit(HOS_HEADER)
            self.header.setReadOnly(True)
            self.header.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
            self.header.setFixedHeight(330)
            self.header.setStyleSheet("QPlainTextEdit{background:#08080d;color:#d8d0dc;border:1px solid #38253f;padding:8px;font-family:Consolas,monospace;font-size:9px;}")

            form = QFormLayout()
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

            buttons = QHBoxLayout(); buttons.addWidget(self.start_button); buttons.addWidget(self.cancel_button)
            layout = QVBoxLayout(); layout.addWidget(self.header); layout.addLayout(form); layout.addLayout(buttons); layout.addWidget(self.status); layout.addWidget(self.progress_bar); layout.addWidget(self.log)
            root = QWidget(); root.setLayout(layout); self.setCentralWidget(root)
            self.setStyleSheet("QMainWindow,QWidget{background:#101017;color:#ddd5e0} QLabel{color:#c9bfcc} QLineEdit,QTextEdit,QPlainTextEdit,QDoubleSpinBox,QSpinBox{background:#181620;border:1px solid #403048;padding:5px;color:#eee8f0} QLineEdit:focus,QTextEdit:focus,QDoubleSpinBox:focus,QSpinBox:focus{border:1px solid #ad3b9f} QPushButton{background:#8e237e;border:1px solid #bd4bae;color:#fff4ff;padding:8px} QPushButton:hover{background:#ad3299} QPushButton:pressed{background:#681b60} QPushButton:disabled{background:#302935;color:#8c8390} QProgressBar{background:#181620;border:1px solid #403048;text-align:center;color:#eee8f0} QProgressBar::chunk{background:#982989} QScrollBar:vertical,QScrollBar:horizontal{background:#121119} QScrollBar::handle{background:#503957}")
            self.start_button.clicked.connect(self.start)
            self.cancel_button.clicked.connect(self.cancel)

        def _path_row(self, field, output):
            row = QWidget(); box = QHBoxLayout(row); box.setContentsMargins(0, 0, 0, 0); button = QPushButton("Browse")
            box.addWidget(field); box.addWidget(button)
            button.clicked.connect(lambda: self._browse(field, output))
            return row

        def _browse(self, field, output):
            if output:
                path = QFileDialog.getExistingDirectory(self, "Choose output folder")
            else:
                path, _ = QFileDialog.getOpenFileName(self, "Choose video, or cancel to choose a folder", filter="Video files (*.mp4 *.mov *.m4v *.avi *.mkv *.webm)")
                if not path:
                    path = QFileDialog.getExistingDirectory(self, "Choose input folder")
            if path: field.setText(path)

        def start(self):
            source, output = Path(self.source.text()), Path(self.output.text())
            if not source.exists() or not output:
                QMessageBox.warning(self, "HOS HARVEST", "Choose a valid input and output path first.")
                return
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
            )
            self.thread = QThread(self); self.worker = Worker(source, output, config); self.worker.moveToThread(self.thread)
            self.thread.started.connect(self.worker.process); self.worker.progress.connect(self.on_progress); self.worker.completed.connect(self.on_complete); self.worker.failed.connect(self.on_failed); self.worker.completed.connect(self.thread.quit); self.worker.failed.connect(self.thread.quit); self.thread.finished.connect(self.thread.deleteLater)
            self.start_button.setEnabled(False); self.cancel_button.setEnabled(True); self.log.clear(); self.status.setText("Preparing video and detecting scenes…"); self.progress_bar.setRange(0, 0); self.progress_bar.setFormat("Working…"); self.thread.start()

        def cancel(self):
            if self.worker: self.worker.cancel_event.set(); self.status.setText("Cancelling…"); self.progress_bar.setRange(0, 0); self.progress_bar.setFormat("Cancelling…")

        def on_progress(self, name, done, total):
            self.progress_bar.setRange(0, max(1, total)); self.progress_bar.setValue(done); self.progress_bar.setFormat(f"Scene {done} / {total}"); self.status.setText(f"{name} — scene {done}/{total}")

        def on_complete(self, results):
            count = sum(len(result.items) for result in results); self.log.append(f"Completed {len(results)} video(s); {count} image(s) kept."); self.status.setText("Complete"); self.progress_bar.setRange(0, 1); self.progress_bar.setValue(1); self.progress_bar.setFormat("Complete"); self.start_button.setEnabled(True); self.cancel_button.setEnabled(False)

        def on_failed(self, message):
            self.log.append(message); self.status.setText("Failed"); self.progress_bar.setRange(0, 1); self.progress_bar.setValue(0); self.progress_bar.setFormat("Failed"); self.start_button.setEnabled(True); self.cancel_button.setEnabled(False); QMessageBox.critical(self, "HOS HARVEST", message)

    app = QApplication(sys.argv); window = Window(); window.show(); return app.exec()

