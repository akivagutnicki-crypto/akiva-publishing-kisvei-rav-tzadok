#!/usr/bin/env python3
"""Publish only the enhanced Oelbaum audio URLs on top of the current Pages artifact."""
import concurrent.futures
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
ROOT = Path(".oelbaum-enhanced-site")
STATE = Path("oelbaum-enhanced-state.json")
ORIGINAL = Path("oelbaum-original-catalog.json")
TA = Path("incoming/oelbaum-ta-r2/manifest.json")
NEW = Path("incoming/oelbaum-enhanced/verified.json")
R2 = "https://akiva-publishing-kisvei-rav-tzadok.akivagutnicki.workers.dev/audio-files/"
CAT = "library/audio/catalog.json"
GUARDS = ["index.html", "library/index.html", "library/sw.js", CAT]
SPEAKER = "Rabbi Noach Isaac Oelbaum"


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def read(path):
    return json.loads(path.read_bytes())


def manifest(path, suffix):
    data = read(path)
    rows = data["files"]
    require(data["bucket"] == "akiva-audio" and len(rows) == 30, f"Invalid manifest {path}")
    by_part = {}
    for f in rows:
        i = f["part"]
        require(type(i) is int and 1 <= i <= 30 and i not in by_part, f"Invalid or duplicate part {i}")
        require(f["key"] == f"oelbaum-reb-tzadok-hakohen-part-{i:02d}-{suffix}.mp3", f"Unexpected key, part {i}")
        require(type(f["bytes"]) is int and f["bytes"] > 1_000_000, f"Unexpected file size, part {i}")
        require(re.fullmatch("[0-9a-f]{64}", f["sha256"]), f"Missing digest, part {i}")
        by_part[i] = f
    require(len({f["sha256"] for f in rows}) == 30, f"Duplicate recording in {path}")
    return by_part


def inputs():
    old, new = manifest(TA, "ta"), manifest(NEW, "enhanced-v1")
    for i, f in new.items():
        duration = {2: "64:05", 5: "61:44"}.get(i, old[i]["duration"])
        require(f["duration"] == duration, f"Incorrect duration for part {i}")
        mins, secs = map(int, duration.split(":"))
        require(abs(f["samples"] / 44100 - (mins * 60 + secs)) < 1.1, f"Unexpected runtime for {i}")
        require(-18.4 < f["loudness"] < -15.1 and f["peak"] < -0.5, f"Failed metering for {i}")
        require(f["sha256"] != old[i]["sha256"], f"Original file resubmitted for part {i}")
    return old, new


def probe(f):
    # Test ordinary playback and seeking through the public Worker, using its normal cache key.
    size = f["bytes"]
    for pos in (0, size // 2):
        for attempt in range(4):
            try:
                end = pos + 1023
                req = urllib.request.Request(R2 + f["key"], headers={
                    "Range": f"bytes={pos}-{end}", "User-Agent": "Akiva-Audio-Verification"})
                with urllib.request.urlopen(req, timeout=30) as response:
                    require(response.status == 206 and
                            response.headers.get("Content-Range") == f"bytes {pos}-{end}/{size}",
                            "Invalid range/length for " + f["key"])
                    require(response.headers.get_content_type() == "audio/mpeg", "Expected audio/mpeg")
                    chunk = response.read(1025)
                    require(len(chunk) == 1024, "Truncated audio response")
                    if pos == 0:
                        require(chunk.startswith(b"ID3") or (chunk[0] == 255 and chunk[1] & 224 == 224),
                                "Missing MP3 header for " + f["key"])
                break
            except Exception:
                if attempt == 3:
                    raise
                time.sleep(3 * (attempt + 1))


def check_audio(new):
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as workers:
        list(workers.map(probe, new.values()))
    print("Verified the header, seek response and full size of every enhanced MP3.", flush=True)


def metadata():
    _, new = inputs()
    check_audio(new)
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


def track_map(cat, files):
    tracks = {}
    for i, f in files.items():
        url = R2 + f["key"]
        matches = [t for t in cat["tracks"] if t.get("audio") == url]
        require(len(matches) == 1, f"Expected exactly one catalog entry for part {i}")
        t = matches[0]
        require(t["speaker"] == SPEAKER and t["title"].startswith(f"{i}. ") and
                t["duration"] == f["duration"], f"Unexpected speaker, title or duration for part {i}")
        tracks[i] = t
    ids = [t["id"] for t in tracks.values()]
    require(len(set(ids)) == 30 and sum(t["id"] in ids for t in cat["tracks"]) == 30,
            "Duplicate track IDs")
    return tracks


def replace_audio(t, f):
    t.update(audio=R2 + f["key"], duration=f["duration"], audioBytes=f["bytes"], audioSha256=f["sha256"])


def apply():
    old, new = inputs()
    path = ROOT / CAT
    raw = path.read_bytes()
    ORIGINAL.write_bytes(raw)
    cat = json.loads(raw)
    require((json.dumps(cat, indent=2) + "\n").encode() == raw, "Catalog formatting has changed")
    for i, track in track_map(cat, old).items():
        replace_audio(track, new[i])
    path.write_bytes((json.dumps(cat, indent=2) + "\n").encode())
    verify()


def verify():
    state = read(STATE)
    after = base.inventory(ROOT)
    before = state["files"]
    require(before.keys() == after.keys() and {k for k in after if after[k] != before[k]} == {CAT},
            "A file outside the audio catalog changed or the catalog was not updated")
    require(base.digest(ORIGINAL) == before[CAT], "Original catalog does not match baseline")
    old, new = inputs()
    expected, actual = read(ORIGINAL), read(ROOT / CAT)
    tracks, updated = track_map(expected, old), track_map(actual, new)
    for i, t in tracks.items():
        require(t["id"] == updated[i]["id"], f"Changed ID for part {i}")
        replace_audio(t, new[i])
    require(expected == actual, "Catalog has changes beyond these 30 recordings")
    state["target"] = {name: after[name] for name in GUARDS}
    base.write_json(STATE, state)
    print("Only audio URLs, file sizes, hashes and the timing of two recovered endings changed.")


def guard():
    state = read(STATE)
    require(base.digest(NEW) == state["manifest"], "Manifest changed")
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
    _, new = inputs()
    check_audio(new)
    tracks = track_map(read(ROOT / CAT), new)
    print("Live catalog and all 30 recordings verified.")
    for i in sorted(tracks):
        print(i, base.PUBLIC + "library/#/audio/shiur/" + tracks[i]["id"])
    print("Series:", tracks[1].get("series"))


if __name__ == "__main__":
    if sys.argv[1] == "restore":
        restore(sys.argv[2])
    else:
        {"metadata": metadata, "apply": apply, "verify": verify,
         "guard": guard, "published": published}[sys.argv[1]]()
