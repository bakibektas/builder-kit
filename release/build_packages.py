# ABOUTME: Builds the kit's release packages, one per system, each with its own private Python.
# ABOUTME: Pins every upstream Python archive by address and SHA-256 and refuses any archive that differs.
"""Build the Builder Kit release packages and their SHA256SUMS.txt.

Each package holds the kit files a user needs and, in `python/`, a Python
for that system, so the kit hub runs without a Python install. Linux has
no package: it uses the system's `python3`.

Run from a kit checkout:

    python release/build_packages.py --out dist [--cache DIR] [--offline]
"""

import argparse
import gzip
import hashlib
import io
import os
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath


ROOT = Path(__file__).resolve().parents[1]

# One row per system. To move to another Python, change this table only:
# take the SHA-256 from python.org's release page and from the SHA256SUMS
# file of the python-build-standalone release.
PYTHON_BUILDS = {
    "windows-x64": {
        "python": "3.15.2",
        "url": "https://www.python.org/ftp/python/3.15.2/python-3.15.2-embed-amd64.zip",
        "sha256": "d012f3aa29cf07436dae8aea1fec0fd195c2612a0b059b1f915ae0afb9ad1f62",
        "format": "zip",
    },
    "macos-arm64": {
        "python": "3.15.2",
        "url": "https://github.com/astral-sh/python-build-standalone/releases/download/20261124/"
               "cpython-3.15.2%2B20261124-aarch64-apple-darwin-install_only_stripped.tar.gz",
        "sha256": "2cc8874f034f7a0deff879530020108ebe6d318f5e8c6689673a866ab5fb7fdc",
        "format": "tar.gz",
    },
    "macos-x64": {
        "python": "3.15.2",
        "url": "https://github.com/astral-sh/python-build-standalone/releases/download/20261124/"
               "cpython-3.15.2%2B20261124-x86_64-apple-darwin-install_only_stripped.tar.gz",
        "sha256": "f076837c5fb804e6f200841c3be3b2050633f7e19ea97934f81fd9727ada6b71",
        "format": "tar.gz",
    },
}

# What a user does not need: development and test files, scratch work, Git
# metadata. Matched against the first part of each path.
EXCLUDED_TOP = {".git", ".github", ".tmp", ".artifacts", "tests", "release"}
EXCLUDED_NAMES = {".gitignore", ".DS_Store", "__pycache__"}
# A package without these cannot install the kit or run the hub.
REQUIRED_FILES = {"README.md", "INSTALL.md", "PROTOCOL.md", "HISTORY.md", "install.py", "tracker/trail.py",
                  "tracker/hub_service.py", "tracker/hub_kit.py", "tracker/templates/hub.html"}

SUMS_NAME = "SHA256SUMS.txt"
CHUNK = 1 << 20
ZIP_EPOCH = 315532800  # 1980-01-01 00:00:00 UTC


class BuildError(Exception):
    """A package cannot be built safely; the message says why."""


def kit_version(source):
    """Return the kit version that tracker/trail.py declares.

    The file is read as text, never imported, so building runs no kit code.

    Raises:
        BuildError: trail.py holds no `VERSION = "..."` line.
    """
    text = (source / "tracker" / "trail.py").read_text(encoding="utf-8")
    match = re.search(r'(?m)^VERSION = "([^"]+)"$', text)
    if not match:
        raise BuildError("tracker/trail.py has no VERSION line")
    return match.group(1)


def is_excluded(rel):
    """Return True for a relative kit path that stays out of the packages."""
    parts = PurePosixPath(rel).parts
    return parts[0] in EXCLUDED_TOP or any(part in EXCLUDED_NAMES for part in parts)


def git_toplevel(source):
    """Return the top folder of the Git work tree holding source, or None without Git."""
    try:
        top = subprocess.run(["git", "-C", str(source), "rev-parse", "--show-toplevel"],
                             capture_output=True, check=True, text=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None
    return Path(top).resolve() if top else None


def kit_files(source):
    """Return the sorted relative paths of the kit files a user needs.

    When source is the top of a Git checkout only tracked files count, so
    untracked notes and ignored output never reach a package. Otherwise the
    folder is walked: a copy inside another repository is not that
    repository's checkout, and its ignored files would list as nothing.

    Raises:
        BuildError: a file every package needs is missing from the list.
    """
    source = Path(source).resolve()
    if git_toplevel(source) == source:
        listed = subprocess.run(["git", "-C", str(source), "ls-files", "-z"], capture_output=True, check=True).stdout
        paths = [p for p in listed.decode("utf-8").split("\0") if p]
    else:
        paths = [p.relative_to(source).as_posix() for p in source.rglob("*") if p.is_file()]
    # A tracked file deleted in the working tree has nothing to pack.
    files = sorted(p for p in paths if not is_excluded(p) and (source / p).is_file())
    missing = sorted(REQUIRED_FILES - set(files))
    if missing:
        raise BuildError("kit files missing from %s: %s" % (source, ", ".join(missing)))
    return files


def sha256_file(path):
    """Return the SHA-256 of a file as lowercase hex."""
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(CHUNK), b""):
            digest.update(block)
    return digest.hexdigest()


