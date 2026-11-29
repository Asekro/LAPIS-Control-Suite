"""Translate desktop UI text while retaining the source messages of live widgets."""
from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import QCoreApplication, QLibraryInfo, QLocale, QObject, QTranslator
from PySide6.QtGui import QKeySequence

from .translations import ENGLISH


LANGUAGES = {'de': 'Deutsch', 'en': 'English'}


def set_language(code: str) -> QLocale:
    locale = QLocale('en_GB' if code == 'en' else 'de_DE')
    app = QCoreApplication.instance()
    catalog = app.findChild(QTranslator, 'lapisQtBase')
    if catalog is not None and locale == QLocale():
        return locale
    QLocale.setDefault(locale)
    if catalog is None:
        catalog = QTranslator(app)
        catalog.setObjectName('lapisQtBase')
    else:
        app.removeTranslator(catalog)
    if code == 'de' and catalog.load(locale, 'qtbase', '_', QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)):
        app.installTranslator(catalog)
    return locale


def tr(source: str) -> str:
    if QLocale().language() == QLocale.Language.English:
        return ENGLISH.get(source, source)
    return source


@dataclass(frozen=True)
class Message:
    source: str
    args: tuple[object, ...]

    def __str__(self) -> str:
        template = tr(self.source)
        return template.format(*self.args) if self.args else template


def msg(source: str, *args: object) -> Message:
    """Keep formatted values separate from the text that changes with the language."""
    return Message(source, args)


def render(text: str | Message | QKeySequence) -> str:
    if isinstance(text, QKeySequence):
        return text.toString(QKeySequence.SequenceFormat.NativeText)
    return tr(text) if isinstance(text, str) else str(text)


def bind_text(widget: QObject, text: str | Message | QKeySequence, *, prop: str = 'text') -> None:
    """Bind a Qt string property so it can be updated in place on a language change."""
    if isinstance(text, str) and text not in ENGLISH:
        if hasattr(widget, '_ui_text'):
            widget._ui_text.pop(prop, None)
    else:
        if not hasattr(widget, '_ui_text'):
            widget._ui_text = {}
        widget._ui_text[prop] = text
    widget.setProperty(prop, render(text))


def retranslate(root: QObject) -> None:
    for widget in [root, *root.findChildren(QObject)]:
        for prop, text in getattr(widget, '_ui_text', {}).items():
            widget.setProperty(prop, render(text))
