#!/usr/bin/env python3
"""CC6 (MT8167S / AILABS_S4A02) LK Orange-State warning patch.

After `da seccfg unlock`, the MTK LK bootloader shows on the first screen:

    Orange State
    Your device has been unlocked and can't be trusted
    Your device will boot in 5 seconds

and waits 5 seconds.  This patch makes the boot-state dispatcher return 0 for
the unlocked state, so LK skips the warning and the delay, while leaving
seccfg unlocked and `verifiedbootstate=orange` untouched (fastboot / root keep
working).

Tested against the stock lk / lk2 image of firmware
6.1.8-RS-20220413.1612 (both slots share the same image):

    original md5 : b592e97f168b0588a289971e486daea4
    patched  md5 : 84c63bc877d54892a86054a992c78f86

Patch detail (file offset 0x2884, Thumb):
    08 b5 0a 4b 7b 44   push {r3, lr}; ldr r3, ...; add r3, pc   (dispatcher prologue)
 -> 08 b5 00 20 08 bd   push {r3, lr}; movs r0, #0; pop {r3, pc}  (return 0)

Only 4 bytes change (0x2886..0x2889).

Usage:
    python3 patch_lk_orange.py <stock_lk.img> <lk_patched.img>
"""
import hashlib
import sys

SIZE = 393216
OFF = 0x2884
ORIG_BYTES = bytes.fromhex("08b50a4b7b44")
PATCH_BYTES = bytes.fromhex("08b5002008bd")
ORIG_MD5 = "b592e97f168b0588a289971e486daea4"
PATCHED_MD5 = "84c63bc877d54892a86054a992c78f86"


def md5(data: bytes) -> str:
    return hashlib.md5(data).hexdigest()


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    src, dst = sys.argv[1], sys.argv[2]
    data = bytearray(open(src, "rb").read())

    digest = md5(data)
    if digest == PATCHED_MD5:
        print("already patched (md5 %s)" % digest)
        return 0
    if digest != ORIG_MD5:
        print("WARNING: unexpected md5 %s (expected stock %s)" % (digest, ORIG_MD5))
        print("         only the byte pattern at 0x%x is checked." % OFF)
    if len(data) != SIZE:
        print("WARNING: size %d != %d" % (len(data), SIZE))
    if data[OFF:OFF + len(ORIG_BYTES)] != ORIG_BYTES:
        print("ERROR: bytes at 0x%x are %s, expected %s -- refusing to patch"
              % (OFF, data[OFF:OFF + len(ORIG_BYTES)].hex(), ORIG_BYTES.hex()))
        return 1

    data[OFF:OFF + len(PATCH_BYTES)] = PATCH_BYTES
    open(dst, "wb").write(data)
    print("written %s  md5=%s  (stock md5=%s)" % (dst, md5(data), ORIG_MD5))
    return 0


if __name__ == "__main__":
    sys.exit(main())