def archive_name(url):
    """Return the file name of an upstream archive, with `%2B` read as `+`."""
    return urllib.parse.unquote(url.rsplit("/", 1)[-1])


def fetch(build, cache, offline):
    """Return the local path of a build's archive after checking its SHA-256.

    An archive already in the cache is used as it is; a missing one is
    downloaded into the cache unless offline is set.

    Raises:
        BuildError: the archive is missing offline, or its SHA-256 differs
            from the pinned value. A mismatching download is deleted.
    """
    path = cache / archive_name(build["url"])
    if not path.is_file():
        if offline:
            raise BuildError("missing from the cache (offline): %s" % path)
        partial = path.with_name(path.name + ".part")
        with urllib.request.urlopen(build["url"], timeout=120) as response, open(partial, "wb") as out:
            shutil.copyfileobj(response, out, CHUNK)
        actual = sha256_file(partial)
        if actual != build["sha256"]:
            partial.unlink()
            raise BuildError("SHA-256 mismatch for %s: expected %s, got %s" % (build["url"], build["sha256"], actual))
        partial.replace(path)
    actual = sha256_file(path)
    if actual != build["sha256"]:
        raise BuildError("SHA-256 mismatch for %s: expected %s, got %s" % (path, build["sha256"], actual))
    return path


def safe_member(name):
    """Return a member name as a relative POSIX path, refusing absolute or `..` paths."""
    rel = PurePosixPath(name.replace("\\", "/"))
    if rel.is_absolute() or ".." in rel.parts or not rel.parts:
        raise BuildError("unsafe path in upstream archive: %r" % name)
    return rel


def source_note(build):
    """Return the text of python/SOURCE.txt: which Python this is and where it came from."""
    return ("Python %s\nFrom %s\nSHA-256 %s\n" % (build["python"], build["url"], build["sha256"])).encode("utf-8")


def build_time(source):
    """Return the timestamp written on the kit's files inside the packages.

    It is SOURCE_DATE_EPOCH when set, else the time of the checkout's last
    commit, so two builds of one commit give byte-identical packages and a
    release can be checked by building it again. Without Git it is now.
    """
    if os.environ.get("SOURCE_DATE_EPOCH", "").isdigit():
        stamp = int(os.environ["SOURCE_DATE_EPOCH"])
    elif git_toplevel(source) == Path(source).resolve():
        stamp = int(subprocess.run(["git", "-C", str(source), "log", "-1", "--format=%ct"],
                                   capture_output=True, check=True, text=True).stdout.strip() or time.time())
    else:
        stamp = int(time.time())
    # A zip file cannot record a date before 1980.
    return max(stamp, ZIP_EPOCH)


def zip_info(name, date_time, mode=0o644):
    """Return a deflated zip entry with a fixed date and a regular-file mode."""
    info = zipfile.ZipInfo(name, date_time)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = (stat.S_IFREG | mode) << 16
    return info


def write_zip_package(target, top, source, files, archive, build, mtime):
    """Write a .zip package: the kit files, then the embeddable Python in python/.

    The embeddable's python3XX._pth file is kept as python.org ships it. It
    makes the interpreter ignore PYTHONPATH and PYTHONHOME, so another Python
    on the computer cannot break this one; trail.py adds its own folder to
    the import path itself.

    Raises:
        BuildError: the archive has an unsafe path or no ._pth file.
    """
    stamp = time.gmtime(mtime)[:6]
    with zipfile.ZipFile(archive) as upstream:
        names = [n for n in upstream.namelist() if not n.endswith("/")]
        if not any(re.fullmatch(r"python3\d+\._pth", n) for n in names):
            raise BuildError("no python3XX._pth in %s; check the embeddable layout" % archive.name)
        with zipfile.ZipFile(target, "w") as out:
            for rel in files:
                out.writestr(zip_info("%s/%s" % (top, rel), stamp), (source / rel).read_bytes(), compresslevel=9)
            for name in sorted(names):
                entry = zip_info("%s/python/%s" % (top, safe_member(name)), upstream.getinfo(name).date_time)
                out.writestr(entry, upstream.read(name), compresslevel=9)
            out.writestr(zip_info("%s/python/SOURCE.txt" % top, stamp), source_note(build), compresslevel=9)


