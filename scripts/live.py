"""Explicit opt-in only. Run from repository root with openssl on PATH."""
import json
from pathlib import Path
from subprocess import run, check_output
import sys
import tempfile

with tempfile.TemporaryDirectory() as d:
    cert, key = Path(d)/'test.crt', Path(d)/'test.key'
    run(['openssl', 'req', '-new', '-x509', '-nodes', '-days', '1', '-newkey', 'rsa:2048',
         '-subj', '/CN=127.0.0.1', '-addext', 'subjectAltName=IP:127.0.0.1',
         '-out', cert, '-keyout', key], check=True, capture_output=True)
    run([sys.executable, 'scripts/test-pages.py', '--tls', cert, key], check=True)

checks = {
    'rfc': ('Introduction', 'Formal Syntax', 'Security Considerations', 'References', "Authors' Addresses"),
    'go': ('Go 1.22 is released!', 'https://go.dev/dl/', 'Enjoy Go 1.22!'),
    'python': ('Argparse tutorial', '## Conclusion', 'without feeling overwhelmed'),
    'mdn': ('block quotation element', '| Tag omission |', 'See also'),
    'wai': ('Écrire pour', 'Maintenez le contenu clair et concis'),
    'sqlite': ('Situations Where SQLite Works Well', 'Otherwise', 'just works'),
}
for line in Path('bench/sources.txt').read_text().splitlines():
    name, url = line.split()
    if name in checks:
        obj = json.loads(check_output(['./markula', '--json', url], timeout=16))
        assert all(text in obj['markdown'] for text in checks[name]), name
        assert not any(s in obj['markdown'] for s in ('Next article:', 'Learn how to contribute', '¶')), name
        print(name, len(obj['markdown']))
