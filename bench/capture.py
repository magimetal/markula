"""Capture permitted sources into a private directory outside the checkout."""
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from markula_net import MAX, Links, Session, Stop, normalize, page, HTTPException

out = Path(sys.argv[1]).resolve()
if out.is_relative_to(Path.cwd()):
    sys.exit('Use an external snapshot directory')
out.mkdir(mode=0o700, parents=True, exist_ok=True)
for line in Path('bench/sources.txt').read_text().splitlines():
    key, url = line.split()
    if (out / (key + '.json')).exists():
        continue
    try:
        s = Session(normalize(url), 18, 2*MAX)
        s.start()
        final, headers, data = page(s, normalize(url))
        Links(data, headers)
    except (ValueError, Stop, OSError, HTTPException) as e:
        print(key, 'skipped:', type(e).__name__, flush=True)
        continue
    (out / (key + '.html')).write_bytes(data)
    stamp = datetime.now(timezone.utc).isoformat(timespec='seconds')
    record = dict(id=key, url=url, final=final, utc=stamp, sha256=sha256(data).hexdigest())
    (out / (key + '.json')).write_text(json.dumps(record))
    print(key, len(data), flush=True)
