from __future__ import annotations

import sys


def main() -> None:
    try:
        from PyQt6.QtWidgets import QApplication
    except Exception:
        try:
            from PyQt5.QtWidgets import QApplication
        except Exception as e:
            msg = (
                "PyQt is not installed. Install one of:\n"
                "- PyQt6 (recommended): python -m pip install PyQt6\n"
                "- PyQt5: python -m pip install PyQt5\n"
            )
            print(msg)
            raise SystemExit(1) from e

    from .main_window import MainWindow

    app = QApplication(sys.argv)
    w = MainWindow()
    w.show()
    raise SystemExit(app.exec())
