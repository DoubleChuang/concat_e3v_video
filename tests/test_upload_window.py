from pathlib import Path

from app.ui.upload_window import parse_pasted_paths, resolve_pasted_paths


def test_parse_pasted_paths_newline(tmp_path):
    a, b = tmp_path / "a.mp4", tmp_path / "b.mp4"
    assert parse_pasted_paths(f"{a}\n{b}") == [str(a), str(b)]


def test_parse_pasted_paths_comma_and_quotes(tmp_path):
    a, b = tmp_path / "a.mp4", tmp_path / "b.mp4"
    raw = f'"{a}", \'{b}\''
    assert parse_pasted_paths(raw) == [str(a), str(b)]


def test_parse_pasted_paths_expanduser_and_blanks():
    assert parse_pasted_paths("  \n ~ \n\n /tmp/x.mp4 ") == [
        str(Path.home()),
        "/tmp/x.mp4",
    ]


def test_parse_pasted_paths_file_url(tmp_path):
    path = tmp_path / "a b.mp4"
    path.write_bytes(b"x")
    assert parse_pasted_paths(path.as_uri()) == [str(path)]


def test_parse_pasted_paths_file_url_with_unicode(tmp_path):
    path = tmp_path / "行車 記錄.mp4"
    path.write_bytes(b"x")
    assert parse_pasted_paths(path.as_uri()) == [str(path)]


def test_parse_pasted_paths_localhost_file_url(tmp_path):
    path = tmp_path / "a.mp4"
    path.write_bytes(b"x")
    uri = path.as_uri().replace("file://", "file://localhost", 1)
    assert parse_pasted_paths(uri) == [str(path)]


def test_parse_pasted_paths_quoted_file_url(tmp_path):
    path = tmp_path / "a b.mp4"
    path.write_bytes(b"x")
    assert parse_pasted_paths(f'"{path.as_uri()}"') == [str(path)]


def test_parse_pasted_paths_file_url_mixed_with_plain_path(tmp_path):
    url_path = tmp_path / "a b.mp4"
    plain_path = tmp_path / "c.mp4"
    url_path.write_bytes(b"x")
    plain_path.write_bytes(b"x")
    text = f"{url_path.as_uri()}\n{plain_path}"
    assert parse_pasted_paths(text) == [str(url_path), str(plain_path)]


def test_resolve_pasted_paths(tmp_path):
    ok = tmp_path / "a.mp4"
    ok.write_bytes(b"x")
    txt = tmp_path / "b.txt"
    txt.write_bytes(b"x")
    missing = tmp_path / "nope.mp4"
    valid, invalid = resolve_pasted_paths(f"{ok}\n{txt}\n{missing}")
    assert valid == [ok]
    reasons = {p: r for p, r in invalid}
    assert reasons[str(txt)] == "不支援的格式"
    assert reasons[str(missing)] == "檔案不存在"