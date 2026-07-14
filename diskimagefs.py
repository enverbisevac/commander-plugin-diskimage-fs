#!/usr/bin/env python3
"""Commander filesystem plugin: browse disk images via 7-Zip (protocol v1).

Presents a disk image or foreign filesystem as a read-only filesystem — the
answer to "read a disk the OS can't mount." 7-Zip reads a remarkable range of
filesystem/image formats (ISO 9660, FAT, NTFS, exFAT, ext2/3/4, HFS, VHD/VHDX,
VMDK, WIM, SquashFS, …), so this drives `7zz`/`7z`/`7za` to list and read inside
them without mounting. If 7-Zip isn't installed it returns a clean `{ok:false}`.

URI form:  diskimg://<url-encoded-image-path>/<inner-path>

Methods:
  fs.list {uri}            -> {ok, entries:[{name,is_dir,size,mtime}]}
  fs.read {uri, maxBytes}  -> {ok, data_base64}
"""
import base64
import json
import os
import shutil
import subprocess
import sys
import urllib.parse

SCHEME = "diskimg://"


def out(obj):
    print(json.dumps(obj))
    sys.exit(0)


def fail(msg):
    out({"ok": False, "error": str(msg)})


def sevenzip_bin():
    for name in ("7zz", "7z", "7za"):
        p = shutil.which(name)
        if p:
            return p
    return None


def parse_uri(uri):
    if not uri.startswith(SCHEME):
        fail("not a diskimg uri")
    rest = uri[len(SCHEME):]
    slash = rest.find("/")
    host, inner = (rest, "") if slash < 0 else (rest[:slash], rest[slash + 1:])
    return urllib.parse.unquote(host), inner.strip("/")


def list_members(bin_, image):
    """All members of the image as (name, is_dir, size) via `7z l -slt`."""
    r = subprocess.run([bin_, "l", "-slt", "-y", image],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=600, text=True)
    if r.returncode != 0:
        fail("7z list failed: %s" % (r.stderr.strip()[:200] or r.returncode))
    members = []
    cur = {}
    in_body = False
    for line in r.stdout.splitlines():
        if line.startswith("----------"):
            in_body = True
            continue
        if not in_body:
            continue
        if line == "":
            if "Path" in cur:
                is_dir = cur.get("Folder", "") == "+" or "D" in cur.get("Attributes", "")
                size = int(cur["Size"]) if cur.get("Size", "").isdigit() else 0
                members.append((cur["Path"].replace("\\", "/"), is_dir, size))
            cur = {}
            continue
        if " = " in line:
            k, v = line.split(" = ", 1)
            cur[k.strip()] = v.strip()
    if "Path" in cur:
        is_dir = cur.get("Folder", "") == "+" or "D" in cur.get("Attributes", "")
        size = int(cur["Size"]) if cur.get("Size", "").isdigit() else 0
        members.append((cur["Path"].replace("\\", "/"), is_dir, size))
    return members


def children(members, inner):
    """Immediate children of `inner`, synthesizing implicit parent dirs."""
    prefix = inner + "/" if inner else ""
    seen = {}
    for name, is_dir, size in members:
        n = name.strip("/")
        if not n or not n.startswith(prefix):
            continue
        rest = n[len(prefix):]
        if not rest:
            continue
        first = rest.split("/", 1)[0]
        deeper = "/" in rest
        if first not in seen:
            seen[first] = {"name": first, "is_dir": True if deeper else is_dir,
                           "size": 0 if deeper or is_dir else size, "mtime": 0}
    return sorted(seen.values(), key=lambda e: (not e["is_dir"], e["name"].lower()))


def do_list(bin_, uri):
    image, inner = parse_uri(uri)
    if not os.path.exists(image):
        fail("image not found")
    out({"ok": True, "entries": children(list_members(bin_, image), inner)})


def do_read(bin_, uri, max_bytes):
    image, inner = parse_uri(uri)
    if not inner:
        fail("no file path")
    if not os.path.exists(image):
        fail("image not found")
    # `x -so` writes the extracted entry's bytes to stdout — no temp file needed.
    r = subprocess.run([bin_, "x", "-so", "-y", image, inner],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=600)
    if r.returncode != 0:
        fail("7z read failed: %s" % (r.stderr.decode("utf-8", "replace").strip()[:200] or r.returncode))
    data = r.stdout[:max_bytes]
    out({"ok": True, "data_base64": base64.b64encode(data).decode("ascii")})


def main():
    if len(sys.argv) < 3:
        fail("usage: diskimagefs.py <method> <paramsJson>")
    method = sys.argv[1]
    try:
        params = json.loads(sys.argv[2])
    except (ValueError, IndexError):
        fail("bad params json")
    uri = params.get("uri")
    if not uri:
        fail("no uri")
    bin_ = sevenzip_bin()
    if not bin_:
        fail("7-Zip not installed (need 7zz, 7z, or 7za on PATH)")
    if method == "fs.list":
        do_list(bin_, uri)
    elif method == "fs.read":
        do_read(bin_, uri, int(params.get("maxBytes", 8 * 1024 * 1024)))
    else:
        fail("unknown method: %s" % method)


if __name__ == "__main__":
    main()
