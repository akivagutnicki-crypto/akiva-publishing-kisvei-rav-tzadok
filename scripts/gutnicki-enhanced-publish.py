#!/usr/bin/env python3
"""Update only the approved Rabbi Akiva Gutnicki audio in the current Pages publication."""
import concurrent.futures
import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import re
import sys
import tarfile
import time
import urllib.request

spec = importlib.util.spec_from_file_location("preserved", Path(__file__).with_name("sefer-studio-release.py"))
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
ROOT = Path(".gutnicki-enhanced-site")
STATE = Path("gutnicki-enhanced-state.json")
NEW = Path("incoming/gutnicki-enhanced/verified.json")
R2 = "https://akiva-publishing-kisvei-rav-tzadok.akivagutnicki.workers.dev/audio-files/"
SPEAKER = "Rabbi Akiva Gutnicki"
AUDIO = "library/audio/"
INDEX = "shiurim-transcripts.json"
EXTRA = "sefer-extra-tracks.json"
CATALOGS = (INDEX, "catalog.json", EXTRA)
GUARDS = ["index.html", "library/index.html", "library/sw.js", AUDIO + "sefer-shiurim.json",
          *(AUDIO + name for name in CATALOGS)]


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def read(path):
    return json.loads(path.read_bytes())


def reference(f):
    return ("" if f["source"] == INDEX else R2) + f["key"]


def inputs():
    files = read(NEW)["files"]
    require(files and isinstance(files, list), "Empty release")
    by_id = {}
    for f in files:
        i = f["id"]
        require(re.fullmatch(r"gutnicki-[a-z0-9-]+", i) and i not in by_id, f"Invalid or duplicate ID: {i}")
        require(f["source"] in CATALOGS, f"Unknown catalog: {i}")
        prefix = "" if f["source"] == INDEX else R2
        require(f["original"] in (prefix + i + ".mp3", prefix + i + ".m4a"), f"Unexpected source: {i}")
        require(re.fullmatch(re.escape(i) + r"-enhanced-v[1-9][0-9]*\.mp3", f["key"]), f"Unexpected target: {i}")
        require(type(f["bytes"]) is int and f["bytes"] > 1_000_000, f"Invalid size: {i}")
        require(re.fullmatch("[0-9a-f]{64}", f["sha256"]), f"Invalid digest: {i}")
        by_id[i] = f
    require(len({f["sha256"] for f in files}) == len(files), "Duplicate recording")
    return by_id


