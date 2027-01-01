#!/usr/bin/env python3
"""Vérifie le registre docs/convergence/liens.json dans des clones des dépôts publics.

    python3 scripts/check_convergence_links.py --root DOSSIER_DES_CLONES

Un lien « identiques » exige deux fichiers égaux octet par octet ; un lien « contient » exige un texte précis.
Le script contrôle que la réutilisation existe aux commits épinglés, pas que les résultats soient justes.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

REGISTER = Path(__file__).resolve().parent.parent / "docs" / "convergence" / "liens.json"


def read(root: Path, repo: dict, path: str) -> bytes | None:
    r = subprocess.run(
        ["git", "-C", str(root / repo["dossier"]), "show", f"{repo['commit']}:{path}"], capture_output=True
    )
    return r.stdout if r.returncode == 0 else None


def failures(root: Path, repos: dict, link: dict) -> list[str]:
    bad = []
    if not link.get("identiques") and not link.get("contient"):
        return ["lien sans contrôle"]
    for (ra, pa), (rb, pb) in link.get("identiques", []):
        a, b = read(root, repos[ra], pa), read(root, repos[rb], pb)
        if a is None or a != b:
            bad.append(f"{ra}:{pa} et {rb}:{pb} diffèrent ou manquent")
    for repo, path, needle in link.get("contient", []):
        data = read(root, repos[repo], path)
        if data is None or needle.encode() not in data:
            bad.append(f"{repo}:{path} ne contient pas « {needle} »")
    return bad


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True)
    root = ap.parse_args().root
    reg = json.loads(REGISTER.read_text(encoding="utf-8"))
    repos = reg["depots"]
    # Témoins négatifs : un faux lien de chaque sorte doit être refusé.
    first = next(link for link in reg["liens"] if link.get("identiques"))
    (a, b), other = first["identiques"][0], first["identiques"][1][1]
    fakes = [{"identiques": [[a, other]]}, {"contient": [[*b, "texte absent 8f1c"]]}, {}]
    if not all(failures(root, repos, fake) for fake in fakes):
        print("ÉCHEC : un témoin négatif est accepté")
        return 1
    status = 0
    for link in reg["liens"]:
        bad = failures(root, repos, link)
        print(f"{link['id']} {link['de']} -> {link['vers']} : {'ok' if not bad else 'ÉCHEC'}")
        for line in bad:
            print(f"   {line}")
            status = 1
    return status


if __name__ == "__main__":
    sys.exit(main())
