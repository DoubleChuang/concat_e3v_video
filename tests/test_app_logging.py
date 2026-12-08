import logging
from logging.handlers import RotatingFileHandler

from app import main as app_main


def _remove_added_handlers(root, before):
    for handler in list(root.handlers):
        if handler not in before:
            root.removeHandler(handler)
            handler.close()


def test_configure_logging_writes_records_to_file(tmp_path):
    log_path = tmp_path / "nested" / "app.log"
    root = logging.getLogger()
    before = list(root.handlers)
    try:
        configured = app_main._configure_logging(log_path)
        logging.getLogger("tests.app_logging").info("hello-from-test")
        for handler in root.handlers:
            handler.flush()
        assert configured == log_path
        assert "hello-from-test" in log_path.read_text(encoding="utf-8")
    finally:
        _remove_added_handlers(root, before)


def test_configure_logging_does_not_duplicate_file_handlers(tmp_path):
    log_path = tmp_path / "app.log"
    root = logging.getLogger()
    before = list(root.handlers)
    try:
        app_main._configure_logging(log_path)
        app_main._configure_logging(log_path)
        added = [
            handler
            for handler in root.handlers
            if handler not in before
            and isinstance(handler, RotatingFileHandler)
        ]
        assert len(added) == 1
    finally:
        _remove_added_handlers(root, before)
