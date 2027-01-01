"""Build standalone Codex and Antigravity skills from one source tree."""
from pathlib import Path
import argparse
import hashlib
import json
import zipfile

root = Path(__file__).resolve().parent
targets = {'codex': Path.home()/'.codex/skills', 'agy': Path.home()/'.gemini/config/skills'}


def build(cli, output_dir=None):
    name = 'live-watch-chat'
    out = (output_dir or root.parent) / (name + ('-agy' if cli == 'agy' else '') + '.zip')
    label = 'Codex' if cli == 'codex' else 'Antigravity'
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as archive:
        archive.write(root/'LICENSE', f'{name}/LICENSE')
        for base in [root/'common', root/'variants'/cli]:
            for path in sorted(base.rglob('*')):
                if not path.is_file() or path.is_symlink() or any(x.startswith('.') or x == '__pycache__' for x in path.relative_to(base).parts):
                    continue
                rel = path.relative_to(base)
                data = path.read_text(encoding='utf8').replace('{{CLI}}',cli).replace('{{LABEL}}',label)
                model_default = 'default=provider.DEFAULT_MODEL, ' if cli == 'agy' else ''
                data = data.replace('{{MODEL_DEFAULT}}', model_default)
                if rel.name == 'SKILL.md':
                    data = data.replace('## 加入討論', (root/'discussion.md').read_text(encoding='utf8').strip())
                if rel.suffix == '.py':
                    compile(data, str(rel), 'exec')
                archive.writestr(f'{name}/{rel.as_posix()}', data)
    print(out)
    return out


def digest(data):
    return hashlib.sha256(data).hexdigest()


def sync(packages, install=False):
    # Check both providers before touching either installed copy.
    changes, conflicts, manifests = {}, [], {}
    for cli, package in packages.items():
        marker = targets[cli]/'live-watch-chat'/'.source.json'
        previous = json.loads(marker.read_text(encoding='utf8'))['files'] if marker.exists() else {}
        hashes = {}
        with zipfile.ZipFile(package) as archive:
            for name in archive.namelist():
                data = archive.read(name)
                hashes[name] = digest(data)
                dest = targets[cli]/name
                old = dest.read_bytes() if dest.exists() else None
                if old == data:
                    continue
                changes[dest] = data
                print('差異', dest)
                if old is not None and digest(old) != previous.get(name):
                    conflicts.append(dest)
        manifests[marker] = dict(source=str(root), files=hashes)
    for path in conflicts:
        print('安裝副本有未整合的變更或尚無基準', path)
    if not install:
        return not changes
    if conflicts:
        raise SystemExit('已保留原有安裝副本，請先把以上差異整合回共用原始碼。')
    for path, data in changes.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    for marker, state in manifests.items():
        marker.write_text(json.dumps(state, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    return True


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--install', action='store_true')
    group.add_argument('--check', action='store_true', help='Compare builds to installed files without installing')
    args = parser.parse_args()
    packages = {cli: build(cli) for cli in targets}
    if args.install or args.check:
        if not sync(packages, args.install):
            raise SystemExit(1)
        print('兩版安裝檔案與共用核心一致')
