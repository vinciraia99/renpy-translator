"""Controllo settimanale dei componenti esterni, usato da .github/workflows/components.yml.

- Ollama: scarica davvero ogni file indicato in downloads.json, ne verifica l'impronta e lo butta.
  La versione cambia solo se quella attuale non si scarica più o non corrisponde.

python aggiorna.py            scrive downloads.json se serve, e il riassunto in rapporto.md
Codice di uscita: 0 tutto a posto o aggiornato, 1 problema che nessuna versione nuova risolve.
"""
import json
import os
import sys
import tempfile
import urllib.request
from pathlib import Path

import ai

BASE = Path(__file__).resolve().parent
API = "https://api.github.com/repos/{}/releases/latest"


def get(url):
    head = {"User-Agent": "renpy-translator"}
    if url.startswith("https://api.github.com/") and os.environ.get("GITHUB_TOKEN"):
        head["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    with urllib.request.urlopen(urllib.request.Request(url, headers=head), timeout=60) as r:
        return r.read()


def latest(repo):
    """Ultima versione pubblicata: nome e file, con dimensione e impronta dichiarate da GitHub."""
    data = json.loads(get(API.format(repo)))
    files = {}
    for a in data["assets"]:
        kind, _, digest = (a.get("digest") or "").partition(":")
        files[a["name"]] = {"url": a["browser_download_url"], "size": a["size"],
                            "sha256": digest if kind == "sha256" else ""}
    return data["tag_name"], files


def try_download(item, folder):
    """Scarica e verifica un file, poi lo butta. Restituisce il problema, o una stringa vuota."""
    dest = Path(folder) / "prova.bin"
    try:
        ai.download(item["url"], dest, item["size"], item["sha256"], lambda *_: None, lambda: False)
        return ""
    except RuntimeError as e:
        return str(e)
    finally:
        for f in (dest, dest.with_name(dest.name + ".part")):
            f.unlink(missing_ok=True)


def check_ollama(info, folder, report):
    """Restituisce (dati aggiornati, tutto bene)."""
    broken = [f"{s}: {e}" for s in info["files"] if (e := try_download(ai.ollama_file(info, s), folder))]
    if not broken:
        report.append(f"- Ollama {info['version']}: all {len(info['files'])} downloads work, version unchanged.")
        return info, True
    report.append(f"- Ollama {info['version']} can no longer be downloaded correctly:")
    report += [f"  - {b}" for b in broken]
    version, files = latest("ollama/ollama")
    if version == info["version"]:
        report.append("- There is no newer Ollama version: this needs a manual check.")
        return info, False
    new = {**info, "version": version, "files": {}}
    for system, old in info["files"].items():
        asset = files.get(old["file"])
        if not asset or not asset["sha256"]:
            report.append(f"- Ollama {version} has no usable `{old['file']}`: this needs a manual check.")
            return info, False
        new["files"][system] = {"file": old["file"], "size": asset["size"], "sha256": asset["sha256"]}
        if problem := try_download(ai.ollama_file(new, system), folder):
            report.append(f"- Ollama {version} cannot be used either: {problem}")
            return info, False
    report.append(f"- Ollama updated to {version}: all downloads verified.")
    return new, True


def main():
    path = BASE / "downloads.json"
    data, report, good = json.loads(path.read_text("utf-8")), [], True
    with tempfile.TemporaryDirectory(dir=os.environ.get("RUNNER_TEMP")) as folder:
        try:
            data["ollama"], good = check_ollama(data["ollama"], folder, report)
        except Exception as e:
            report.append(f"- ollama: check failed ({type(e).__name__}: {e}).")
            good = False
    path.write_text(json.dumps(data, indent=2) + "\n", "utf-8", newline="\n")
    text = "\n".join(report) + "\n"
    (BASE / "rapporto.md").write_text(text, "utf-8", newline="\n")
    print(text)
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
