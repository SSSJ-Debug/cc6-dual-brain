#!/usr/bin/env python3
"""Patch CC6 boot.img ramdisk: enable adb (root) over TCP on 5555.
Usage: python3 patchboot.py <orig_boot.img> <out_boot.img>
"""
import sys, os, struct, gzip, hashlib, io, shutil

def parse_cpio_newc(data):
    entries = []
    i = 0
    while True:
        if data[i:i+6] != b"070701":
            raise ValueError("bad cpio magic at %d" % i)
        hdr = data[i:i+110].decode("ascii")
        f = [int(hdr[6+j*8:6+(j+1)*8], 16) for j in range(13)]
        ino, mode, uid, gid, nlink, mtime, filesize = f[0], f[1], f[2], f[3], f[4], f[5], f[6]
        namesize = f[11]
        name_start = i + 110
        name = data[name_start:name_start+namesize-1].decode("utf-8", "replace")
        data_start = (name_start + namesize + 3) & ~3
        payload = data[data_start:data_start+filesize]
        i = (data_start + filesize + 3) & ~3
        if name == "TRAILER!!!":
            break
        entries.append(dict(name=name, ino=ino, mode=mode, uid=uid, gid=gid,
                            nlink=nlink, mtime=mtime, data=payload))
    return entries

def build_cpio_newc(entries):
    out = io.BytesIO()
    ino = 1
    def emit(name, mode, uid, gid, nlink, mtime, payload, ino):
        nameb = name.encode() + b"\0"
        hdr = b"070701" + b"".join(
            b"%08X" % v for v in (ino, mode, uid, gid, nlink, mtime,
                                  len(payload), 0, 0, 0, 0, len(nameb), 0))
        out.write(hdr)
        out.write(nameb)
        pad = (-(110 + len(nameb))) % 4
        out.write(b"\0" * pad)
        out.write(payload)
        pad = (-len(payload)) % 4
        out.write(b"\0" * pad)
    for e in entries:
        emit(e["name"], e["mode"], e["uid"], e["gid"], e["nlink"], e["mtime"], e["data"], ino)
        ino += 1
    emit("TRAILER!!!", 0, 0, 0, 1, 0, b"", ino)
    return out.getvalue()

PATCH = b"""

# ---- cc6 root patch (adb over tcp, root shell) ----
on early-init
    setprop persist.sys.adb.enabled 1
    setprop sys.adb.root 1
    setprop persist.sys.adb.root 1
    setprop persist.adb.tcp.port 5555
    setprop service.adb.tcp.port 5555
    setprop service.adb.root 1

on boot
    start adbd
"""

def main():
    orig, outp = sys.argv[1], sys.argv[2]
    d = open(orig, "rb").read()
    magic, ksize, kaddr, rsize, raddr, ssize, saddr, tags, page = struct.unpack_from("<8sIIIIIIII", d, 0)
    assert magic == b"ANDROID!"
    print("ksize", ksize, "rsize", rsize, "ssize", ssize, "page", page)
    hdr = bytearray(d[:page])
    off = page
    kernel = d[off:off+ksize]; off += (ksize + page - 1) // page * page
    ramdisk = d[off:off+rsize]; off += (rsize + page - 1) // page * page
    second = d[off:off+ssize]

    # decompress ramdisk
    try:
        cpio = gzip.decompress(ramdisk)
    except Exception as e:
        raise SystemExit("gzip fail: %s" % e)
    entries = parse_cpio_newc(cpio)
    print("cpio entries:", len(entries))

    # patch init.rc
    hit = 0
    for e in entries:
        if e["name"] == "init.rc":
            if b"cc6 root patch" in e["data"]:
                print("already patched")
            else:
                e["data"] = e["data"] + PATCH
                hit = 1
            print("init.rc size ->", len(e["data"]))
    if not hit:
        raise SystemExit("init.rc not found in ramdisk")

    new_cpio = build_cpio_newc(entries)
    new_rd = gzip.compress(new_cpio, 9, mtime=0)
    # pad to page multiple
    new_rsize = len(new_rd)
    print("new ramdisk size", new_rsize, "(old %d)" % rsize)

    # rebuild header
    struct.pack_into("<I", hdr, 16, new_rsize)
    # id = sha1(kernel + ksize + ramdisk + rsize + second + ssize)
    h = hashlib.sha1()
    h.update(kernel); h.update(struct.pack("<I", ksize))
    h.update(new_rd); h.update(struct.pack("<I", new_rsize))
    h.update(second); h.update(struct.pack("<I", ssize))
    hdr[576:576+20] = h.digest()

    out = bytearray()
    out += hdr
    def pad(b):
        r = len(b) % page
        return b + b"\0" * ((page - r) % page)
    out += pad(kernel)
    out += pad(new_rd)
    if ssize:
        out += pad(second)
    open(outp, "wb").write(out)
    print("written", outp, len(out))

if __name__ == "__main__":
    main()
