# live-watch-chat

此目錄是 Codex 和 Antigravity 兩個獨立技能包的共用原始碼，`~/.codex/skills/live-watch-chat` 與 `~/.gemini/config/skills/live-watch-chat` 均為安裝輸出。日後修改一律先改此處（`common/scripts/`、`variants/{codex,agy}/` 或 `discussion.md`），更新對應測試、重新打包並核對差異後再安裝；請勿直接修改已安裝副本，以免下次安裝時覆蓋同名檔案或造成兩版分歧。詳細維護流程見 `AGENTS.md`。

- `common/scripts/` 包含影音擷取、Whisper、聊天室伺服器、互動規則和 UI。編輯 `viewers.json` 即可調整固定觀眾的興趣、語氣與顏色（暱稱為唯一識別，請保持不重複），另可透過 `"random": true` 設定「隨機路人」，每次發言自動抽換不同網友暱稱與顏色。
- `variants/{codex,agy}/scripts/provider.py` 各自處理 CLI 參數、預設模型與推理強度、登入檢查及輸出。各自的啟動腳本與技能說明保留平台差異。
- `discussion.md` 在打包時加入兩版的技能說明。

在此目錄執行 `python build.py`，兩個 ZIP 會出現在上層目錄。測試並核對差異後，再執行 `python build.py --install` 同步更新目前使用者的 `~/.codex/skills/live-watch-chat` 和 `~/.gemini/config/skills/live-watch-chat`。每個 ZIP 均可獨立解壓到對應的 skills 目錄。執行時不需要原始碼目錄。

## 測試

修改行為時請同步更新對應測試。執行 `python tests/session_test.py` 檢查長場次記憶、發言節奏和滾動上限。先打包，再執行 `python tests/integration.py`。需要 ffmpeg 及技能已準備的 Whisper 模型和 Python 套件。測試解壓兩個 ZIP，使用合成影音、本機 Whisper 與模擬 CLI 回覆。前端測試使用 `node tests/ui.cjs`，需要 Playwright 及 Chromium。這些測試均不擷取桌面或實際請求模型生成。

## 對話格式

每輪回傳一個 JSON 物件，`event` 是本段有把握的節目重點，沒有新重點時留空。`comments` 為陣列，最多採用三則留言：固定觀眾同輪不重複，`隨機路人` 同輪最多兩則並由伺服器自動抽換不同路人暱稱與顏色。例如：

```json
{"event":"現場演出開始","control":null,"comments":[{"name":"阿澤","text":"這版把前奏縮短了耶","reply":null},
 {"name":"隨機路人","text":"前奏一下就起雞皮疙瘩","reply":null}]}
```

`reply` 預設為 `null`，僅在回覆較早的舊留言或缺少上下文易誤解時填既有留言的整數 ID。伺服器核對角色並從本機紀錄建立引用摘要。真人每則留言獨立排隊；使用「回覆」（↩）引用特定觀眾留言時，優先由被回覆的觀眾接話（若回覆的是隨機路人，會沿用同一位路人暱稱回應）。無有效影音時不生成。跨場記憶不在此版範圍內。

## 本場記憶與節奏

`common/scripts/session.py` 管理選填的討論方向、記憶檢索、擷取頻率和最近 60 分鐘的呼叫上限。本場事件和聊天摘錄只留在記憶體。每次選取時間軸樣本、近期重點與相符字詞，最多帶入 14 筆，另有最近 18 則聊天室紀錄。模型回覆也相容先前的純陣列格式。

影像取樣間隔為 3 秒，每組 2 或 3 張，依語音字數和縮圖差異調整。佇列只保留最新一組，不使用超過 18 秒的影音啟動生成。處理超過 30 秒的自動留言不再顯示，真人回覆仍可送達。計數以本機發起模型請求的次數為準，不等同服務商帳單。啟動選項見 discussion.md。

## 對話控制

所有發言都走同一個留言端點。一般回覆的 `control` 為 null。模型只在對應真人留言有調整意圖時，回傳含該則整數 `id` 的物件。例如 `{"id":12,"pace":"quiet","topic":"製作過程"}`。可選欄位為 `pace`（auto、quiet、lively）、`pause_seconds`（0 表示恢復，1 至 3600 秒表示暫停）、`topic`（最多 120 字，空字串表示清除）。頻率和暫停不能一起指定。欄位不合法或留言 ID 不符會整組忽略。控制只套用於當前仍有效的影音輪次，不會啟動工具或修改服務。暫停只影響自動發言，真人仍可發言。測試使用模擬模型輸出，不驗證實際模型語意判斷。

## 核對安裝副本

執行 `python build.py --check` 會重新打包並列出與已安裝檔案的差異，有差異時退出碼為 1。安裝後的 `.source.json` 記錄本機來源路徑及安裝時的檔案摘要，不會打入 ZIP。若既有檔案與新版本不同，又缺少基準或已被直接修改，`--install` 會在寫入任一版本前停止。先比對並整合差異，確保兩邊的修改都保留。可用 `python tests/build_test.py` 驗證保護機制。
