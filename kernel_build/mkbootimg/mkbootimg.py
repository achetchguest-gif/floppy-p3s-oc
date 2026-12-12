#!/usr/bin/env python3
import sys, os, struct, gzip, json, argparse

def mkbootimg(output_file, kernel_file, ramdisk_file, second_file, cmdline, base, pagesize, header_version, os_version, os_patch_level):
    # Read kernel
    with open(kernel_file, "rb") as f:
        kernel_data = f.read()
    
    # Read ramdisk
    if ramdisk_file.endswith(".gz"):
        with open(ramdisk_file, "rb") as f:
            ramdisk_data = f.read()
    else:
        # Compress ramdisk
        with open(ramdisk_file, "rb") as f:
            ramdisk_raw = f.read()
        ramdisk_data = gzip.compress(ramdisk_raw)
        with open(ramdisk_file + ".gz", "wb") as f:
            f.write(ramdisk_data)
    
    # Read second if present
    second_data = b""
    if second_file and os.path.exists(second_file):
        with open(second_file, "rb") as f:
            second_data = f.read()
    
    kernel_size = len(kernel_data)
    ramdisk_size = len(ramdisk_data)
    second_size = len(second_data)
    
    # Calculate offsets
    kernel_offset = pagesize
    ramdisk_offset = kernel_offset + ((kernel_size + pagesize - 1) // pagesize) * pagesize
    second_offset = ramdisk_offset + ((ramdisk_size + pagesize - 1) // pagesize) * pagesize
    total_size = second_offset + ((second_size + pagesize - 1) // pagesize) * pagesize
    
    # Build header
    header = b"ANDROID!"
    header += struct.pack("<I", kernel_size)
    header += struct.pack("<I", 0x80008000)  # kernel_addr
    header += struct.pack("<I", ramdisk_size)
    header += struct.pack("<I", 0x81000000)  # ramdisk_addr
    header += struct.pack("<I", second_size)
    header += struct.pack("<I", 0x81100000)  # second_addr
    header += struct.pack("<I", 0x80000100)  # tags_addr
    header += struct.pack("<I", pagesize)
    header += struct.pack("<I", header_version)
    header += struct.pack("<I", os_version)
    header += struct.pack("<I", os_patch_level)
    header += b"\x00" * 16  # reserved
    header += cmdline.encode("ascii")[:512].ljust(512, b"\x00")
    header += b"\x00" * 16  # id
    header += b"\x00" * 1024  # extra
    
    # Pad header to page size
    header = header.ljust(pagesize, b"\x00")
    
    # Write image
    with open(output_file, "wb") as f:
        f.write(header)
        f.write(kernel_data.ljust(((kernel_size + pagesize - 1) // pagesize) * pagesize, b"\x00"))
        f.write(ramdisk_data.ljust(((ramdisk_size + pagesize - 1) // pagesize) * pagesize, b"\x00"))
        if second_size > 0:
            f.write(second_data.ljust(((second_size + pagesize - 1) // pagesize) * pagesize, b"\x00"))
    
    print(f"Created {output_file}")
    print(f"Kernel: {kernel_size}, Ramdisk: {ramdisk_size}, Second: {second_size}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--kernel", required=True)
    parser.add_argument("--ramdisk", required=True)
    parser.add_argument("--second", default="")
    parser.add_argument("--cmdline", default="")
    parser.add_argument("--base", default="0x80000000")
    parser.add_argument("--pagesize", type=int, default=4096)
    parser.add_argument("--header_version", type=int, default=3)
    parser.add_argument("--os_version", type=int, default=0)
    parser.add_argument("--os_patch_level", type=int, default=0)
    parser.add_argument("-o", "--output", required=True)
    args = parser.parse_args()
    
    mkbootimg(args.output, args.kernel, args.ramdisk, args.second, args.cmdline,
              int(args.base, 0), args.pagesize, args.header_version, args.os_version, args.os_patch_level)
