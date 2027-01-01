---
name: live-watch-chat
description: 在 Windows、macOS、Linux 等桌面環境為正在播放的影片或直播建立、恢復或停止繁中模擬實況聊天室（由 Antigravity 生成留言）。適用「開個實況聊天室」「陪我看這部片」「影片左邊、聊天室右邊」「恢復播放器全螢幕和聊天室」等要求。單次翻譯或一般聊天不需要啟動。
---

# 實況聊天室（Antigravity 版）

用繁體中文模擬一群一起看影片的觀眾。跟著當前內容自然討論，避免劇透、逐句翻譯與重複描述。沒有話題時留白。保留彩色暱稱、直式捲動和頂部驅動模型標示。

本技能由 Antigravity CLI（`agy`）負責生成留言，與 Codex 版獨立運作，共用 `~/.local/share/live-watch-chat` 的本機 Whisper 模型。

## 加入討論

開播後可在聊天室底部輸入最多 300 字，按 Enter 或「聊天」發言，Shift+Enter 換行。中文輸入法選字時按 Enter 不會送出。自己的留言會以「你」標示，只出現在本機模擬聊天室。留言會連同近期討論、可用的節目截圖及辨識稿送給 Antigravity，優先讓一至三位模擬觀眾接話。若已有一輪生成進行中，會等該輪結束。

## 選擇啟動方式

只有使用者要求開播時才啟動。先確認是否已有同場轉播。告知會持續用 Antigravity 額度處理節目截圖、本機 Whisper 辨識稿與送出的留言。**畫面和節目音軌缺一不可**，禁止退回純畫面模式或以麥克風代替。兩種方式都需要 Python 3、pip、已登入的 Antigravity CLI 及可安裝 faster-whisper 的環境。首次使用需連網下載相依套件及 Whisper base，儲存在使用者家目錄的 `.local/share/live-watch-chat`。

- 若是 Hyprland 且 Brave、grim、parec、pactl、systemd 使用者服務可用，優先走下方原生流程。
- 其他桌面使用瀏覽器模式。所有命令在本技能目錄執行，依環境將 `python` 換成 `python3` 或 Windows 的 `py -3`。限本機桌面，不能保證行動裝置或無桌面主機可用。

## 瀏覽器模式

```sh
python scripts/start.py --program "節目名稱" --minutes 120
```

1. 將名稱與時長換成實際值。以可持續執行的背景程序或獨立終端機啟動，保留程序與輸出以供驗證。加 `--check` 只準備相依套件、檢查 agy 登入和 Whisper 模型，不驗證實際畫面或音軌。
2. 使用同一個支援分頁音訊分享的桌面瀏覽器開啟節目和聊天室，建議 Chrome 或 Edge。若預設瀏覽器不合適，將終端機顯示的本機網址貼到播放節目的瀏覽器。不要把網址傳給別人。將聊天室分離成獨立視窗，以系統視窗排列功能放在影片右側，約占 23%。
3. 請使用者親自按「分享節目分頁」，選擇正確的節目分頁並勾選「分享分頁音訊」。必要時允許系統的螢幕與音訊錄製權限。避免分享整個桌面。若沒有音軌選項，改用支援的瀏覽器和分頁來源，無法同時取得影音就停止，說明限制。
4. 每約 6 至 9 秒傳一組截圖及音訊到本機。確認介面顯示「正在分享影音」，檢查終端機音量、辨識字數和留言。節目有聲時若音量持續為零，停止並重新確認來源。音軌中斷或解碼失敗時暫停，重新分享後才接話。保護內容若顯示黑畫面就停止。
5. 按「停止轉播」或在啟動終端機按 Ctrl+C 結束。停止瀏覽器分享或關閉分享中的頁面也會嘗試結束轉播，確認程序已退出。瀏覽器模式不用 systemctl、hyprctl 或 grim。

## 指定聊天室模型

兩種模式預設均使用 `gemini-helium-low` 搭配 `--effort low`。如需改用其他模型，可在啟動命令加入 `--model <模型名稱> --effort <強度>`（例如 `--model gemini-4-neon-low --effort low`），以 `agy models` 顯示的模型名稱為準。所有模擬觀眾和接話回覆共用設定。切換模型需重新啟動並確認影音來源，原聊天室紀錄會清空。

