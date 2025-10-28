import os
import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from app.ui.main_window import MainWindow
from app.ui.styles import GLOBAL_STYLE
from app.config import init_env


def main() -> int:
    init_env()

    # Moderne Qt-Versionen setzen High-DPI automatisch korrekt.

    app = QApplication(sys.argv)
    app.setOrganizationName("BulkTools")
    app.setApplicationName("BulkContentErsteller")

    window = MainWindow()
    app.setStyleSheet(GLOBAL_STYLE)
    window.show()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())


