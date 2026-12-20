"""장비 툴팁. 마우스를 올리면 HTML의 .tip과 같은 어두운 패널로 보입니다.

QToolTip 대신 직접 만든 팝업을 씁니다. QToolTip은 Windows 스타일의 영향을 받아
다크 테마가 잘 적용되지 않기 때문입니다.
"""
from __future__ import annotations

from html import escape

from PySide6.QtCore import QEvent, QObject, QPoint, Qt
from PySide6.QtWidgets import QLabel, QWidget

from azur_promilia.models.catalog import Item

OptionRows = tuple[tuple[str, str, str], ...]

BASE_CLR = "#ffd66b"
SUB_CLR = "#c3cbee"
NAME_CLR = "#ffffff"
LINE_CLR = "#3a4170"

POPUP_STYLE = """
QLabel#tip {
    background: #070a14; color: #ffffff;
    border: 1px solid #8e99cc; border-radius: 14px;
    padding: 14px 16px; font-size: 13px;
}
"""

_cache: dict[str, str] = {}
_popup: QLabel | None = None


def item_tip(item: Item, options: OptionRows) -> str:
    if item.name in _cache:
        return _cache[item.name]

    sub = " · ".join(p for p in (item.category, item.set_name) if p)
    parts = [f'<div style="font-size:15px; font-weight:bold; color:{NAME_CLR};">{escape(item.name)}</div>']
    if sub:
        parts.append(f'<div style="color:{SUB_CLR}; font-size:11px;">{escape(sub)}</div>')
    if item.base_text:
        parts.append(f'<div style="color:{BASE_CLR}; font-weight:bold; margin-top:4px;">'
                     f'{escape(item.base_text)}</div>')

    grouped: dict[str, list[tuple[str, str]]] = {}
    for name, level, text in options:
        grouped.setdefault(name, []).append((level, text))

    for name, levels in grouped.items():
        rows = "".join(
            f'<tr><td style="color:{BASE_CLR}; font-weight:bold; padding-right:8px;">{escape(lv)}</td>'
            f'<td>{escape(tx)}</td></tr>'
            for lv, tx in levels
        )
        parts.append(
            f'<div style="border-top:1px solid {LINE_CLR}; margin-top:8px; padding-top:6px;">'
            f'<div style="color:{NAME_CLR}; font-weight:bold;">{escape(name)}</div>'
            f'<table cellspacing="2">{rows}</table></div>'
        )

    html = "".join(parts)
    _cache[item.name] = html
    return html


def _get_popup() -> QLabel:
    global _popup
    if _popup is None:
        _popup = QLabel(None, Qt.ToolTip | Qt.FramelessWindowHint)
        _popup.setObjectName("tip")
        _popup.setStyleSheet(POPUP_STYLE)
        _popup.setTextFormat(Qt.RichText)
        _popup.setWordWrap(True)
        _popup.setFixedWidth(300)
        _popup.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        _popup.setAttribute(Qt.WA_ShowWithoutActivating, True)
    return _popup


class _HoverTip(QObject):
    def __init__(self, widget: QWidget, html: str):
        super().__init__(widget)
        self._html = html
        widget.installEventFilter(self)

    def eventFilter(self, obj, ev) -> bool:
        if ev.type() == QEvent.Enter:
            p = _get_popup()
            p.setText(self._html)
            p.adjustSize()
            p.move(obj.mapToGlobal(QPoint(0, obj.height() + 8)))
            p.show()
        elif ev.type() in (QEvent.Leave, QEvent.Hide, QEvent.Destroy):
            if _popup is not None:
                _popup.hide()
        return False


def attach(widget: QWidget, html: str) -> None:
    """위젯에 마우스 오버 시 보일 툴팁을 연결합니다."""
    _HoverTip(widget, html)