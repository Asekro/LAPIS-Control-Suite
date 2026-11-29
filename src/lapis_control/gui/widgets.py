"""Shared visual components for the LAPIS desktop workspace."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import asdict, is_dataclass
from enum import IntFlag

from PySide6.QtCore import QPointF, QRectF, QSignalBlocker, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap, QWheelEvent
from PySide6.QtWidgets import (QAbstractSpinBox, QComboBox, QDoubleSpinBox, QFrame, QGridLayout,
                               QHBoxLayout, QLabel, QPushButton, QTreeWidget, QTreeWidgetItem,
                               QTreeWidgetItemIterator, QVBoxLayout, QWidget)

from .i18n import Message, bind_text, render, tr


def icon(name: str, color: str = '#91aed1', size: int = 24) -> QIcon:
    """Draw instrument symbols at native display resolution."""
    pix = QPixmap(size * 2, size * 2)
    pix.setDevicePixelRatio(2)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.scale(size / 24, size / 24)
    p.setPen(QPen(QColor(color), 1.7, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap,
                  Qt.PenJoinStyle.RoundJoin))
    if name == 'brand':
        path = QPainterPath(QPointF(12, 1))
        for point in [(23, 7), (23, 17), (12, 23), (1, 17), (1, 7)]:
            path.lineTo(*point)
        path.closeSubpath()
        p.fillPath(path, QColor('#6ce1ce'))
        p.setPen(QPen(QColor('#17324b'), 1.8))
        p.drawPolyline([QPointF(5, 14), QPointF(10, 8), QPointF(14, 15), QPointF(19, 9)])
    elif name == 'overview':
        for x, y in [(3, 3), (13, 3), (3, 13), (13, 13)]:
            p.drawRoundedRect(QRectF(x, y, 7, 7), 1.5, 1.5)
    elif name == 'vacuum':
        p.drawEllipse(QRectF(3, 3, 18, 18))
        p.drawLine(12, 13, 16, 8)
        p.drawLine(8, 17, 16, 17)
    elif name == 'bender':
        for x, y in [(5, 8), (12, 14), (19, 6)]:
            p.drawLine(x, 3, x, 21)
            p.setBrush(QColor(color))
            p.drawRoundedRect(QRectF(x-2, y, 4, 4), 1, 1)
    elif name == 'laser':
        p.drawEllipse(QRectF(8, 8, 8, 8))
        for x, y, u, v in [(12,2,12,6),(12,18,12,22),(2,12,6,12),(18,12,22,12),
                            (4,4,7,7),(17,17,20,20),(4,20,7,17),(17,7,20,4)]:
            p.drawLine(x,y,u,v)
    elif name == 'oscilloscope':
        p.drawRoundedRect(QRectF(2, 4, 20, 16), 3, 3)
        p.drawPolyline([QPointF(4,13), QPointF(8,13), QPointF(10,8), QPointF(13,16), QPointF(16,11), QPointF(20,11)])
    elif name == 'settings':
        p.translate(12, 12)
        tooth = [QPointF(-2.6, -6.3), QPointF(-1.6, -6.8), QPointF(-1.4, -9), QPointF(1.4, -9),
                 QPointF(1.6, -6.8), QPointF(2.6, -6.3)]
        for _ in range(8):
            p.drawPolyline(tooth)
            p.rotate(45)
        p.drawEllipse(QPointF(0, 0), 3, 3)
    else:
        for y, shift in [(5, 0), (10, 3), (15, 6)]:
            p.drawLine(4, y, 20-shift, y)
        p.drawLine(4, 20, 20, 20)
    p.end()
    return QIcon(pix)


def label(text: str, style: str = '', *, wrap: bool = False) -> QLabel:
    widget = QLabel()
    bind_text(widget, text)
    widget.setTextFormat(Qt.TextFormat.PlainText)
    widget.setObjectName(style)
    widget.setWordWrap(wrap)
    return widget


def button(text: str, style: str = '') -> QPushButton:
    widget = QPushButton()
    bind_text(widget, text)
    widget.setObjectName(style)
    widget.setCursor(Qt.CursorShape.PointingHandCursor)
    return widget


class _NumberInput(QDoubleSpinBox):
    def wheelEvent(self, event: QWheelEvent) -> None:
        event.ignore()


class ChoiceInput(QComboBox):
    caption_role = Qt.ItemDataRole.UserRole + 1

    def __init__(self, values: Sequence[str] | Mapping[str, str]) -> None:
        super().__init__()
        choices = values.items() if isinstance(values, Mapping) else ((value, value) for value in values)
        for key, caption in choices:
            self.add_choice(caption, key)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def add_choice(self, caption: str | Message, value: object = None) -> None:
        self.addItem(render(caption), value)
        self.setItemData(self.count()-1, caption, self.caption_role)

    def retranslate(self) -> None:
        with QSignalBlocker(self):
            for index in range(self.count()):
                caption = self.itemData(index, self.caption_role)
                if caption is not None:
                    self.setItemText(index, render(caption))

    def wheelEvent(self, event: QWheelEvent) -> None:
        event.ignore()


def number(value: float, low: float, high: float, digits: int = 2, step: float = 1.0) -> QDoubleSpinBox:
    widget = _NumberInput()
    widget.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
    widget.setDecimals(digits)
    widget.setRange(low, high)
    widget.setValue(value)
    widget.setSingleStep(step)
    widget.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.PlusMinus)
    widget.setKeyboardTracking(False)
    return widget


def combo(values: Sequence[str] | Mapping[str, str]) -> ChoiceInput:
    return ChoiceInput(values)


def row(*widgets: QWidget, stretch: bool = True) -> QHBoxLayout:
    layout = QHBoxLayout()
    layout.setSpacing(8)
    for widget in widgets:
        layout.addWidget(widget)
    if stretch:
        layout.addStretch()
    return layout


class Card(QFrame):
    def __init__(self, title: str = '') -> None:
        super().__init__()
        self.setObjectName('card')
        self.box = QVBoxLayout(self)
        self.box.setContentsMargins(18, 14, 18, 16)
        self.box.setSpacing(10)
        if title:
            self.box.addWidget(label(title, 'title'))


def fields(items: list[tuple[str, QWidget]], columns: int = 3) -> QGridLayout:
    layout = QGridLayout()
    layout.setHorizontalSpacing(14)
    for i, (title, widget) in enumerate(items):
        y, x = divmod(i, columns)
        caption = label(title, 'muted')
        caption.setBuddy(widget)
        bind_text(widget, title, prop='accessibleName')
        layout.addWidget(caption, 2*y, x)
        layout.addWidget(widget, 2*y+1, x)
    return layout


class Details(QTreeWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setColumnCount(2)
        self.setHeaderLabels(['Parameter', tr('Gerätewert')])
        self.setAlternatingRowColors(True)
        self.setMinimumHeight(175)
        self.setColumnWidth(0, 240)
        self.header().setStretchLastSection(True)

    def retranslate(self) -> None:
        self.setHeaderLabels(['Parameter', tr('Gerätewert')])
        items = QTreeWidgetItemIterator(self)
        while item := items.value():
            for col in (0, 1):
                source = item.data(col, Qt.ItemDataRole.UserRole)
                if source:
                    item.setText(col, tr(source))
                    if col == 1:
                        item.setToolTip(col, item.text(col))
            items += 1

    def display(self, data: dict) -> None:
        expanded = {self.topLevelItem(i).text(0) for i in range(self.topLevelItemCount())
                    if self.topLevelItem(i).isExpanded()}
        self.clear()

        def add(parent: QTreeWidget | QTreeWidgetItem, key: object, value: object) -> None:
            if is_dataclass(value):
                value = asdict(value)
            item = QTreeWidgetItem(parent, [str(key), ''])
            if key in ('Gelesen um', 'Statusabfrage fehlgeschlagen'):
                item.setData(0, Qt.ItemDataRole.UserRole, key)
                item.setText(0, tr(key))
            if isinstance(value, dict):
                for name, field in value.items():
                    add(item, name, field)
                item.setExpanded(str(key) in expanded)
            else:
                if isinstance(value, IntFlag):
                    value = f'0x{value:04X}  {value.name or ""}'
                elif isinstance(value, bool):
                    value = 'Ja' if value else 'Nein'
                    item.setData(1, Qt.ItemDataRole.UserRole, value)
                    value = tr(value)
                item.setText(1, '—' if value is None else str(value))
                item.setToolTip(1, item.text(1))

        for key, value in data.items():
            add(self, key, value)
