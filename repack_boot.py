#!/usr/bin/env python3
"""Repack an Android v0/v1 boot image by replacing kernel (and optionally ramdisk),
preserving the original 1-page header (cmdline, os_version, addresses, etc.)."""
import sys, struct

orig_path = sys.argv[1]
kernel_path = sys.argv[2]
ramdisk_path = sys.argv[3] if len(sys.argv) > 3 else None
out_path = sys.argv[4] if len(sys.argv) > 4 else "boot-new.img"

first = open(orig_path, "rb").read()
assert first[:8] == b"ANDROID!", "not an Android boot image"
page_size = struct.unpack_from("<I", first, 36)[0]
assert page_size in (2048, 4096), f"unexpected page size {page_size}"

if len(first) == page_size:
    # Header-only template mode
    hdr = bytearray(first)
    kernel = open(kernel_path, "rb").read()
    ramdisk = open(ramdisk_path, "rb").read() if ramdisk_path else b""
    second = b""
else:
    orig = first
    kernel_size, kernel_addr, ramdisk_size, ramdisk_addr, second_size, second_addr, tags_addr, _ = struct.unpack_from("<8I", orig, 8)
    kernel = open(kernel_path, "rb").read()
    if ramdisk_path:
        ramdisk = open(ramdisk_path, "rb").read()
    else:
        koff = page_size
        roff = ((koff + kernel_size + page_size - 1) // page_size) * page_size
        ramdisk = orig[roff:roff + ramdisk_size]
    hdr = bytearray(orig[:page_size])
    koff_end = page_size + ((len(kernel) + page_size - 1) // page_size) * page_size
    second = orig[koff_end + ((len(ramdisk) + page_size - 1) // page_size) * page_size:][:second_size]

struct.pack_into("<I", hdr, 8, len(kernel))
struct.pack_into("<I", hdr, 16, len(ramdisk))

def align(b, a):
    return b + b"\0" * ((-len(b)) % a)

out = bytes(hdr) + align(kernel, page_size) + align(ramdisk, page_size) + second
open(out_path, "wb").write(out)
print(f"wrote {out_path}: size={len(out)} kernel={len(kernel)} ramdisk={len(ramdisk)} page={page_size}")
