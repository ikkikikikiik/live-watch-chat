# Live Watch Chat ｜ AI 實況聊天室

**一個人看紅白也不寂寞（？？？）** 把正在看的影片或直播放在左邊，右邊是一群用台灣繁中聊天的 AI 模擬觀眾，而且燒的是你的 Coding Agent 的扣打。
目前只有用 Google Antigravity 跟 ChatGPT Codex 測過，但 Claude Code 之類的代理應該都能用。

![左側是 YOASOBI 在 NHK 紅白歌合戰的演唱特寫，右側是 Codex 生成的繁中實況聊天室](docs/images/kohaku-yoasobi.png)

<details>
<summary>再看一張櫻花舞台全景與聊天室對話</summary>

![櫻花舞台全景，右側的模擬觀眾接續討論演出](docs/images/kohaku-stage.png)

</details>

兩張截圖都來自實際陪看。左側播放 NHK 在 YouTube 發布的 YOASOBI〈咲き誇れ〉紅白演出片段，右側是 Codex 即時生成的繁中留言。聊天室只在本機開啟，留言不會貼到影音平台。

## 把這段交給代理

複製給能操作**你這台電腦**的 Codex 或 Antigravity（agy），不必自己下載 ZIP 或挑資料夾。

```text
請學會並安裝 https://github.com/ikkikikikiik/live-watch-chat
依照 INSTALL.md 安裝你自己的版本，驗證後告訴我怎麼使用。先不要開播。
```

重新載入技能或開啟新的代理工作階段後，試著說：

> 陪我看現在播放的影片，聊天室放右邊。

想直接執行指令？在原始碼目錄執行 `python install.py codex` 或 `python install.py agy`。安裝器只用 Python 標準函式庫。詳見 [安裝及更新](INSTALL.md)。

## 測試環境

| 桌面環境 | 代理 | 驗證狀態 |
| --- | --- | --- |
| Hyprland | ChatGPT Codex | 實際陪看直播 |
| Hyprland | Google Antigravity | 整合測試通過 |
| Windows | ChatGPT Codex 或 Google Antigravity | 預期可用，尚未實測 |
| macOS | ChatGPT Codex 或 Google Antigravity | 預期可用，尚未實測 |
| 其他 Linux 桌面 | ChatGPT Codex 或 Google Antigravity | 預期可用，尚未實測 |

預期可用的組合採用瀏覽器分享模式，需能同時分享分頁畫面與音訊。

## 使用時

- **不用選片種。** 觀眾跟著影音和本場討論接話。固定班底之外有隨機路人，按 ↩ 可以讓同一個人接著聊。
- **直接說想怎麼聊。** 試試「嗨起來！」、「讓我專心看兩分鐘」或「剛剛那個細節可以多聊聊嗎？」。模型判斷你的意思，設定生效後會在留言下方打勾。
- **畫面與節目音軌都要有。** 瀏覽器模式請選節目分頁並勾選分享音訊。沒有音軌就不生成，不會改用麥克風。受保護內容可能無法擷取。
- **有延遲。** 每組影音約 6 至 9 秒，再加上語音辨識與模型回應。沒有合適話題時可能留白。

## 隱私與用量

首次開播會透過 pip 下載相依套件，並從 Hugging Face 下載 Whisper base。音訊在本機辨識。節目截圖、辨識稿、聊天訊息和本場摘要會交給選定的模型 CLI。真人發言時模型也可能使用網路搜尋。請只分享有權處理的內容，避免擷取私人訊息、密碼或金鑰。

預設每場最多 120 分鐘，每小時呼叫次數不限，會持續消耗模型額度。可以請代理「只陪我看 20 分鐘，每小時最多呼叫 60 次」。暫停聊天仍會擷取影音。要結束請按 **停止轉播**，並確認背景程序已退出。

[安裝指南](INSTALL.md) · [維護與測試](CONTRIBUTING.md) · [MIT 授權](LICENSE)

截圖中的節目影像與標誌歸原權利人所有，不包含在本專案的 MIT 授權內。
