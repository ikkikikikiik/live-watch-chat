若使用者要求學習、安裝或更新已安裝的技能，請先讀 [INSTALL.md](INSTALL.md)，只安裝對應代理的版本。以下流程供修改原始碼時使用。

# live-watch-chat 維護指南（AGENTS）

本專案根目錄是 **Codex** 與 **Antigravity（agy）** 兩版 `live-watch-chat` 技能包的唯一共用原始碼來源。本機已安裝的技能目錄屬於建置與安裝輸出：

- Codex 安裝輸出：`~/.codex/skills/live-watch-chat`
- Antigravity 安裝輸出：`~/.gemini/config/skills/live-watch-chat`

**禁止直接修改已安裝副本。** 直接編輯上述安裝目錄會在下次安裝時被覆蓋，或導致兩版行為與文件分歧。

## 目錄分工

- `common/scripts/`：兩版共用的核心程式與前端（`chat.py`、`discussion.py`、`session.py`、`setup.py`、`start.py`、`chat.html`、`share.html`、`viewers.json`）。共用邏輯與 UI 一律改在此處，不得寫死單一平台名稱，應保留 `build.py` 處理的樣板佔位符。
- `variants/codex/` 與 `variants/agy/`：保留平台差異的檔案，包括各自 `scripts/provider.py`、`scripts/start.sh`、`SKILL.md`（以及 Codex 專用的 `agents/`）。
- `discussion.md`：兩版共用的觀眾互動、通用陪看與本場記憶說明；打包時會取代兩版 `SKILL.md` 中的 `## 加入討論` 段落。
- `tests/`：自動化測試（`session_test.py`、`integration.py`、`ui.cjs`）。
- `build.py`：將 `common/` 與各 `variants/` 組合成兩個可獨立安裝的 ZIP，並支援 `--install` 同步寫入兩個已安裝目錄。

## 標準變更與安裝流程

日後任何功能修改、錯誤修正或文案調整，請依序完成下列步驟：

1. **修改共用或平台原始碼**
   - 共用功能、互動規則、UI 或觀眾設定：修改 `common/scripts/` 與 `discussion.md`。
   - 單一平台專屬設定（CLI 呼叫、預設模型／強度、啟動腳本、服務名稱）：修改 `variants/codex/` 或 `variants/agy/`。
2. **同步更新測試與文件**
   - 視變更範圍更新 `tests/session_test.py`、`tests/integration.py`、`tests/ui.cjs` 與 `README.md`。
3. **打包產出**
   - 在專案根目錄執行 `python build.py`，產生上層目錄的 `live-watch-chat.zip` 與 `live-watch-chat-agy.zip`（打包過程會同時驗證 Python 語法編譯）。
4. **執行測試**
   - 單元測試：`python tests/session_test.py`
   - 整合測試：`python tests/integration.py`（直接驗證打包後的兩個 ZIP）
   - 前端測試：`node tests/ui.cjs`
5. **核對差異**
   - 安裝前先比對打包內容或原始碼與已安裝副本（`~/.codex/skills/live-watch-chat`、`~/.gemini/config/skills/live-watch-chat`）的差異，確認沒有意外覆蓋、平台佔位符未替換或遺漏同步的變更。
6. **執行安裝**
   - 確認測試與差異皆無誤後，再執行 `python build.py --install` 同步更新兩版已安裝目錄。

## 注意事項

- 不要在未先同步回 `live-watch-chat-src/` 的情況下，單獨修補任一已安裝目錄。
- 測試與驗證請使用上述離線自動化測試，不要為了驗證文件或一般改動而實際開播。

## 核對安裝副本

執行 `python build.py --check` 會重新打包並列出與已安裝檔案的差異，有差異時退出碼為 1。安裝後的 `.source.json` 記錄本機來源路徑及安裝時的檔案摘要，不會打入 ZIP。若既有檔案與新版本不同，又缺少基準或已被直接修改，`--install` 會在寫入任一版本前停止。先比對並整合差異，確保兩邊的修改都保留。可用 `python tests/build_test.py` 驗證保護機制。
