# 路徑/設定欄位 預設值與生效值顯示 設計

日期: 2026-09-24

## 問題

紀錄檔、來源目錄、輸出目錄、Client Secrets 四個欄位難以看出「預設值」或「目前生效值」：

- 紀錄檔（home_window）: 只有空欄時顯示灰色 placeholder 預設路徑，看不出目前生效值
- 來源目錄/輸出目錄（main_window）: 無 placeholder；長路徑在 QLineEdit 視覺上被截斷，看不完整
- Client Secrets（main_window + upload_window）: 無 placeholder，預設解析邏輯（repo root client_secret*.json 或 ~/.client_secrets.json）對使用者不透明

## 設計

### 生效值定義

每個欄位的「生效值」= 欄位文字 `strip()` 後若非空則用之，否則退回預設值；沒有預設值就是「未設定」。

| 欄位 | 視窗 | 預設值來源 |
|------|------|-----------|
| 紀錄檔 | home_window | `upload_mp4_to_youtube.UPLOAD_HISTORY_DEFAULT`（`~/concat-e3v-upload-history.json`） |
| 來源目錄 | main_window | 無（必填） |
| 輸出目錄 | main_window | 無（必填） |
| Client Secrets | main_window / upload_window | `upload_mp4_to_youtube._default_client_secrets_path()`（視窗建構時解析一次） |

### 呈現方式（使用者已確認：placeholder + tooltip，不做狀態標籤/重設按鈕）

1. **Placeholder（欄位為空時）**:
   - 有預設值: `預設: <path>`
   - 無預設值: `未設定`
2. **Tooltip（懸停顯示完整路徑）**:
   - 顯示目前生效值（自訂值或預設值）；完全無值時顯示 `未設定`
   - 隨 `textChanged` 即時更新（`_load_settings` 的 `setText` 會觸發 `textChanged`，不需額外呼叫）

### 共用 helper: `app/ui/path_field.py`

```python
UNSET_TEXT = "未設定"

def effective_value(value: str, default: str | None) -> str:
    return value.strip() or (default or "")

def set_effective_placeholder(edit, default):
    edit.setPlaceholderText(f"預設: {default}" if default else UNSET_TEXT)

def set_effective_tooltip(edit, value, default):
    edit.setToolTip(effective_value(value, default) or UNSET_TEXT)
```

### 各視窗變更

- **home_window**: placeholder 改用 `set_effective_placeholder(history_edit, UPLOAD_HISTORY_DEFAULT.as_posix())`；`textChanged` 連到新 slot `_update_history_tooltip`
- **main_window**: `src_edit`/`dst_edit` placeholder `未設定`；`cs_edit` placeholder 用建構時解析的 `self._cs_default`；三個欄位各加 `_update_*_tooltip` slot
- **upload_window**: 同 main_window 的 cs_edit 處理

### 不變更

- 實際解析/預設邏輯（`_default_client_secrets_path`、`get_upload_history_file`）保持原樣
- 欄位值儲存/讀取行為保持原樣
- 不做狀態標籤（欄位下方小字）、不做「重設為預設」按鈕

## 測試

- `tests/test_path_field.py`: helper 單元測試（純邏輯 + QLineEdit 行為）
- `tests/test_home_window.py`: placeholder 含預設值、tooltip 預設/自訂
- `tests/test_gui_smoke.py`: src/dst placeholder 未設定、長路徑 tooltip、cs placeholder/tooltip（monkeypatch `_default_client_secrets_path`，需在建構前）
- `tests/test_upload_window_settings.py`: cs placeholder 有/無預設、tooltip 預設/自訂