"""Desktop palettes, shared widget styles and the native Windows caption."""
from __future__ import annotations

import ctypes
import logging
from string import Template
import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QFontDatabase, QPalette
from PySide6.QtWidgets import QApplication, QWidget


THEMES = {'dark': 'Dunkel', 'light': 'Hell', 'system': 'Systemeinstellung'}

# Light and dark colors for each role. The instrument rail and plots use a fixed navy background.
COLORS = {
    'window': ('#f3f6fa', '#111a25'), 'surface': ('#ffffff', '#1b2837'),
    'text': ('#192945', '#e5edf6'), 'muted': ('#566980', '#afc0d3'),
    'border': ('#dce3ed', '#354659'), 'control_border': ('#c7d2df', '#53677e'),
    'input': ('#fbfcfe', '#14202e'), 'alternate': ('#f4f7fb', '#213143'),
    'hover': ('#edf2fa', '#2b3d52'), 'pressed': ('#dbe6f6', '#364c65'),
    'accent': ('#325ee3', '#365fc9'), 'accent_hover': ('#264ec4', '#416bcf'),
    'focus': ('#446be0', '#8db2ff'), 'disabled': ('#67778c', '#91a1b3'),
    'disabled_bg': ('#eef2f6', '#273545'),
    'stop': ('#9c382a', '#ffb5a8'), 'stop_border': ('#dab7af', '#91605c'),
    'problem': ('#802c11', '#ffd4c0'), 'problem_bg': ('#ffebdf', '#542e23'),
    'warning': ('#82421a', '#ffd396'), 'warning_bg': ('#fff0d9', '#463621'),
    'online': ('#166354', '#9ce4c9'), 'online_bg': ('#e2f5ed', '#1e4038'),
}

STYLE = Template("""
QWidget { color:$text; font-size:13px; }
QMainWindow, QScrollArea, QWidget#canvas { background:$window; }
QScrollArea { border:0; }
QFrame#rail { background:#14243b; border:0; }
QLabel#brand { color:white; font-size:25px; font-weight:700; letter-spacing:1px; }
QLabel#railText { color:#becbde; }
QLabel#railValue { color:#f3f7ff; font-size:19px; font-weight:600; }
QLabel#section { color:#9aafc8; font-size:11px; font-weight:600; }
QPushButton#nav { text-align:left; padding:8px 11px; border:1px solid transparent; background:transparent; color:#d1dceb; }
QPushButton#nav:hover { background:#233851; }
QPushButton#nav:checked { background:#2d486a; color:white; font-weight:600; }
QPushButton#nav:focus { border-color:#91aed1; }
QFrame#card { background:$surface; border:1px solid $border; border-radius:12px; }
QFrame#pressure { background:#172c43; border:0; border-radius:12px; }
QLabel#light { color:#c4d4e5; }
QLabel#pressureValue { color:#f2fbff; font-size:32px; font-weight:600; }
QLabel#pageTitle { font-size:29px; font-weight:700; }
QLabel#title { font-size:16px; font-weight:600; }
QLabel#value { font-size:21px; font-weight:600; }
QLabel#muted { color:$muted; }
QLabel#keycap { background:$alternate; border:1px solid $border; border-radius:4px; padding:2px 7px; }
QLabel#message { padding:7px 12px; border-top:1px solid $border; background:$surface; color:$muted; }
QLabel#problem { padding:7px 12px; background:$problem_bg; color:$problem; }
QFrame#shotBanner { background:$warning_bg; }
QFrame#shotBanner QLabel { color:$warning; }
QLabel[status] { border-radius:7px; padding:2px 8px; }
QLabel[status="offline"] { color:$muted; background:$alternate; }
QLabel[status="online"] { color:$online; background:$online_bg; }
QLabel[status="warning"] { color:$warning; background:$warning_bg; }
QPushButton { padding:7px 12px; background:$surface; border:1px solid $control_border; border-radius:6px; font-weight:500; }
QPushButton:hover { background:$hover; border-color:$muted; }
QPushButton:pressed { background:$pressed; }
QPushButton#primary { background:$accent; color:white; border-color:$accent; font-weight:600; }
QPushButton#primary:hover { background:$accent_hover; }
QPushButton#stop { color:$stop; border-color:$stop_border; }
QPushButton:disabled, QPushButton#primary:disabled, QPushButton#stop:disabled,
QLineEdit:disabled, QComboBox:disabled, QDoubleSpinBox:disabled, QSpinBox:disabled {
    color:$disabled; background:$disabled_bg; border-color:$border; }
QLineEdit, QComboBox, QDoubleSpinBox, QSpinBox {
    padding:5px 6px; background:$input; border:1px solid $control_border; border-radius:5px; min-height:18px; }
QLineEdit:focus, QComboBox:focus, QDoubleSpinBox:focus, QSpinBox:focus { border-color:$focus; }
QTreeWidget, QListWidget { border:0; background:$surface; alternate-background-color:$alternate; }
QTreeWidget::item, QListWidget::item { padding:3px; }
QHeaderView::section { background:$alternate; color:$muted; padding:5px; border:0; }
QToolTip { background:#192b42; color:white; border:0; padding:4px; }
""")


