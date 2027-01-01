"""Verify a locally edited installation blocks both writes."""
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build

with TemporaryDirectory() as tmp:
    root = Path(tmp)
    build.targets = {cli: root/cli for cli in build.targets}
    packages = {cli: root/(cli+'.zip') for cli in build.targets}
    rel = 'live-watch-chat/scripts/chat.py'
    def package(version):
        for path in packages.values():
            with ZipFile(path, 'w') as z:
                z.writestr(rel, version)
    package('first')
    assert build.sync(packages, True)
    assert build.sync(packages)
    guest = root/'agy'/rel
    guest.write_text('local')
    package('updated')
    try:
        build.sync(packages, True)
    except SystemExit:
        pass
    else:
        raise AssertionError('edited copy was overwritten')
    assert guest.read_text() == 'local'
    assert (root/'codex'/rel).read_text() == 'first'
    guest.write_text('first')
    assert build.sync(packages, True)
    assert build.sync(packages)
print('Build guard PASS')
