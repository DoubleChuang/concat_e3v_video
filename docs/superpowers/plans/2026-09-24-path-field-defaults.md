# 路徑/設定欄位 預設值與生效值 UI 優化 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 讓紀錄檔、來源目錄、輸出目錄、Client Secrets 四個欄位能清楚看到「預設值」與「目前生效值」。

**Architecture:** 新增共用 helper `app/ui/path_field.py` 提供 placeholder/tooltip 設定函式；三個視窗（home/main/upload）各自在初始化與 textChanged 時呼叫。生效值 = 欄位文字非空則用之，否則退回預設；無預設則「未設定」。

**Tech Stack:** Python 3.11, PySide6, pytest (QT_QPA_PLATFORM=offscreen)

## Global Constraints

- 生效值規則：`text.strip() or default or ""`；無值時 tooltip 與 placeholder 顯示「未設定」
- Client Secrets 預設值一律用 `upload_mp4_to_youtube._default_client_secrets_path()`（與實際上傳邏輯一致），且只在視窗建構時解析一次
- 所有 UI 文字維持繁體中文，placeholder 格式 `預設: <path>`（沿用 home_window 現有格式）
- 測試命令：從 repo root 執行 `pytest -q`（tests/ 有 `__init__.py`，root 會自動進 sys.path）

---

### Task 0: 寫設計文件與計畫文件並提交

**Files:**
- Create: `docs/superpowers/specs/2026-09-24-path-field-defaults-design.md`（設計摘要：生效值定義、三個視窗的 placeholder/tooltip 行為）
- Create: `docs/superpowers/plans/2026-09-24-path-field-defaults.md`（本計畫內容）
- Test: 無

- [ ] **Step 1: 寫兩份文件**（內容同本計畫與已核准設計）
- [ ] **Step 2: 提交**

```bash
git add docs/superpowers/specs/2026-09-24-path-field-defaults-design.md docs/superpowers/plans/2026-09-24-path-field-defaults.md
git commit -m "docs: design and plan for path field default visibility"
```

---

### Task 1: 共用 helper `app/ui/path_field.py`

**Files:**
- Create: `app/ui/path_field.py`
- Test: `tests/test_path_field.py`

**Interfaces:**
- Produces:
  - `UNSET_TEXT: str` = `"未設定"`
  - `effective_value(value: str, default: str | None) -> str` — 傳回 `value.strip() or (default or "")`
  - `set_effective_placeholder(edit: QLineEdit, default: str | None) -> None` — default 非空設 `預設: {default}`，否則 `未設定`
  - `set_effective_tooltip(edit: QLineEdit, value: str, default: str | None) -> None` — tooltip = 生效值或 `未設定`

- [ ] **Step 1: 寫 failing test**

```python
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtWidgets import QApplication, QLineEdit

from app.ui.path_field import (
    UNSET_TEXT,
    effective_value,
    set_effective_placeholder,
    set_effective_tooltip,
)


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    return app


def test_effective_value_uses_text():
    assert effective_value("/a/b", "/default") == "/a/b"


def test_effective_value_falls_back_to_default():
    assert effective_value("  ", "/default") == "/default"


def test_effective_value_empty_without_default():
    assert effective_value("", None) == ""


def test_placeholder_shows_default(qapp):
    edit = QLineEdit()
    set_effective_placeholder(edit, "/tmp/cs.json")
    assert edit.placeholderText() == "預設: /tmp/cs.json"


def test_placeholder_unset(qapp):
    edit = QLineEdit()
    set_effective_placeholder(edit, None)
    assert edit.placeholderText() == UNSET_TEXT


def test_tooltip_uses_value(qapp):
    edit = QLineEdit()
    set_effective_tooltip(edit, "/custom", "/default")
    assert edit.toolTip() == "/custom"


def test_tooltip_falls_back_to_default(qapp):
    edit = QLineEdit()
    set_effective_tooltip(edit, "", "/default")
    assert edit.toolTip() == "/default"


def test_tooltip_unset(qapp):
    edit = QLineEdit()
    set_effective_tooltip(edit, "", None)
    assert edit.toolTip() == UNSET_TEXT
```

