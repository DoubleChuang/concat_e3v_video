import logging
import os
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from app.settings import AppSettings
from app.ui.home_window import HomeWindow
from app.ui.main_window import MainWindow
from app.ui.update_menu import auto_check_enabled
from app.ui.update_presenter import UpdatePresenter
from app.ui.upload_window import UploadWindow
from app.updater.factory import build_update_service
from app.updater.service import CheckStatus
from app.updater.tls import configure_ssl_certificates
from app.version import __version__

# Must run before any SSLContext is created: a PyInstaller build has no system CA
# path, so without certifi every HTTPS call fails with CERTIFICATE_VERIFY_FAILED.
configure_ssl_certificates()

# Let the window paint first, then check quietly in the background.
AUTO_CHECK_DELAY_MS = 3000

logger = logging.getLogger(__name__)


def _app_log_path() -> Path:
    if sys.platform == "darwin":
        base = Path.home() / "Library" / "Logs" / "concat-e3v"
    else:
        base = Path.home() / ".concat-e3v"
    return base / "app.log"


def _configure_logging(log_path: Path | None = None) -> Path:
    log_path = log_path or _app_log_path()
    log_path.parent.mkdir(parents=True, exist_ok=True)
    formatter = logging.Formatter(
        "%(asctime)s %(levelname)s %(name)s %(message)s"
    )
    root = logging.getLogger()
    if not any(
        isinstance(handler, RotatingFileHandler)
        for handler in root.handlers
    ):
        root.setLevel(logging.INFO)
        file_handler = RotatingFileHandler(
            log_path, maxBytes=1_000_000, backupCount=3, encoding="utf-8"
        )
        file_handler.setFormatter(formatter)
        root.addHandler(file_handler)
        stream_handler = logging.StreamHandler()
        stream_handler.setFormatter(formatter)
        root.addHandler(stream_handler)
    return log_path


def _run_update_probe() -> int:
    """``--check-updates``: print the check result to the terminal, no window.

    The quickest way to tell whether this machine can reach GitHub and whether the
    TLS bundle is intact (on macOS run it from inside the .app).
    """
    from app.updater.errors import UpdateError

    service = build_update_service()
    print(f"concat-e3v v{service.current_version}（{service.target.label}）")
    try:
        result = service.check()
    except UpdateError as exc:
        print(f"檢查更新失敗：{exc}")
        return 1
    latest = result.release.version if result.release else "未知"
    print(f"最新版本：{latest}")
    if result.status is CheckStatus.UP_TO_DATE:
        print("已是最新版本")
        return 0
    if result.status is CheckStatus.UNSUPPORTED_PLATFORM:
        print("這個平台沒有提供更新檔")
        return 2
    print(f"有新版本，對應檔案：{result.plan.asset.name if result.plan else '?'}")
    return 0


def _connect(
    home: HomeWindow,
    main_window: MainWindow,
    presenter: UpdatePresenter | None = None,
) -> None:
    home.quit_guard = main_window._busy
    home.e3v_requested.connect(lambda: (home.hide(), main_window.show()))
    home.upload_requested.connect(lambda: UploadWindow(home).exec())
    main_window.back_requested.connect(lambda: (main_window.hide(), home.show()))


def main() -> int:
    log_path = _configure_logging()
    logger.info(
        "concat-e3v started (pid=%s, argv=%s, log=%s)",
        os.getpid(),
        sys.argv,
        log_path,
    )
    if "--check-updates" in sys.argv:
        return _run_update_probe()

    app = QApplication(sys.argv)
    app.setApplicationName("concat-e3v")
    app.setOrganizationName("concat-e3v")
    app.setApplicationVersion(__version__)
    app.setQuitOnLastWindowClosed(False)

    presenter = UpdatePresenter(build_update_service(), parent=app)
    home = HomeWindow(updater=presenter)
    main_window = MainWindow(updater=presenter)
    _connect(home, main_window, presenter)
    app.aboutToQuit.connect(presenter.shutdown)
    home.show()

    if auto_check_enabled(AppSettings()):
        QTimer.singleShot(
            AUTO_CHECK_DELAY_MS, lambda: presenter.check(home, manual=False)
        )
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