def set_style(app: QApplication, theme: str) -> bool:
    dark = theme == 'dark' or (theme == 'system' and app.styleHints().colorScheme() == Qt.ColorScheme.Dark)
    colors = {key: pair[dark] for key, pair in COLORS.items()}
    stylesheet = STYLE.substitute(colors)
    if app.styleSheet() == stylesheet:
        return dark
    if app.style().name().lower() != 'fusion':
        app.setStyle('Fusion')
    families = QFontDatabase.families()
    family = next((f for f in ('Inter', 'Segoe UI') if f in families), app.font().family())
    app.setFont(QFont(family, 10))
    # Fusion uses the palette for menus, popups, scrollbars, checkboxes and selections.
    roles = QPalette.ColorRole
    palette = QPalette()
    for role, key in ((roles.Window, 'window'), (roles.WindowText, 'text'), (roles.Text, 'text'),
                      (roles.Base, 'input'), (roles.AlternateBase, 'alternate'), (roles.Button, 'surface'),
                      (roles.ButtonText, 'text'), (roles.Highlight, 'accent'), (roles.PlaceholderText, 'muted'),
                      (roles.Light, 'hover'), (roles.Mid, 'control_border'), (roles.Dark, 'border')):
        palette.setColor(role, QColor(colors[key]))
    palette.setColor(roles.HighlightedText, Qt.GlobalColor.white)
    for role in (roles.WindowText, roles.Text, roles.ButtonText):
        palette.setColor(QPalette.ColorGroup.Disabled, role, QColor(colors['disabled']))
    app.setPalette(palette)
    app.setStyleSheet(stylesheet)
    return dark


def set_title_bar(window: QWidget, dark: bool) -> None:
    if sys.platform != 'win32' or QApplication.platformName() != 'windows':
        return
    # DWM owns the non-client area. Windows 11 also supports explicit caption/text colors.
    hwnd = ctypes.c_void_p(int(window.winId()))
    dwm = ctypes.windll.dwmapi
    dark_mode, caption_color, text_color = 20, 35, 36
    for attribute, value in ((dark_mode, int(dark)), (caption_color, _colorref(COLORS['window'][dark])),
                             (text_color, _colorref(COLORS['text'][dark]))):
        data = ctypes.c_uint32(value)
        result = dwm.DwmSetWindowAttribute(hwnd, attribute, ctypes.byref(data), ctypes.sizeof(data))
        if result:
            logging.getLogger(__name__).debug('DWM attribute %s unavailable (HRESULT %#x)', attribute, result)


def _colorref(color: str) -> int:
    rgb = QColor(color)
    return rgb.red() | (rgb.green() << 8) | (rgb.blue() << 16)
