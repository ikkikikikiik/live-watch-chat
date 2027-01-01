"""Portable launcher. The native Hyprland launcher remains start.sh."""
import shutil
import subprocess
import sys
from pathlib import Path

scripts = Path(__file__).resolve().parent
options = sys.argv[1:]
command = [sys.executable, str(scripts/'chat.py'), '--browser', *options]
if not any(arg in options for arg in ('-h', '--help')):
    if not shutil.which('{{CLI}}'):
        sys.exit('找不到 {{CLI}}，請先安裝 {{LABEL}} CLI 並登入。')
    result = subprocess.run([sys.executable, str(scripts/'setup.py'), '--browser'])
    if result.returncode:
        sys.exit('Whisper 準備失敗，請檢查 Python、pip 和模型下載。未啟動轉播。')
sys.exit(subprocess.call(command))