- [ ] **Step 2: 確認測試失敗**

Run: `pytest tests/test_path_field.py -v`
Expected: FAIL（`ModuleNotFoundError: app.ui.path_field`）

- [ ] **Step 3: 實作**

```python
from PySide6.QtWidgets import QLineEdit

UNSET_TEXT = "未設定"


def effective_value(value: str, default: str | None) -> str:
    return value.strip() or (default or "")


def set_effective_placeholder(edit: QLineEdit, default: str | None) -> None:
    edit.setPlaceholderText(f"預設: {default}" if default else UNSET_TEXT)


def set_effective_tooltip(edit: QLineEdit, value: str, default: str | None) -> None:
    edit.setToolTip(effective_value(value, default) or UNSET_TEXT)
```

- [ ] **Step 4: 確認測試通過**

Run: `pytest tests/test_path_field.py -v`
Expected: PASS

- [ ] **Step 5: 提交**

```bash
git add app/ui/path_field.py tests/test_path_field.py
git commit -m "feat: add path field placeholder/tooltip helpers"
```

---

### Task 2: 紀錄檔欄位（home_window）

**Files:**
- Modify: `app/ui/home_window.py:10,45`（import、placeholder 改用 helper）
- Test: `tests/test_home_window.py`

**Interfaces:**
- Consumes: `set_effective_placeholder`, `set_effective_tooltip`（Task 1）、`UPLOAD_HISTORY_DEFAULT`（已有）
- Produces: 無（僅行為）

- [ ] **Step 1: 寫 failing test**（加在 `tests/test_home_window.py`）

```python
from upload_mp4_to_youtube import UPLOAD_HISTORY_DEFAULT


def test_history_placeholder_shows_default(qapp, monkeypatch, tmp_path):
    home = _make_home(tmp_path, monkeypatch)
    assert home.history_edit.placeholderText() == f"預設: {UPLOAD_HISTORY_DEFAULT.as_posix()}"


def test_history_tooltip_default_when_empty(qapp, monkeypatch, tmp_path):
    home = _make_home(tmp_path, monkeypatch)
    assert home.history_edit.toolTip() == UPLOAD_HISTORY_DEFAULT.as_posix()


def test_history_tooltip_updates_on_edit(qapp, monkeypatch, tmp_path):
    home = _make_home(tmp_path, monkeypatch)
    home.history_edit.setText(str(tmp_path / "h.json"))
    assert home.history_edit.toolTip() == str(tmp_path / "h.json")
```

- [ ] **Step 2: 確認測試失敗**

Run: `pytest tests/test_home_window.py::test_history_placeholder_shows_default tests/test_home_window.py::test_history_tooltip_default_when_empty tests/test_home_window.py::test_history_tooltip_updates_on_edit -v`
Expected: FAIL（tooltip 為空、placeholder 無 `預設: ` 前綴）

- [ ] **Step 3: 實作**

在 `app/ui/home_window.py`：
- import 加 `from app.ui.path_field import set_effective_placeholder, set_effective_tooltip`
- 第 45 行換成 `set_effective_placeholder(self.history_edit, UPLOAD_HISTORY_DEFAULT.as_posix())`
- textChanged 除了 `_save_history_file` 再加一個 slot：

```python
        self.history_edit.textChanged.connect(self._update_history_tooltip)
```

```python
    def _update_history_tooltip(self, text):
        set_effective_tooltip(
            self.history_edit, text, UPLOAD_HISTORY_DEFAULT.as_posix()
        )
```

（`_load_settings` 的 setText 會觸發 textChanged，tooltip 自動更新，不需額外呼叫）

- [ ] **Step 4: 確認測試通過**