def write_tar_package(target, top, source, files, archive, build, mtime):
    """Write a .tar.gz package: the kit files, then python-build-standalone's Python in python/.

    Upstream members keep their modes and symbolic links, so bin/python3
    stays executable when unpacked on a Mac.

    Raises:
        BuildError: the archive has an unsafe path, a link leaving python/,
            or no python/bin/python3.
    """
    # The gzip header otherwise records the build's own time and file name.
    with tarfile.open(archive, "r:gz") as upstream, open(target, "wb") as raw, \
            gzip.GzipFile(filename="", mode="wb", compresslevel=9, fileobj=raw, mtime=mtime) as packed, \
            tarfile.open(fileobj=packed, mode="w", format=tarfile.PAX_FORMAT) as out:
        for rel in files:
            info = tarfile.TarInfo("%s/%s" % (top, rel))
            data = (source / rel).read_bytes()
            info.size, info.mode, info.mtime = len(data), 0o644, mtime
            out.addfile(info, io.BytesIO(data))
        found_python = False
        for member in upstream.getmembers():
            rel = safe_member(member.name)
            if rel.parts[0] != "python":
                raise BuildError("member outside python/ in %s: %r" % (archive.name, member.name))
            if member.issym():
                link = PurePosixPath(member.linkname)
                if link.is_absolute() or _escapes(rel.parent / link):
                    raise BuildError("link leaving python/ in %s: %r" % (archive.name, member.name))
            elif member.islnk():
                # A hard link names another member, which moves under the top folder too.
                target_rel = safe_member(member.linkname)
                if target_rel.parts[0] != "python":
                    raise BuildError("link leaving python/ in %s: %r" % (archive.name, member.name))
                member.linkname = "%s/%s" % (top, target_rel)
            elif not (member.isfile() or member.isdir()):
                raise BuildError("unexpected member type in %s: %r" % (archive.name, member.name))
            found_python = found_python or rel.as_posix() == "python/bin/python3"
            member.name = "%s/%s" % (top, rel)
            out.addfile(member, upstream.extractfile(member) if member.isfile() else None)
        if not found_python:
            raise BuildError("no python/bin/python3 in %s" % archive.name)
        note = source_note(build)
        info = tarfile.TarInfo("%s/python/SOURCE.txt" % top)
        info.size, info.mode, info.mtime = len(note), 0o644, mtime
        out.addfile(info, io.BytesIO(note))


def _escapes(path):
    """Return True when a relative link target climbs above python/."""
    depth = 0
    for part in path.parts:
        depth += -1 if part == ".." else (0 if part == "." else 1)
        if depth < 1:
            return True
    return False


def build_packages(out, cache=None, offline=False, builds=None, source=ROOT, expect_version=None):
    """Build every package in builds and write SHA256SUMS.txt beside them.

    Args:
        out: Folder for the packages; created when missing. Existing
            packages of the same names are replaced.
        cache: Folder holding upstream archives by file name, and where
            downloads are kept. A temporary folder when None.
        offline: Never download; every archive must be in the cache.
        builds: The pin table, PYTHON_BUILDS when None. Tests pass their own.
        source: The kit checkout to pack.
        expect_version: When given, the kit version must equal it, so a
            release tag cannot carry packages of another version.

    Returns:
        A list of (file name, SHA-256) pairs, in the order of SHA256SUMS.txt.

    Raises:
        BuildError: a version mismatch, a missing or mismatching archive,
            or an unsafe upstream archive. No SHA256SUMS.txt is written then.
    """
    builds = PYTHON_BUILDS if builds is None else builds
    source, out = Path(source), Path(out)
    version = kit_version(source)
    if expect_version is not None and expect_version != version:
        raise BuildError("the kit says version %s but the release is %s" % (version, expect_version))
    files = kit_files(source)
    mtime = build_time(source)
    out.mkdir(parents=True, exist_ok=True)
    (out / SUMS_NAME).unlink(missing_ok=True)
    top = "builder-kit-%s" % version
    with tempfile.TemporaryDirectory(prefix="builder-kit-cache-") as scratch:
        cache = Path(cache) if cache else Path(scratch)
        cache.mkdir(parents=True, exist_ok=True)
        archives = {system: fetch(build, cache, offline) for system, build in builds.items()}
        sums = []
        for system, build in builds.items():
            writer = write_zip_package if build["format"] == "zip" else write_tar_package
            target = out / ("%s-%s.%s" % (top, system, build["format"]))
            partial = target.with_name(target.name + ".part")
            writer(partial, top, source, files, archives[system], build, mtime)
            partial.replace(target)
            sums.append((target.name, sha256_file(target)))
    # Two spaces between hash and name: the form `shasum -c` and `sha256sum -c` read.
    (out / SUMS_NAME).write_text("".join("%s  %s\n" % (digest, name) for name, digest in sums), encoding="utf-8", newline="\n")
    return sums


def main(argv=None):
    """Build the packages from the command line; return 0, or 1 when the build is refused."""
    parser = argparse.ArgumentParser(description="Build the Builder Kit release packages with a private Python each.")
    parser.add_argument("--out", required=True, type=Path, help="folder for the packages and SHA256SUMS.txt")
    parser.add_argument("--cache", type=Path, help="folder of upstream Python archives, kept between builds")
    parser.add_argument("--offline", action="store_true", help="never download; take every archive from --cache")
    parser.add_argument("--expect-version", help="refuse to build unless the kit has this version, for example 3.0.0")
    args = parser.parse_args(argv)
    if args.offline and not args.cache:
        parser.error("--offline needs --cache")
    try:
        sums = build_packages(args.out, args.cache, args.offline, expect_version=args.expect_version)
    except BuildError as error:
        print("build refused: %s" % error, file=sys.stderr)
        return 1
    for name, digest in sums:
        print("%s  %s  (%d bytes)" % (digest, name, (args.out / name).stat().st_size))
    return 0


if __name__ == "__main__":
    sys.exit(main())
