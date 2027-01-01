"""Exercise the public installer in an isolated home directory."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

script = Path(__file__).resolve().parents[1]/'install.py'
with tempfile.TemporaryDirectory() as temp:
    home = Path(temp)
    env = dict(os.environ, HOME=temp, USERPROFILE=temp, CODEX_HOME=str(home/'custom'))
    def run(*args, ok=True):
        p = subprocess.run([sys.executable, str(script), *args], env=env, capture_output=True)
        assert (p.returncode == 0) == ok, (p.stdout, p.stderr)
    for cli, root in [('codex',home/'custom/skills'), ('agy',home/'.gemini/config/skills')]:
        dest = root/'live-watch-chat'
        run(cli, '--check', ok=False)
        assert not dest.exists()
        run(cli)
        run(cli, '--check')
        assert (dest/'SKILL.md').is_file() and (dest/'LICENSE').is_file()
        if cli == 'codex':
            assert not (home/'.gemini').exists()
        file = dest/'scripts/provider.py'
        file.write_text('local edits')
        run(cli, ok=False)
        assert file.read_text() == 'local edits'
    run('agy', '--skills-dir', str(home/'other'))
    assert (home/'other/live-watch-chat/scripts/start.py').is_file()
print('Isolated installs PASS')
