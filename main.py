import sys
from PySide6.QtWidgets import QApplication

from database import init_db
from ui.main_window import APP_STYLE, MainWindow


if __name__ == "__main__":
    init_db()

    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(APP_STYLE)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())