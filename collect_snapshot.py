import json
import argparse
from pathlib import Path
from production_package import find_entries

def collect(base):
    def load(name):
        return json.loads((base / name).read_text())

    patch = load("patch.json")
    index = load("clusterinfo.json")
    names = load("catalog-names.json")

    set_key = index["tft_set"]
    cluster = index["cluster_id"]
    entries = list(find_entries(index))
    ids = [str(e["Cluster"]) for e in entries]

    if not ids or len(ids) != len(set(ids)):
        raise ValueError("Indice invalido")

    details = {}

    for cid in ids:
        detail = load("details/" + cid + ".json")

        if detail["tft_set"] != set_key:
            raise ValueError("Temporada divergente: " + cid)

        if detail["cluster_id"] != cluster:
            raise ValueError("Cluster divergente: " + cid)

        if detail["queue_id"] != 1100:
            raise ValueError("Fila divergente: " + cid)

        if str(detail["results"]["cluster"]) != cid:
            raise ValueError("ID divergente: " + cid)

        details[cid] = detail

    print("Patch:", patch["patch"] +
          (patch.get("b_patch_version") or ""))
    print("Temporada:", set_key)
    print("Cluster:", cluster)
    print("Composicoes validadas:", len(details))
    print("Nomes localizados:", len(names))
    print("Nenhum dado publicado.")

    return patch, index, details, names

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory")
    args = parser.parse_args()
    collect(Path(args.directory))
    print("VALIDACAO LOCAL CONCLUIDA")