def probe(f, full):
    size = f["bytes"]
    url = R2 + f["key"]
    # Check every byte before publication, and test ordinary playback and seeking after it.
    for pos in (None, size // 2) if full else (0, size // 2):
        for attempt in range(4):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Akiva-Audio-Verification"})
                if pos is not None:
                    req.add_header("Range", f"bytes={pos}-{pos + 1023}")
                with urllib.request.urlopen(req, timeout=60) as response:
                    require(response.headers.get_content_type() == "audio/mpeg", "Not MP3: " + url)
                    if pos is None:
                        require(response.status == 200, "Unexpected response: " + url)
                        body = response.read(size + 1)
                        require(len(body) == size and hashlib.sha256(body).hexdigest() == f["sha256"],
                                "Wrong length or digest: " + url)
                    else:
                        require(response.status == 206 and response.headers.get("Content-Range") ==
                                f"bytes {pos}-{pos + 1023}/{size}", "Wrong seek response: " + url)
                        body = response.read(1025)
                        require(len(body) == 1024, "Truncated range: " + url)
                    if not pos:
                        require(body.startswith(b"ID3") or (body[0] == 255 and body[1] & 224 == 224),
                                "Missing MP3 header: " + url)
                break
            except Exception:
                if attempt == 3:
                    raise
                time.sleep(3 * (attempt + 1))


def check_audio(files, full=False):
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as workers:
        list(workers.map(lambda f: probe(f, full), files.values()))
    print("Verified", len(files), "public audio streams.", flush=True)


def metadata():
    check_audio(inputs(), full=True)
    pub = base.latest_publication()
    base.write_json(STATE, {"publication": pub, "manifest": base.digest(NEW)})
    with open(os.environ["GITHUB_OUTPUT"], "a") as out:
        print(f"run={pub['runId']}", file=out)
        print(f"artifact={pub['artifactId']}", file=out)
    print("Restoring the complete Pages release", pub["runId"], pub["artifactId"])


def live_check(expected):
    def check(name):
        for attempt in range(3):
            try:
                require(base.live_digest(name) == expected[name], "Live content mismatch for " + name)
                return
            except Exception:
                if attempt == 2:
                    raise
                time.sleep(3)
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as workers:
        list(workers.map(check, GUARDS))


def restore(archive):
    state = read(STATE)
    require(not ROOT.exists() and not ROOT.is_symlink(), "Staging directory already exists")
    with tarfile.open(archive, "r:") as bundle:
        members = bundle.getmembers()
        for m in members:
            name = PurePosixPath(m.name)
            require(not name.is_absolute() and ".." not in name.parts and "\\" not in m.name
                    and (m.isdir() or m.isfile()), "Unsafe archive member")
        ROOT.mkdir()
        bundle.extractall(ROOT, members=members, filter="data")
    state["files"] = base.inventory(ROOT)
    live_check(state["files"])
    base.write_json(STATE, state)
    print("Preserved", len(state["files"]), "published files.")


def encode(name, data):
    if name == EXTRA:
        return json.dumps(data, indent=1, ensure_ascii=False).encode()
    return (json.dumps(data, indent=2) + "\n").encode()


def tracks(name, data):
    return data if name == INDEX else data["tracks"]


def apply():
    state = read(STATE)
    require(base.digest(NEW) == state["manifest"], "Release manifest changed")
    files = inputs()
    changed = set()
    selected = set()
    for name in CATALOGS:
        filename = AUDIO + name
        path = ROOT / filename
        before = read(path)
        after = read(path)
        for t in tracks(name, after):
            i = t["id"]
            if i not in files:
                continue
            f = files[i]
            require(i not in selected and name == f["source"], f"Duplicate or misplaced ID: {i}")
            require(t.get("speaker") == SPEAKER and t.get("series") == "Rav Tzadok Shiurim"
                    and t.get("audio") == f["original"], f"Original recording changed: {i}")
            selected.add(i)
            t["audio"] = reference(f)
            if "audioBytes" in t:
                t["audioBytes"] = f["bytes"]
            if "audioSha256" in t:
                require(t["audioSha256"] != f["sha256"], f"Still the original audio: {i}")
                t["audioSha256"] = f["sha256"]
        if before == after:
            continue
        require(encode(name, before) == path.read_bytes(), "Unexpected catalog format: " + name)
        path.write_bytes(encode(name, after))
        # Undo the permitted edits in memory and compare the entire result with the original.
        check = read(path)
        for src, dst in zip(tracks(name, before), tracks(name, check), strict=True):
            i = src["id"]
            if i in files:
                f = files[i]
                for field, value in (("audio", reference(f)), ("audioBytes", f["bytes"]), ("audioSha256", f["sha256"])):
                    if field in src:
                        require(dst[field] == value, f"Incorrect {field}: {i}")
                        dst[field] = src[field]
        require(check == before, "Unapproved catalog changes in " + name)
        changed.add(filename)
    require(selected == files.keys(), "Missing selected recording(s)")
    inventory = base.inventory(ROOT)
    original = state["files"]
    require(inventory.keys() == original.keys() and
            {k for k in inventory if inventory[k] != original[k]} == changed, "Unrelated published files changed")
    state["target"] = {name: inventory[name] for name in GUARDS}
    base.write_json(STATE, state)
    print("Verified", len(selected), "audio replacements. No unrelated changes.")


def guard():
    state = read(STATE)
    require(base.digest(NEW) == state["manifest"], "Release manifest changed")
    require(base.latest_publication()["artifactId"] == state["publication"]["artifactId"],
            "A newer publication must be preserved")
    live_check(state["files"])
    print("The latest complete publication still matches the baseline.")


def published():
    state = read(STATE)
    for attempt in range(16):
        try:
            live_check(state["target"])
            break
        except Exception as e:
            print(f"Live check {attempt + 1}: {e}", flush=True)
            if attempt == 15:
                raise
            time.sleep(15)
    files = inputs()
    check_audio(files)
    for i in files:
        print(base.PUBLIC + "library/#/audio/shiur/" + i)


if __name__ == "__main__":
    if sys.argv[1] == "restore":
        restore(sys.argv[2])
    else:
        {"metadata": metadata, "apply": apply, "guard": guard, "published": published}[sys.argv[1]]()
