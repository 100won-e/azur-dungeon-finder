"""앱 실행 진입점. 실행: python src\\azur_promilia\\main.py (프로젝트 루트에서)"""
from __future__ import annotations

import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[1]
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))
from azur_promilia.ui import theme
from PySide6.QtWidgets import QApplication, QMessageBox  # noqa: E402

from azur_promilia.data.catalog_loader import load_catalog  # noqa: E402
from azur_promilia.services.rules import Rules  # noqa: E402
from azur_promilia.services.screen import ScreenRules  # noqa: E402
from azur_promilia.ui.main_window import MainWindow  # noqa: E402

if getattr(sys, "frozen", False):
    ROOT = Path(sys.executable).resolve().parent  # EXE 옆 폴더
else:
    ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "database" / "app.db"

def main() -> int:
    app = QApplication(sys.argv)
    app.setStyleSheet(theme.QSS)
    if not DB_PATH.exists():
        QMessageBox.critical(
            None, "데이터베이스 없음",
            f"데이터베이스를 찾을 수 없습니다:\n{DB_PATH}\n\n"
            "python scripts\\build_database.py 를 먼저 실행하세요.")
        return 1
    sr = ScreenRules(Rules(load_catalog(DB_PATH)))
    win = MainWindow(sr)
    win.setWindowTitle("아주르 프로밀리아 던전 찾기")
    win.resize(1280, 860)
    win.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
