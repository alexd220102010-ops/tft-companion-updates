import json
import gzip
import hashlib
import time
import re
import argparse
from pathlib import Path

LIMIT = 40 * 1024 * 1024

def find_entries(node):
    if isinstance(node, dict):
        if "Cluster" in node and "units_string" in node:
            yield node
        else:
            for value in node.values():
                yield from find_entries(value)
    elif isinstance(node, list):
        for value in node:
            yield from find_entries(value)

def build(data):
    for field in (
        "patch", "index", "unitTable",
        "localizedNames", "details", "metadata"
    ):
        if not isinstance(data.get(field), dict):
            raise ValueError("Campo invalido: " + field)

    metadata = data["metadata"]

    if metadata.get("testOnly") is not False:
        raise ValueError("Dados de teste proibidos")

    if metadata.get("schemaVersion") != 1:
        raise ValueError("Schema incompativel")

    patch = data["patch"]["patch"]
    hotfix = data["patch"].get("b_patch_version") or ""
    version = patch + hotfix

    if not re.fullmatch(r"\d+\.\d+[a-z]?", version):
        raise ValueError("Patch invalido")

    if metadata.get("statisticsPatch") != version:
        raise ValueError("Patch divergente")

    now = int(time.time() * 1000)
    generated = metadata["generatedAt"]

    if not now - 172800000 <= generated <= now + 300000:
        raise ValueError("Dados expirados")

    index = data["index"]
    entries = list(find_entries(index))
    ids = [str(e["Cluster"]) for e in entries]
    details = data["details"]

    if not ids or len(ids) != len(set(ids)):
        raise ValueError("Composicoes invalidas")

    if set(ids) != set(details):
        raise ValueError("Catalogo incompleto")

    for cid in ids:
        detail = details[cid]

        if detail["tft_set"] != index["tft_set"]:
            raise ValueError("Set divergente: " + cid)

        if detail["cluster_id"] != index["cluster_id"]:
            raise ValueError("Cluster divergente: " + cid)

        results = detail["results"]

        if str(results["cluster"]) != cid:
            raise ValueError("ID divergente: " + cid)

        placement = results["placements"][0]

        if not 1 <= placement["avg"] <= 8:
            raise ValueError("Media invalida: " + cid)

        if placement["count"] <= 0:
            raise ValueError("Amostra invalida: " + cid)

    raw = json.dumps(
        data, ensure_ascii=False,
        separators=(",", ":"), allow_nan=False
    ).encode("utf-8")

    compressed = gzip.compress(raw, mtime=0)

    if len(raw) > LIMIT or len(compressed) > LIMIT:
        raise ValueError("Limite de tamanho excedido")

    digest = hashlib.sha256(raw).hexdigest().encode("ascii")
    package = digest + b"\n" + compressed

    if gzip.decompress(package[65:]) != raw:
        raise ValueError("Falha de integridade")

    print("Patch:", version)
    print("Composicoes:", len(ids))
    print("Tamanho original:", len(raw))
    print("Tamanho compactado:", len(package))

    return package

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source")
    parser.add_argument("target")
    args = parser.parse_args()

    data = json.loads(Path(args.source).read_text())
    package = build(data)

    target = Path(args.target)
    target.parent.mkdir(parents=True, exist_ok=True)

    temp = target.with_suffix(".tmp")
    temp.write_bytes(package)
    temp.replace(target)

    print("PACOTE DE PRODUCAO GERADO")
