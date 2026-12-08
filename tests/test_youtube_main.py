import io
import sys
import types
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "youtube-upload"))

from youtube_upload import main as youtube_main  # noqa: E402


def test_run_main_writes_video_id_to_redirected_stdout(monkeypatch):
    monkeypatch.setattr(youtube_main, "get_youtube_handler", lambda options: object())
    monkeypatch.setattr(
        youtube_main,
        "upload_youtube_video",
        lambda youtube, options, path, total, index: "vid123",
    )
    monkeypatch.setattr(youtube_main, "debug", lambda *a, **kw: None)

    options = types.SimpleNamespace(
        title="T", open_link=False, thumb=None, playlist=None
    )
    buffer = io.StringIO()
    with redirect_stdout(buffer):
        youtube_main.run_main(None, options, ["video.mp4"])

    assert buffer.getvalue() == "vid123\n"
