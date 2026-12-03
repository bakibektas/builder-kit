# ABOUTME: Writes the installer's record of every text an earlier kit release shipped, from the kit's Git history.
# ABOUTME: The installer uses it to tell the kit's old text, which it may update, from text the user wrote.
"""Refresh the EARLIER block at the end of install.py.

Run from a full kit checkout, with its tags and history:

    python release/earlier_releases.py [--check]

For every commit, every kit file the install copies (the global entries, the protocol, the
skills, the project template, the language packs, the role files and the hook files) is
fingerprinted, with the kit version its global entry names. The paragraphs of the global
entries and the protocol are fingerprinted too, outside the preferences block. The role files
and the project template are kept whole as well, compressed, as the common ancestor of a merge.
With --check it only reports whether the block is up to date (exit 1 when not).
"""

import argparse
import base64
import importlib.util
import json
import re
import subprocess
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PREFIXES = ("global/", "PROTOCOL.md", "skills/", "project-template/", "languages/", "roles/", "hooks/")
PARA_FILES = re.compile(r"^(global/[^/]+\.md|PROTOCOL\.md)$")
# Keep these texts whole so updates can merge edits from installs that recorded only fingerprints.
# Keeping every earlier installer text would add more than a megabyte.
WHOLE = ("roles/", "project-template/")
# Fingerprints of texts a release shipped whose commits were later rewritten (to remove personal data), so installs
# of that release are still recognised. Only hashes and versions, never the texts.
SHIPPED = ROOT / "release" / "shipped-texts.json"
BEGIN = "# BEGIN EARLIER RELEASES"
END = "# END EARLIER RELEASES"


def load_installer():
    # Loading install.py must not leave a __pycache__ folder at the kit's top level.
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location("kit_installer", ROOT / "install.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def git(*args, data=None):
    return subprocess.run(["git", "-C", str(ROOT)] + list(args), input=data, capture_output=True, check=True).stdout


def blobs(commit):
    out = []
    for line in git("ls-tree", "-r", commit).decode("utf-8").splitlines():
        meta, path = line.split("\t", 1)
        _mode, kind, blob = meta.split()
        if kind == "blob" and path.startswith(PREFIXES) and "__pycache__" not in path:
            out.append((path, blob))
    return out


def read_blobs(ids):
    """Return {blob id: text} for many blobs in one git call."""
    if not ids:
        return {}
    raw = git("cat-file", "--batch", data=("\n".join(ids) + "\n").encode("ascii"))
    out, pos = {}, 0
    while pos < len(raw):
        nl = raw.index(b"\n", pos)
        header = raw[pos:nl].decode("ascii").split()
        size = int(header[2])
        body = raw[nl + 1:nl + 1 + size]
        out[header[0]] = body.decode("utf-8", "replace")
        pos = nl + 1 + size + 1
    return out


def collect(inst):
    # The released history and the tags only, so a public clone computes the same record: local branches and stashes
    # may hold drafts that were never released.
    commits = git("log", "HEAD", "--tags", "--format=%H").decode("ascii").split()
    seen, version_of = {}, {}
    for c in commits:
        files = blobs(c)
        entry = [b for p, b in files if p == "global/CLAUDE.md"]
        version_of[c] = (entry[0] if entry else None, files)
        for p, b in files:
            seen.setdefault(b, set()).add(p)
    texts = read_blobs(sorted(seen) + sorted({v[0] for v in version_of.values() if v[0]}))
    files, paras, whole = {}, set(), {}
    for c, (entry_blob, listing) in version_of.items():
        m = inst.VERSION_RE.search(texts.get(entry_blob, "") if entry_blob else "")
        ver = m.group(1) if m else "unknown"
        for path, b in listing:
            key = inst.text_sha12(texts[b])
            old = files.get(key)
            if old is None or inst.version_tuple(ver) < inst.version_tuple(old):
                files[key] = ver
            if PARA_FILES.match(path):
                for q in inst.paragraphs(inst.PERSONALIZE_RE.sub("", texts[b])):
                    paras.add(inst.para_sha12(q))
            if path.startswith(WHOLE):
                whole.setdefault(path, set()).add(texts[b])
    packed = json.dumps({p: sorted(t) for p, t in sorted(whole.items())}, separators=(",", ":"), sort_keys=True)
    return {"files": dict(sorted(files.items())), "paras": " ".join(sorted(paras)),
            "texts": base64.b64encode(zlib.compress(packed.encode("utf-8"), 9)).decode("ascii")}


def with_shipped(data, extra):
    """Return the record with the shipped fingerprints of extra added; the earlier version wins for a text in both."""
    if not extra:
        return data
    inst_version = lambda v: tuple(int(x) for x in re.findall(r"\d+", v))
    files = dict(data["files"])
    for key, ver in (extra.get("files") or {}).items():
        if key not in files or inst_version(ver) < inst_version(files[key]):
            files[key] = ver
    paras = sorted(set(data["paras"].split()) | set((extra.get("paras") or "").split()))
    return dict(data, files=dict(sorted(files.items())), paras=" ".join(paras))


def read_shipped():
    try:
        return json.loads(SHIPPED.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def unpacked(data):
    """Return the record with its kept texts unpacked, for comparing two records."""
    out = dict(data)
    out["texts"] = json.loads(zlib.decompress(base64.b64decode(data["texts"]))) if data.get("texts") else {}
    return out


def block(data):
    body = json.dumps(data, separators=(",", ":"), sort_keys=True)
    lines = [body[i:i + 110] for i in range(0, len(body), 110)]
    return ("%s (written by release/earlier_releases.py from the kit's Git history; do not edit by hand)\n"
            "EARLIER = json.loads(\n%s)\n%s" % (BEGIN, "\n".join("    %s" % json.dumps(l) for l in lines), END))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    inst = load_installer()
    data = with_shipped(collect(inst), read_shipped())
    new_block = block(data)
    path = ROOT / "install.py"
    text = path.read_text(encoding="utf-8")
    start, end = text.index(BEGIN), text.index(END) + len(END)
    if args.check:
        # Another zlib build may compress the same texts to other bytes, so the kept texts compare once unpacked.
        same = text[start:end] == new_block or unpacked(inst.EARLIER) == unpacked(data)
        print("up to date" if same else "out of date: run release/earlier_releases.py")
        return 0 if same else 1
    path.write_text(text[:start] + new_block + text[end:], encoding="utf-8", newline="\n")
    print("wrote the EARLIER block: %d bytes" % len(new_block))
    return 0


if __name__ == "__main__":
    sys.exit(main())