## Hyprland 原生啟動

1. 先看 `systemctl --user is-active live-watch-chat-agy.service`（同時確認沒有殘留的 `live-watch-chat.service` 或 `kohaku-live.service`）。已有同場轉播就沿用，排版問題直接調整。只有使用者要求開播時才啟動。告知會持續使用 Antigravity（`agy`）額度處理節目截圖及本機 Whisper 辨識稿。
2. 確認 `agy` 已登入（可用 `agy models` 檢查；若尚未登入，請使用者先在終端機執行一次 `agy` 完成登入）。
3. 用 `hyprctl clients -j`、`hyprctl monitors -j` 定位使用者指定且可見的 Brave 節目視窗，記下 address、完整 title、workspace.id、monitor、at、size、fullscreenClient。用 `pactl -f json list sink-inputs` 取實際播放的 Brave 音軌 index，排除 corked。若多個來源無法區分，先釐清。關閉、暫停或切換分頁後音軌可能改號。依當下資料選擇，避免沿用上次的 ID。
4. 在本技能目錄（`~/.gemini/config/skills/live-watch-chat`）以桌面權限執行下列命令。參數用實際資料安全引號包住。預設 120 分鐘，已知結束時間時依剩餘時間設定，跨午夜也用分鐘數。腳本首次自動準備模型，之後共用 `~/.local/share/live-watch-chat`。可選 `--model` 指定模型（預設 `gemini-helium-low`）與 `--effort`（預設 `low`）。

```bash
bash scripts/start.sh --window "$player_address" --title "$player_title" --stream "$stream_index" --program "$program" --minutes "$minutes"
```

只檢查訊號可用 `python scripts/chat.py --check` 加上相同參數。若播放器視窗被遮擋，先排除遮擋。播放器要在使用者想看的分頁，並確認所選聲音來自該節目。

## Hyprland 同螢幕排版

等新視窗「實況聊天室 ｜ Antigravity」出現，從 clients 重新取得地址。只操作這兩個視窗。使用原本播放螢幕，預設影片左 77%、聊天室右 23%。在 1920 像素寬的螢幕上約為 1480 和 440。工作區還有其他視窗時，先找空白工作區安置這對視窗，保留其他視窗。

- 先讓網頁影片本身進入全螢幕，已經是 fullscreenClient=2 時跳過。把播放器設定成 **internal=0、client=2**，避免網頁工具列回來。若切換畫面後跑掉，重套這個設定。
- 以下是 Hyprland 0.57.2 測試過的 Lua dispatch 語法，請先確認版本相容。替換 PLAYER、CHAT、WS 和 DX。視需要執行，避免已在同一工作區時重移。檢查左右順序，若反向就先用桌面的交換視窗操作調整。等動畫完成再根據當前寬度計算 DX（目標寬減現寬）。

```bash
hyprctl dispatch 'hl.dsp.window.fullscreen_state({window="address:PLAYER",internal=0,client=2})'
hyprctl dispatch 'hl.dsp.window.fullscreen({window="address:CHAT",mode="fullscreen",action="unset"})'
hyprctl dispatch 'hl.dsp.window.move({workspace="WS",window="address:CHAT",follow=false})'
hyprctl dispatch 'hl.dsp.window.resize({window="address:PLAYER",x=DX,y=0,relative=true})'
```

## Hyprland 驗證與停止

查看 `journalctl --user -u live-watch-chat-agy -n 12 -o cat` 的音量、辨識字數與錯誤。用 grim 檢查指定播放螢幕的版面、視窗和新留言。每輪擷取約 6 至 9 秒，另加 Antigravity 回應時間，可能跳過缺少話題的段落。分別說明實際驗證到的畫面和留言。視窗標題或音軌已換時，重新確認節目、停止舊服務並用新參數啟動。正常結束前持續在背景執行。

用聊天室「停止轉播」、直接關閉聊天室視窗，或 `systemctl --user stop live-watch-chat-agy.service` 皆會自動結束轉播與背景服務。關閉播放器、達到時間上限或連續五輪生成失敗也會結束。
