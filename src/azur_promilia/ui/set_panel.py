"""세트 효과 패널: 선택한 속성·효과로 나오는 세트를 탭으로 보여 주고, 2세트·4세트 문구를 표시합니다.

세트 칩(목록 필터)과는 별개입니다.
"""
from __future__ import annotations

from html import escape

from PySide6.QtWidgets import QButtonGroup, QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout


class SetPanel(QFrame):
    def __init__(self, set_bonus: dict[str, tuple[str, str]], parent=None):
        super().__init__(parent)
        self.setObjectName("panel")
        self._bonus = set_bonus

        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 12, 16, 14)
        lay.setSpacing(10)

        title = QLabel("세트 효과")
        title.setObjectName("h2")
        lay.addWidget(title)

        tabs = QHBoxLayout()
        tabs.setSpacing(6)
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        for name in self._bonus:
            btn = QPushButton(name)
            btn.setObjectName("chip")
            btn.setCheckable(True)
            btn.clicked.connect(lambda _=False, n=name: self.show_set(n))
            self._group.addButton(btn)
            tabs.addWidget(btn)
        tabs.addStretch(1)
        lay.addLayout(tabs)

        self._body = QLabel("")
        self._body.setWordWrap(True)
        lay.addWidget(self._body)
        self.show_set(None)

    def filter_sets(self, names):
        keep = set(names)
        current = None
        for btn in self._group.buttons():
            visible = btn.text() in keep
            btn.setVisible(visible)
            if visible and btn.isChecked():
                current = btn.text()
            elif not visible:
                btn.setChecked(False)
        self.show_set(current)

    def show_set(self, name):
        if name is None or name not in self._bonus:
            self._body.setText("세트를 고르면 2세트와 4세트 효과를 보여 줘요.")
            for btn in self._group.buttons():
                btn.setChecked(False)
            return
        b2, b4 = self._bonus[name]
        self._body.setText(
            f"<b>{escape(name)}</b><br>"
            f"2세트: {escape(b2)}<br>"
            f"4세트: {escape(b4)}"
        )
        for btn in self._group.buttons():
            btn.setChecked(btn.text() == name)