Run: `pytest tests/test_home_window.py -v`
Expected: PASS（含既有測試）

- [ ] **Step 5: 提交**

```bash
git add app/ui/home_window.py tests/test_home_window.py
git commit -m "feat: show effective history file value in home window"
```

---

### Task 3: 來源/輸出目錄與 Client Secrets（main_window）

**Files:**
- Modify: `app/ui/main_window.py:14,38-48,99-102,142-156`
- Test: `tests/test_gui_smoke.py`

**Interfaces:**
- Consumes: `set_effective_placeholder`, `set_effective_tooltip`（Task 1）、`_default_client_secrets_path`（upload_mp4_to_youtube.py:431）
- Produces: 無

- [ ] **Step 1: 寫 failing test**（加在 `tests/test_gui_smoke.py`）

```python
def test_src_dst_placeholder_unset(qapp, monkeypatch, tmp_path):
    window = _make_window(tmp_path, monkeypatch)
    assert window.src_edit.placeholderText() == "未設定"
    assert window.dst_edit.placeholderText() == "未設定"


def test_src_tooltip_shows_full_path(qapp, monkeypatch, tmp_path):
    window = _make_window(tmp_path, monkeypatch)
    long_path = str(tmp_path / "a" * 80 / "sub")
    window.src_edit.setText(long_path)
    assert window.src_edit.toolTip() == long_path


def test_src_tooltip_unset_when_empty(qapp, monkeypatch, tmp_path):
    window = _make_window(tmp_path, monkeypatch)
    window.src_edit.clear()
    assert window.src_edit.toolTip() == "未設定"


def test_cs_placeholder_shows_default(qapp, monkeypatch, tmp_path):
    monkeypatch.setattr(
        "app.ui.main_window._default_client_secrets_path", lambda: "/tmp/cs.json"
    )
    window = _make_window(tmp_path, monkeypatch)
    assert window.cs_edit.placeholderText() == "預設: /tmp/cs.json"


def test_cs_tooltip_default_and_custom(qapp, monkeypatch, tmp_path):
    monkeypatch.setattr(
        "app.ui.main_window._default_client_secrets_path", lambda: "/tmp/cs.json"
    )
    window = _make_window(tmp_path, monkeypatch)
    assert window.cs_edit.toolTip() == "/tmp/cs.json"
    window.cs_edit.setText("/tmp/other.json")
    assert window.cs_edit.toolTip() == "/tmp/other.json"
```

- [ ] **Step 2: 確認測試失敗**

Run: `pytest tests/test_gui_smoke.py -k "placeholder or tooltip" -v`
Expected: FAIL（placeholder/tooltip 不符合預期）

- [ ] **Step 3: 實作**

在 `app/ui/main_window.py`：
- import 加：
  - `from app.ui.path_field import set_effective_placeholder, set_effective_tooltip`
  - `from upload_mp4_to_youtube import _default_client_secrets_path`
- `__init__` 中 src/dst 建構後加 placeholder（無預設值）：

```python
        set_effective_placeholder(self.src_edit, None)
        set_effective_placeholder(self.dst_edit, None)
```

- cs_edit 建構後（在 `_load_settings()` 之前）加：

```python
        self._cs_default = _default_client_secrets_path()
        set_effective_placeholder(self.cs_edit, self._cs_default)
        self.cs_edit.textChanged.connect(self._update_cs_tooltip)
```

- src/dst 的 textChanged 原本已連 `_save_src_dir`/`_save_dst_dir`，再加 tooltip slot；新增三個方法：

```python
    def _update_src_tooltip(self, text):
        set_effective_tooltip(self.src_edit, text, None)

    def _update_dst_tooltip(self, text):
        set_effective_tooltip(self.dst_edit, text, None)

    def _update_cs_tooltip(self, text):
        set_effective_tooltip(self.cs_edit, text, self._cs_default)
```

- [ ] **Step 4: 確認測試通過**

