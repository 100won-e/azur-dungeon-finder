"""테스트 실행 시 src 폴더를 import 경로에 추가합니다."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))