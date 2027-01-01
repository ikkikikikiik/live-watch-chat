"""Install one standalone skill. No network access, capture or model calls."""
import argparse
import os
from pathlib import Path
import shutil
import tempfile

import build


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('agent', choices=build.targets, nargs='?', help='codex or agy')
    parser.add_argument('--check', action='store_true', help='Compare without writing to the skills directory')
    parser.add_argument('--skills-dir', type=Path, help='Override the parent skills directory')
    args = parser.parse_args()
    agent = args.agent
    if not agent:
        available = [cli for cli in build.targets if shutil.which(cli)]
        if len(available) != 1:
            parser.error('請指定目前代理，例如 python install.py codex 或 python install.py agy')
        agent = available[0]
    if args.skills_dir:
        build.targets[agent] = args.skills_dir.expanduser().resolve()
    elif agent == 'codex' and os.environ.get('CODEX_HOME'):
        build.targets[agent] = Path(os.environ['CODEX_HOME']).expanduser().resolve()/'skills'
    dest = build.targets[agent]/'live-watch-chat'
    with tempfile.TemporaryDirectory() as temp:
        packages = {agent: build.build(agent, Path(temp))}
        if not build.sync(packages, install=not args.check) or not build.sync(packages):
            raise SystemExit('安裝檔與來源不一致')
    print(f'{agent} 技能已核對：{dest}')
    if not shutil.which(agent):
        print(f'尚未在 PATH 找到 {agent}，開播前請先安裝並登入。')
    print('未啟動轉播。請重新載入技能或開啟新工作階段。')


if __name__ == '__main__':
    main()
