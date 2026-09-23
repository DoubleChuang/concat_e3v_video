from PySide6.QtWidgets import QLineEdit

UNSET_TEXT = "未設定"


def effective_value(value: str, default: str | None) -> str:
    return value.strip() or (default or "")


def set_effective_placeholder(edit: QLineEdit, default: str | None) -> None:
    edit.setPlaceholderText(f"預設: {default}" if default else UNSET_TEXT)


def set_effective_tooltip(edit: QLineEdit, value: str, default: str | None) -> None:
    edit.setToolTip(effective_value(value, default) or UNSET_TEXT)