Run: `pytest tests/test_gui_smoke.py -v`
Expected: PASS（含既有測試）

- [ ] **Step 5: 提交**

```bash
git add app/ui/main_window.py tests/test_gui_smoke.py
git commit -m "feat: show effective src/dst/client-secrets values in E3V window"
```

---

### Task 4: Client Secrets（upload_window）

**Files:**
- Modify: `app/ui/upload_window.py:10-17,128-136`
- Test: `tests/test_upload_window_settings.py`

**Interfaces:**
- Consumes: `set_effective_placeholder`, `set_effective_tooltip`（Task 1）、`_default_client_secrets_path`（upload_mp4_to_youtube.py:431）
- Produces: 無

- [ ] **Step 1: 寫 failing test**（加在 `tests/test_upload_window_settings.py`，在既有 import 下）

```python
def test_cs_placeholder_shows_default(qapp, monkeypatch, tmp_path):
    monkeypatch.setattr(
        "app.ui.upload_window._default_client_secrets_path", lambda: "/tmp/cs.json"
    )
    window = _make_window(tmp_path, monkeypatch)
    assert window.cs_edit.placeholderText() == "預設: /tmp/cs.json"


def test_cs_placeholder_unset(qapp, monkeypatch, tmp_path):
    monkeypatch.setattr(
        "app.ui.upload_window._default_client_secrets_path", lambda: None
    )
    window = _make_window(tmp_path, monkeypatch)
    assert window.cs_edit.placeholderText() == "未設定"


def test_cs_tooltip_default_and_custom(qapp, monkeypatch, tmp_path):
    monkeypatch.setattr(
        "app.ui.upload_window._default_client_secrets_path", lambda: "/tmp/cs.json"
    )
    window = _make_window(tmp_path, monkeypatch)
    assert window.cs_edit.toolTip() == "/tmp/cs.json"
    window.cs_edit.setText("/tmp/other.json")
    assert window.cs_edit.toolTip() == "/tmp/other.json"
```

- [ ] **Step 2: 確認測試失敗**

Run: `pytest tests/test_upload_window_settings.py -k "cs_" -v`
Expected: FAIL

- [ ] **Step 3: 實作**

在 `app/ui/upload_window.py`：
- import 加：
  - `from app.ui.path_field import set_effective_placeholder, set_effective_tooltip`
  - `from upload_mp4_to_youtube import _default_client_secrets_path`
- `__init__` 中 `self.cs_edit` 建構後、`self._load_settings()` 之前加：

```python
        self._cs_default = _default_client_secrets_path()
        set_effective_placeholder(self.cs_edit, self._cs_default)
        self.cs_edit.textChanged.connect(self._update_cs_tooltip)
```

- 新增方法：

```python
    def _update_cs_tooltip(self, text):
        set_effective_tooltip(self.cs_edit, text, self._cs_default)
```

- [ ] **Step 4: 確認測試通過**

Run: `pytest tests/test_upload_window_settings.py -v`
Expected: PASS（含既有測試）

- [ ] **Step 5: 提交**

```bash
git add app/ui/upload_window.py tests/test_upload_window_settings.py
git commit -m "feat: show effective client-secrets value in upload window"
```

---

### Task 5: 全量測試驗證

- [ ] **Step 1: 執行完整測試**

Run: `pytest -q`
Expected: 全部 PASS

- [ ] **Step 2: 手動冒煙檢查（可選）**

`python main.py` 啟動 GUI，確認：
- Home 視窗：紀錄檔空欄顯示 `預設: ~/concat-e3v-upload-history.json`，滑鼠懸停顯示完整路徑
- E3V 視窗：來源/輸出目錄空欄顯示「未設定」；填入長路徑後懸停顯示完整路徑；Client Secrets 顯示 `預設: <解析路徑>`
- 上傳視窗：Client Secrets 同上

無需 commit（無程式碼變更）。