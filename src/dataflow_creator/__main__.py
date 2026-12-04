"""Entry point: python -m dataflow_creator"""

import sys

from PySide6.QtWidgets import QApplication, QLabel, QMainWindow


def main() -> int:
    app = QApplication(sys.argv)
    window = QMainWindow()
    window.setWindowTitle("BW Dataflow Creator")
    # Placeholder until the real UI is implemented (see CLAUDE.md roadmap)
    window.setCentralWidget(QLabel("BW Dataflow Creator – coming soon"))
    window.resize(900, 600)
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
