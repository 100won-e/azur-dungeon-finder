"""장비 툴팁. 마우스를 올리면 HTML의 .tip과 같은 어두운 패널로 보입니다.

QToolTip 대신 직접 만든 팝업을 씁니다. QToolTip은 Windows 스타일의 영향을 받아
다크 테마가 잘 적용되지 않기 때문입니다.
"""
from __future__ import annotations

from html import escape

from PySide6.QtCore import QEvent, QObject, QPoint, QRectF, Qt
from PySide6.QtWidgets import QLabel, QWidget
from PySide6.QtGui import QColor, QGuiApplication, QPainter, QPen
from PySide6.QtWidgets import QFrame, QVBoxLayout
from azur_promilia.models.catalog import Item

OptionRows = tuple[tuple[str, str, str], ...]

BASE_CLR = "#ffd66b"
SUB_CLR = "#c3cbee"
NAME_CLR = "#ffffff"
LINE_CLR = "#3a4170"

POPUP_STYLE = """
QLabel#tip {
    background: transparent; color: #ffffff;
    padding: 14px 16px; font-size: 13px;
}
"""

_cache: dict[str, str] = {}
_popup: QLabel | None = None

class _TipFrame(QFrame):
    def paintEvent(self, ev):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        painter.setPen(QPen(QColor("#8e99cc"), 1))
        painter.setBrush(QColor("#070a14"))
        painter.drawRoundedRect(rect, 14, 14)
        painter.end()
        
def _place_popup(popup, anchor, gap=8):
    """태그 아래에 붙이고, 화면 아래가 부족하면 위로 올리며, 화면 밖으로 나가지 않게 보정."""
    popup.adjustSize()
    w, h = popup.width(), popup.height()

    below = anchor.mapToGlobal(QPoint(0, anchor.height() + gap))
    screen = QGuiApplication.screenAt(below) or QGuiApplication.primaryScreen()
    area = screen.availableGeometry()

    x = below.x()
    y = below.y()

    # 아래 공간이 부족하면 태그 위쪽으로 올림
    if y + h > area.bottom():
        top = anchor.mapToGlobal(QPoint(0, 0)).y()
        y = top - h - gap

    # 좌우, 상하 화면 안으로 보정
    x = max(area.left(), min(x, area.right() - w))
    y = max(area.top(), min(y, area.bottom() - h))
    popup.move(x, y)
    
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


def _get_popup() -> QFrame:
    global _popup
    if _popup is None:
        _popup = _TipFrame(None, Qt.ToolTip | Qt.FramelessWindowHint | Qt.NoDropShadowWindowHint)
        _popup.setAttribute(Qt.WA_TranslucentBackground, True)
        _popup.setAttribute(Qt.WA_ShowWithoutActivating, True)
        _popup.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        _popup.setStyleSheet(POPUP_STYLE)

        layout = QVBoxLayout(_popup)
        layout.setContentsMargins(0, 0, 0, 0)
        label = QLabel(_popup)
        label.setObjectName("tip")
        label.setTextFormat(Qt.RichText)
        label.setWordWrap(True)
        label.setFixedWidth(300)
        layout.addWidget(label)
        _popup.label = label
    return _popup


class _HoverTip(QObject):
    def __init__(self, widget: QWidget, html: str):
        super().__init__(widget)
        self._html = html
        widget.installEventFilter(self)

    def eventFilter(self, obj, ev) -> bool:
        if ev.type() == QEvent.Enter:
            p = _get_popup()
            p.label.setText(self._html)
            p.adjustSize()
            _place_popup(p, obj)
            p.show()
        elif ev.type() in (QEvent.Leave, QEvent.Hide, QEvent.Destroy):
            if _popup is not None:
                _popup.hide()
        return False


def attach(widget: QWidget, html: str) -> None:
    """위젯에 마우스 오버 시 보일 툴팁을 연결합니다."""
    _HoverTip(widget, html)