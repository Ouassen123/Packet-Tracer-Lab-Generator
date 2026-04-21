from __future__ import annotations

from pathlib import Path

from labcompiler.preflight import PreflightError


def _qt():
    try:
        from PyQt6.QtCore import QObject, QThread, pyqtSignal
    except Exception:
        try:
            from PyQt5.QtCore import QObject, QThread, pyqtSignal
        except Exception as e:
            raise RuntimeError(
                "PyQt is not installed. Install PyQt6 or PyQt5 to use the desktop UI."
            ) from e

    return QObject, QThread, pyqtSignal


QObject, QThread, pyqtSignal = _qt()


class PreviewWorker(QObject):
    progress = pyqtSignal(str)
    success = pyqtSignal(object)
    failure = pyqtSignal(object)

    def __init__(self, service, spec: dict):
        super().__init__()
        self._service = service
        self._spec = spec

    def run(self) -> None:
        try:
            self.progress.emit("Generating preview...")
            result = self._service.preview(self._spec)
            self.success.emit(result)
        except Exception as e:
            self.failure.emit(e)


class ExportWorker(QObject):
    progress = pyqtSignal(str)
    success = pyqtSignal(object)
    failure = pyqtSignal(object)

    def __init__(self, service, spec: dict, out_dir: Path, overwrite: bool):
        super().__init__()
        self._service = service
        self._spec = spec
        self._out_dir = out_dir
        self._overwrite = overwrite

    def run(self) -> None:
        try:
            self.progress.emit("Starting export...")
            result = self._service.export(
                self._spec,
                self._out_dir,
                self._overwrite,
                progress_cb=self.progress.emit,
            )
            self.success.emit(result)
        except PreflightError as e:
            self.failure.emit(e)
        except Exception as e:
            self.failure.emit(e)
