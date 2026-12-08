import json
import gzip
import hashlib
import time
from pathlib import Path

source = Path("tests/valid-synthetic.json")
target = Path("tests/synthetic.package")

data = json.loads(source.read_text())
assert data["metadata"]["testOnly"] is True
data["metadata"]["generatedAt"] = int(time.time() * 1000)

raw = json.dumps(data, ensure_ascii=False,
                 separators=(",", ":")).encode("utf-8")

digest = hashlib.sha256(raw).hexdigest().encode("ascii")
package = digest + b"\n" + gzip.compress(raw, mtime=0)

limit = 40 * 1024 * 1024

assert len(raw) <= limit
assert 66 <= len(package) <= limit + 65
assert package[64] == 10

decoded = gzip.decompress(package[65:])
assert decoded == raw
assert hashlib.sha256(decoded).hexdigest().encode() == package[:64]

temporary = target.with_suffix(".tmp")
temporary.write_bytes(package)
temporary.replace(target)

print("Formato: OK")
print("GZIP: OK")
print("SHA-256: OK")
print("Dados sinteticos: OK")
print("Tamanho original:", len(raw), "bytes")
print("Tamanho compactado:", len(package), "bytes")
print("PACOTE VALIDADO")
