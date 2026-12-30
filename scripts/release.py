"""Package a native, frozen release build; never tag, upload or publish."""
from gzip import GzipFile
from hashlib import sha256
import json
from pathlib import Path
import platform
import re
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory


platforms = {('Darwin', 'arm64'): 'macos-arm64', ('Linux', 'x86_64'): 'linux-x86_64'}
target = platforms.get((platform.system(), platform.machine()))
if not target:
    raise SystemExit('Unsupported release host')
version = re.search(r'^    version: "([0-9a-z.-]+)"$', Path('package.blood').read_text(), re.M)[1]
name = f'markula-{version}-{target}'
files = ['markula', 'markula_net.py', 'README.md', 'CHANGELOG.md',
         'assets/markula.webp', 'assets/markula-benchmarks.webp',
         'LICENSE', 'skills/markula/SKILL.md',
         'THIRD-PARTY-NOTICES.md', 'notices/blood/LICENSE', 'notices/blood/UNICODE-LICENSE.txt',
         'notices/blood/THIRD-PARTY-NOTICES.md', 'fixtures/post.html', 'fixtures/post.md',
         'fixtures/guide.html', 'fixtures/guide.md', 'fixtures/shell.html']


def smoke(directory):
    # Follow the documented symlink installation, from an unrelated cwd.
    exe = directory / 'markula'
    exe.symlink_to(Path(name) / 'markula')
    def run(*args, status=0):
        result = subprocess.run([exe, *args], cwd=directory, capture_output=True, timeout=10)
        if result.returncode != status or (result.stdout if status else result.stderr):
            raise SystemExit(f'Installation check failed: {result}')
        return result.stderr if status else result.stdout

    if run('--version').decode().strip() != f'markula {version}':
        raise SystemExit('Executable and package version disagree')
    note = json.loads(run('--json', f'{name}/fixtures/post.html'))
    if note['markdown'] != (directory / name / 'fixtures/post.md').read_text():
        raise SystemExit('Installed Markdown mismatch')
    test = Path(__file__).resolve().with_name('test-mcp.py')
    subprocess.run([sys.executable, test, '--smoke', '--bin', exe], cwd=directory, check=True, timeout=40)
    # Invalid count is checked by the sibling adapter before any network I/O.
    if b'--max-pages must be' not in run('crawl', 'https://example.org', '--max-pages', '0', status=2):
        raise SystemExit('Installed adapter not found')


dist = Path('build/dist')
dist.mkdir(parents=True, exist_ok=True)
archive = dist / f'{name}.tar.gz'
# Use fixed metadata and an explicit file list. No environment files or snapshots.
with TemporaryDirectory(prefix='markula-install-') as tmp:
    directory = Path(tmp)
    staged = directory / archive.name
    with staged.open('wb') as raw, GzipFile(filename='', fileobj=raw, mode='wb', mtime=0) as gz:
        with tarfile.open(fileobj=gz, mode='w', format=tarfile.USTAR_FORMAT) as tar:
            for path in sorted(files):
                entry = tarfile.TarInfo(f'{name}/{path}')
                entry.mode = 0o755 if path == 'markula' else 0o644
                entry.size = Path(path).stat().st_size
                with open(path, 'rb') as source:
                    tar.addfile(entry, source)
    with tarfile.open(staged) as tar:
        tar.extractall(directory, filter='data')
    smoke(directory)
    archive.write_bytes(staged.read_bytes())

checksum = f'{sha256(archive.read_bytes()).hexdigest()}  {archive.name}\n'
(dist / (archive.name + '.sha256')).write_text(checksum)
print(checksum, end='')
