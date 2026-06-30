# main.py
"""
Entry point execution script for the IDO Cloud Dial Searcher application.
Launches the PyQt6 GUI framework runtime context loop.
"""

import sys
from PyQt6.QtWidgets import QApplication
from main_window import DialSearcherApp


def main():
    # Instantiate the application context runtime.
    app = QApplication(sys.argv)

    # Create and present the application main window.
    window = DialSearcherApp()
    window.show()

    # Hand off thread execution focus to the PyQt loop runtime engine safely.
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
