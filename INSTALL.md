# 給安裝代理的操作指南

使用者要求「學習」或「安裝」本專案時，請在使用者目前的本機帳號下完成下列操作。安裝不包含開播、畫面擷取、錄音或模型生成。若只能操作一次性的遠端沙箱，請明確告知無法裝到使用者桌面。

## 1. 選擇要安裝的版本

- 你是 Codex 時使用 `codex`。預設裝到 `~/.codex/skills/live-watch-chat`，有設定 `CODEX_HOME` 時採用其下的 `skills`。
- 你是 Antigravity 時使用 `agy`。預設裝到 `~/.gemini/config/skills/live-watch-chat`。
- 只有使用者要求時才安裝兩版。其他代理需要其中一個已登入的模型 CLI 和可讀取 SKILL.md 的技能目錄。若無法判斷要用哪個，先詢問。
- 檢查 Git 和 Python 3（建議 3.10 以上）。依環境將下列 `python` 換成 `python3` 或 `py -3`。沒有 Git 也可下載 [原始碼 ZIP](https://github.com/ikkikikikiik/live-watch-chat/archive/refs/heads/main.zip) 解壓到固定目錄。

## 2. 取得原始碼

選擇可長期保留、目前使用者能寫入的目錄。已在本專案內就直接使用，避免重複複製。

```sh
git clone https://github.com/ikkikikikiik/live-watch-chat.git
cd live-watch-chat
```

若已有同名目錄，確認來源和未提交的變更，避免覆寫其他專案。更新既有乾淨的 checkout 可用 `git pull --ff-only`。先檢閱安裝器及建置腳本。不要把 `variants/` 直接複製到技能目錄，內含尚未合併的樣板。

## 3. 安裝並核對

只執行對應的一組。第一行會建置、安裝並核對檔案，第二行可獨立驗證。

**Codex**

```sh
python install.py codex
python install.py codex --check
```

**Antigravity**

```sh
python install.py agy
python install.py agy --check
```

若 PATH 中只有一種支援的 CLI，執行 `python install.py` 也可自動選擇。自訂目錄可在安裝和核對命令同時加入 `--skills-dir <技能父目錄>`。如果偵測到既有檔案有衝突，先比對、保留本機修改。不要刪除現有技能或強制覆寫。

## 4. 確認可用狀態

讀取安裝器印出的目錄裡的 `SKILL.md`。確認所選 CLI、Python 和 pip 可用。回報安裝位置、已驗證的項目及缺少的相依套件，提示使用者重新載入技能或開新工作階段，並提供一句「陪我看現在的影片」作為範例。

安裝器的 `--check` 只核對技能檔案。開播另需已登入的 CLI、支援圖片輸入的模型，以及可安裝 faster-whisper 的 Python 環境。若使用者要求準備執行環境，在**已安裝的技能目錄**執行 `python scripts/start.py --check`，會下載套件和模型但不擷取影音。Codex 版只檢查 CLI 路徑，agy 版也查詢模型清單。實際擷取需等使用者明確要求開播。

原生模式需要 Hyprland、Brave、grim、parec、pactl、timeout 和 systemd 使用者服務。其他桌面可試瀏覽器模式，使用者需親自選擇分享來源及音訊。
