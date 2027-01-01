"""Prepare the local speech model and isolated dependencies once per machine."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import urllib.request

root = Path.home() / '.local/share/live-watch-chat'
root.mkdir(parents=True, exist_ok=True)
missing = [name for name in ('brave','hyprctl','grim','parec','pactl','{{CLI}}','systemd-run','timeout')
           if not shutil.which(name)]
if missing and '--browser' not in sys.argv:
    sys.exit('Missing commands: ' + ', '.join(missing))

packages = root / f'packages-{sys.implementation.cache_tag}'
model = root / 'base'
if not packages.exists() or not model.exists():
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        stage = Path(tmp)
        if not packages.exists():
            subprocess.run([sys.executable, '-m', 'pip', 'install', '--target', str(stage/'packages'),
                            'faster-whisper==1.2.1'], check=True)
            (stage/'packages').rename(packages)
        if not model.exists():
            (stage/'base').mkdir()
            for name in ('model.bin','config.json','tokenizer.json','vocabulary.txt'):
                url = 'https://huggingface.co/Systran/faster-whisper-base/resolve/main/' + name
                with urllib.request.urlopen(url, timeout=90) as response, (stage/'base'/name).open('wb') as out:
                    shutil.copyfileobj(response, out)
            (stage/'base').rename(model)

sys.path.insert(0, str(packages))
from faster_whisper import WhisperModel
WhisperModel(str(model), device='cpu', compute_type='int8', local_files_only=True)
print('Whisper ready')
