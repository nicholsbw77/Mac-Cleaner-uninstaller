import logging
import sys

from PySide6.QtWidgets import QApplication

from maccleaner.db.database import Database
from maccleaner.utils.paths import get_db_path
from maccleaner.ui.main_window import MainWindow
from maccleaner.ui.theme import apply_theme


def main():
    logging.basicConfig(
        level=logging.DEBUG,
        format="%(levelname)s %(name)s: %(message)s",
    )

    app = QApplication(sys.argv)
    app.setApplicationName("MacCleaner")
    app.setOrganizationName("com.maccleaner")

    apply_theme(app)

    db = Database(get_db_path())
    db.connect()

    window = MainWindow(db=db)
    window.show()

    exit_code = app.exec()
    db.close()
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
