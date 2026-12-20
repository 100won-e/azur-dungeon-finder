"""HTML 다크 테마를 PySide6 스타일시트(QSS)로 옮긴 파일.

색 이름은 HTML의 :root 변수와 맞춰 두었습니다.
"""
from __future__ import annotations

# --- 색 (HTML :root 변수) ---
BG = "#0e1120"
PANEL = "#171b2e"
PANEL_2 = "#1e2339"
LINE = "#2b3154"
FG = "#ece6d6"
MUTED = "#9ba3c6"
GOLD = "#d9b26f"
GOLD_SOFT = "rgba(217, 178, 111, 36)"
TEAL = "#7cc7bd"
DISABLED = "#4f5678"
TIP_BG = "#070a14"
TIP_BORDER = "#8e99cc"

# --- 글꼴 (Windows에 없으면 뒤의 글꼴로 대체됩니다) ---
SANS = '"Noto Sans KR", "Malgun Gothic"'
SERIF = '"Gowun Batang", "Noto Serif KR", "Batang"'

# 속성 색: HTML 속성 칩의 --c 값입니다. 아직 확인 전이라 임시 값입니다.
ATTR_COLORS = {
    "불": "#e8443f",
    "물": "#3b9be6",
    "번개": "#5b63e8",
    "땅": "#d9893a",
    "바람": "#ee8a35",
    "나무": "#6fbe3e",
    "얼음": "#2fc4d6",
    "빛": "#f1c232",
    "어둠": "#8a4fd6",
    "무속성": "#8ea2b6",
}


def _mix(hex_color: str, base: str = PANEL_2, ratio: float = 0.26) -> str:
    """HTML의 color-mix(26%)와 같은 방식으로 두 색을 섞습니다."""
    a = [int(hex_color[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(base[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x * ratio + y * (1 - ratio)):02x}" for x, y in zip(a, b))


_ATTR_TAG_RULES = "\n".join(
    f'QLabel#tag[attr="{name}"] {{ border-left: 3px solid {color}; }}'
    for name, color in ATTR_COLORS.items()
)
_ATTR_CHIP_RULES = "\n".join(
    f'QPushButton#chip[attr="{name}"]:checked {{ background: {_mix(color)}; '
    f'border: 1px solid {color}; color: {FG}; font-weight: bold; }}'
    for name, color in ATTR_COLORS.items()
)

QSS = f"""
QWidget {{ color: {FG}; font-family: {SANS}; font-size: 14px; }}
QWidget#root {{ background: {BG}; }}
QLabel {{ background: transparent; }}

QLabel#h1 {{ font-family: {SERIF}; font-size: 27px; font-weight: bold; }}
QLabel#h2 {{ font-family: {SERIF}; font-size: 19px; font-weight: bold; }}
QLabel#lead {{ color: {MUTED}; }}
QLabel#muted {{ color: {MUTED}; font-size: 12px; }}
QLabel#gold {{ color: {GOLD}; font-size: 12px; }}
QLabel#grow {{ color: {TEAL}; font-size: 12px; }}
QLabel#rowtitle {{ font-weight: bold; font-size: 14px; }}

QFrame#header {{ border-bottom: 1px solid {LINE}; }}
QFrame#panel {{ background: {PANEL}; border: 1px solid {LINE}; border-radius: 16px; }}
QFrame#card {{ background: {PANEL}; border: 1px solid {LINE}; border-radius: 14px; }}
QFrame#row {{ border-top: 1px solid {LINE}; }}

QLineEdit {{
    background: {PANEL}; border: 1px solid {LINE}; border-radius: 12px;
    padding: 10px 14px; color: {FG}; font-size: 15px;
}}
QLineEdit:focus {{ border: 1px solid {GOLD}; }}

QPushButton#chip {{
    background: {PANEL_2}; border: 1px solid {LINE}; border-radius: 15px;
    padding: 6px 13px; color: {FG}; font-size: 13px; min-height: 18px;
}}
QPushButton#chip:hover:!disabled {{ border-color: {GOLD}; }}
QPushButton#chip:checked {{ background: {GOLD}; border-color: {GOLD}; color: #1a1408; font-weight: bold; }}
QPushButton#chip:disabled {{ color: {DISABLED}; }}
{_ATTR_CHIP_RULES}

QToolButton#more {{
    border: 1px solid {GOLD}; border-radius: 12px; padding: 4px 12px;
    color: {GOLD}; background: transparent; font-size: 12px;
}}
QToolButton#more:checked {{ background: {GOLD_SOFT}; }}

QLabel#tag {{
    background: {PANEL_2}; border: 1px solid transparent; border-radius: 7px;
    padding: 3px 9px; font-size: 12px;
}}
QLabel#tag[hit="true"] {{
    background: {GOLD_SOFT}; border: 1px solid {GOLD}; color: {GOLD}; font-weight: bold;
}}
QLabel#tag[dim="true"] {{
    background: transparent; border: 1px dashed {LINE}; color: {MUTED};
}}
{_ATTR_TAG_RULES}

QLabel#empty {{
    color: {MUTED}; border: 1px dashed {LINE}; border-radius: 12px; padding: 14px 2px;
}}

QScrollArea {{ background: transparent; border: none; }}
QScrollArea QWidget {{ background: transparent; }}
QWidget#qt_scrollarea_viewport {{ background: transparent; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 0; }}
QScrollBar::handle:vertical {{ background: #3a4170; border-radius: 5px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: #5a6494; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}

QToolTip {{
    background: {TIP_BG}; color: #ffffff; border: 1px solid {TIP_BORDER};
    padding: 12px 14px; font-size: 13px;
}}
"""


def set_prop(widget, **props) -> None:
    """동적 속성을 바꾸고 QSS를 다시 적용합니다. 불리언 값은 "true"/"false" 문자열이 됩니다."""
    for key, value in props.items():
        widget.setProperty(key, str(value).lower() if isinstance(value, bool) else value)
    widget.style().unpolish(widget)
    widget.style().polish(widget)