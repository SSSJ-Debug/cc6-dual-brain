#!/usr/bin/env python3
"""CC6 boot.img v5 (final): adb root/tcp + self-healing guard + manual rescue trigger + always-on dual wake + keepalive.
Usage: python3 patchboot5.py <orig_boot.img> <adb_keys_file> <out_boot.img>
"""
import sys, os, struct, gzip, hashlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from patchboot import parse_cpio_newc, build_cpio_newc

GUARD_SH = r'''#!/system/bin/sh
# CC6 guard v5: keeps root adbd alive on tcp 5555, restores adb keys,
# handles manual rescue requests from the ADB急救 app, and keeps the
# 小猫 (xiao-zhi) client service alive for always-on dual wake.
KEYS=/sbin/cc6_adb_keys.pub
LOG=/data/local/tmp/cc6_guard.log
REQ=/sdcard/.cc6_adb_fix.req
RES=/sdcard/.cc6_adb_fix.result

restore_keys() {
  [ -s "$KEYS" ] || return 0
  mkdir -p /data/misc/adb
  chown system:shell /data/misc/adb 2>/dev/null
  chmod 0771 /data/misc/adb 2>/dev/null
  touch /data/misc/adb/adb_keys
  changed=0
  while read -r k; do
    [ -n "$k" ] || continue
    if ! grep -qF "$k" /data/misc/adb/adb_keys 2>/dev/null; then
      echo "$k" >> /data/misc/adb/adb_keys
      changed=1
    fi
  done < "$KEYS"
  if [ "$changed" = "1" ]; then
    chown root:shell /data/misc/adb/adb_keys 2>/dev/null
    chmod 0640 /data/misc/adb/adb_keys 2>/dev/null
    chcon u:object_r:adb_keys_file:s0 /data/misc/adb /data/misc/adb/adb_keys 2>/dev/null
    echo "$(date) restored adb_keys" >> "$LOG"
  fi
}

adb_listening() {
  grep -q ':15B3 ' /proc/net/tcp6 2>/dev/null || grep -q ':15B3 ' /proc/net/tcp 2>/dev/null
}

set_props() {
  setprop persist.sys.adb.enabled 1
  setprop persist.sys.adb.root 1
  setprop sys.adb.root 1
  setprop service.adb.root 1
  setprop persist.adb.tcp.port 5555
  setprop service.adb.tcp.port 5555
}

set_props
restore_keys

n=0
lf=0
while true; do
  n=$((n + 1))
  set_props
  if [ "$(getprop init.svc.adbd)" != "running" ]; then
    start adbd
    echo "$(date) adbd was $(getprop init.svc.adbd); start issued" >> "$LOG"
  elif ! adb_listening; then
    stop adbd
    sleep 1
    start adbd
    echo "$(date) adbd not listening; restarted" >> "$LOG"
  fi
  if [ $((n % 15)) -eq 0 ]; then
    restore_keys
  fi

  # manual rescue request from ADB急救 app: full adbd restart + key restore
  if [ -f "$REQ" ]; then
    rm -f "$REQ"
    stop adbd
    sleep 1
    start adbd
    sleep 2
    set_props
    restore_keys
    if adb_listening; then
      date > "$RES"
      chmod 666 "$RES"
      echo "$(date) manual rescue: adb ok" >> "$LOG"
    else
      echo "$(date) manual rescue: adb still down" >> "$LOG"
    fi
  fi

  # always-on dual wake: keep 小猫 (xiao-zhi client) service alive in background
  if [ "$(getprop sys.boot_completed)" = "1" ] && ! pidof cn.workbuddy.ldyb5app >/dev/null 2>&1; then
    if [ $((n % 8)) -eq 0 ]; then
      am startservice -n cn.workbuddy.ldyb5app/.Ldyb5ClientService >/dev/null 2>&1
      echo "$(date) keepalive: start xiaomao service" >> "$LOG"
    fi
  fi
  sleep 2
done
'''

PATCH = r'''

# ---- cc6 root patch v5 (adb tcp root + self-healing guard) ----
on early-init
    setprop persist.sys.adb.enabled 1
    setprop sys.adb.root 1
    setprop persist.sys.adb.root 1
    setprop persist.adb.tcp.port 5555
    setprop service.adb.tcp.port 5555
    setprop service.adb.root 1

on boot
    start adbd

service cc6_guard /system/bin/sh /sbin/cc6_guard.sh
    class late_start
    user root
    group root shell system inet sdcard_rw
    seclabel u:r:su:s0
    oneshot
'''


def main():
    orig, keys_file, outp = sys.argv[1], sys.argv[2], sys.argv[3]
    d = open(orig, "rb").read()
    magic, ksize, kaddr, rsize, raddr, ssize, saddr, tags, page = struct.unpack_from("<8sIIIIIIII", d, 0)
    assert magic == b"ANDROID!"
    print("ksize", ksize, "rsize", rsize, "ssize", ssize, "page", page)
    hdr = bytearray(d[:page])
    off = page
    kernel = d[off:off + ksize]; off += (ksize + page - 1) // page * page
    ramdisk = d[off:off + rsize]; off += (rsize + page - 1) // page * page
    second = d[off:off + ssize]

    cpio = gzip.decompress(ramdisk)
    entries = parse_cpio_newc(cpio)
    keys = open(keys_file, "rb").read()

    hit = False
    for e in entries:
        if e["name"] == "init.rc":
            if b"cc6 root patch" in e["data"]:
                raise SystemExit("boot already patched")
            e["data"] = e["data"] + PATCH.encode()
            hit = True
            print("init.rc size ->", len(e["data"]))
    if not hit:
        raise SystemExit("init.rc not found")

    drop = ("sbin/cc6_guard.sh", "sbin/cc6_adbguard.sh", "sbin/cc6_adb_keys.pub")
    entries = [e for e in entries if e["name"] not in drop]
    entries.append(dict(name="sbin/cc6_guard.sh", ino=0, mode=0o100750, uid=0, gid=0,
                        nlink=1, mtime=0, data=GUARD_SH.encode()))
    entries.append(dict(name="sbin/cc6_adb_keys.pub", ino=0, mode=0o100600, uid=0, gid=0,
                        nlink=1, mtime=0, data=keys))

    new_cpio = build_cpio_newc(entries)
    new_rd = gzip.compress(new_cpio, 9, mtime=0)
    new_rsize = len(new_rd)
    print("new ramdisk size", new_rsize, "(old %d)" % rsize)

    struct.pack_into("<I", hdr, 16, new_rsize)
    h = hashlib.sha1()
    h.update(kernel); h.update(struct.pack("<I", ksize))
    h.update(new_rd); h.update(struct.pack("<I", new_rsize))
    h.update(second); h.update(struct.pack("<I", ssize))
    hdr[576:576 + 20] = h.digest()

    def pad(b):
        r = len(b) % page
        return b + b"\0" * ((page - r) % page)

    out = bytes(hdr) + pad(kernel) + pad(new_rd)
    if ssize:
        out += pad(second)
    open(outp, "wb").write(out)
    print("written", outp, len(out))


if __name__ == "__main__":
    main()
