#!/usr/bin/env python3
"""在电脑上还原两份锁定 OTA 的目标镜像。仅接受本文使用的版本。"""
import argparse
import bz2
from contextlib import contextmanager
import hashlib
import io
import lzma
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile

NATIVE_ZIP = "c8b160e87f952d17344a8cad2cbe96c51d16980a95c48637fcc7e9263594663b"
CRDROID_ZIP = "7beba96ab641233a0b9f57d461f5a74590cfe7b3165e3f8e8020e827a1846046"
UPSTREAM = "eefca437513ee03c3ba53229e41ce0c1a9f20e0e"
AVB = {"vbmeta", "vbmeta_system", "vbmeta_vendor"}
BASE = {"boot", "dtbo", "odm", "system_dlkm", "vendor", "vendor_boot", "vendor_dlkm"} | AVB
TRANSPORTED = {"system", "system_ext", "init_boot", "recovery"}


def check_file(path, expected):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(4 << 20), b""):
            digest.update(block)
    if digest.hexdigest() != expected:
        raise ValueError(f"{path.name} 的 SHA-256 不匹配")


# update_metadata.proto 所需的字段均为整数（wire 0）或长度限定字段（wire 2）。
# 解析前先校验整包，下面只处理这两个固定版本的实际操作和字段。
def varint(stream):
    value = 0
    for shift in range(0, 70, 7):
        byte = stream.read(1)
        if not byte:
            raise ValueError("protobuf 字段意外结束")
        value |= (byte[0] & 127) << shift
        if byte[0] < 128:
            return value
    raise ValueError("protobuf 整数超长")


def fields(data):
    stream = io.BytesIO(data)
    result = {}
    while stream.tell() < len(data):
        key = varint(stream)
        wire = key & 7
        if wire == 0:
            value = varint(stream)
        elif wire == 2:
            length = varint(stream)
            value = stream.read(length)
            if len(value) != length:
                raise ValueError("protobuf 长度不匹配")
        elif wire in (1, 5):
            value = stream.read(8 if wire == 1 else 4)
        else:
            raise ValueError(f"不支持的 protobuf wire type {wire}")
        result.setdefault(key >> 3, []).append(value)
    return result


@contextmanager
def payload(archive):
    # 两个固定 ZIP 的 payload.bin 都以 STORE 储存，可直接按 OTA 块偏移读取。
    with zipfile.ZipFile(archive) as z, archive.open("rb") as stream:
        info = z.getinfo("payload.bin")
        if info.compress_type != zipfile.ZIP_STORED:
            raise ValueError("payload.bin 的 ZIP 压缩方式不符")
        stream.seek(info.header_offset)
        header = stream.read(30)
        name_len, extra_len = struct.unpack_from("<HH", header, 26)
        stream.seek(name_len + extra_len, 1)
        magic, version, size, signature = struct.unpack(">4sQQI", stream.read(24))
        if magic != b"CrAU" or version != 2:
            raise ValueError("OTA payload 头不符")
        meta = fields(stream.read(size))
        partitions = {}
        for entry in meta[13]:
            part = fields(entry)
            partitions[part[1][0].decode("ascii")] = part
        yield stream, stream.tell() + signature, meta[3][0], partitions


def spans(op, field, block_size):
    for encoded in op[field]:
        extent = fields(encoded)
        yield extent.get(1, [0])[0] * block_size, extent[2][0] * block_size


def extract(bundle, name, out, source=None):
    stream, start, block_size, partitions = bundle
    part = partitions[name]
    target = fields(part[7][0])
    with out.open("xb") as dest:
        dest.truncate(target[1][0])
        for encoded in part[8]:
            op = fields(encoded)
            kind = op[1][0]
            if kind == 4 and source is not None:  # SOURCE_COPY
                pieces = []
                for offset, size in spans(op, 4, block_size):
                    source.seek(offset)
                    pieces.append(source.read(size))
                data = b"".join(pieces)
            elif kind in (0, 1, 8):  # REPLACE / REPLACE_BZ / REPLACE_XZ
                stream.seek(start + op.get(2, [0])[0])
                data = stream.read(op[3][0])
                if kind == 1:
                    data = bz2.decompress(data)
                elif kind == 8:
                    data = lzma.decompress(data)
            else:
                raise ValueError(f"{name} 使用了未支持的操作 {kind}")
            written = 0
            for offset, size in spans(op, 6, block_size):
                dest.seek(offset)
                dest.write(data[written:written + size])
                written += size
            if written != len(data):
                raise ValueError(f"{name} 的目标 extent 与数据长度不同")
    check_file(out, target[2][0].hex())


def prepare(args):
    if args.output.exists() or args.output.is_symlink():
        raise ValueError("请指定全新的输出目录")
    if subprocess.check_output(["git", "-C", args.upstream, "rev-parse", "HEAD"], text=True).strip() != UPSTREAM:
        raise ValueError("请检出教程指定的上游 commit")
    subprocess.run(["git", "-C", args.upstream, "diff", "--quiet", "HEAD", "--", "native_install"], check=True)
    sys.path.insert(0, str(args.upstream.resolve()))
    from native_install.fstab import patch_vendor_boot

    check_file(args.ota, NATIVE_ZIP)
    check_file(args.crdroid, CRDROID_ZIP)
    with payload(args.ota) as native, payload(args.crdroid) as base:
        targets = native[3]
        if targets.keys() != BASE | TRANSPORTED | {"product"}:
            raise ValueError("native3 的分区清单不符")
        product_source = fields(targets["product"][6][0])
        check_file(args.product, product_source[2][0].hex())
        with tempfile.TemporaryDirectory(prefix=".prepare-", dir=args.output.parent) as directory:
            scratch = Path(directory)
            images = scratch / "images"
            images.mkdir()
            for name in sorted(targets):
                path = images / (name + ".img")
                if name in AVB:
                    extract(base, name, path)
                    with path.open("ab") as image:
                        image.truncate(fields(targets[name][7][0])[1][0])
                elif name == "vendor_boot":
                    stock = scratch / "vendor-boot-base.img"
                    extract(base, name, stock)
                    path.write_bytes(patch_vendor_boot(stock.read_bytes()))
                elif name == "product":
                    with args.product.open("rb") as source:
                        extract(native, name, path, source)
                elif name in BASE:
                    extract(base, name, path)
                else:
                    extract(native, name, path)
                check_file(path, fields(targets[name][7][0])[2][0].hex())
                print(f"通过  {path.name}", flush=True)
            images.rename(args.output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("ota", "crdroid", "product", "upstream", "output"):
        parser.add_argument("--" + name, required=True, type=Path)
    try:
        prepare(parser.parse_args())
    except (OSError, ValueError, subprocess.CalledProcessError, zipfile.BadZipFile) as exc:
        sys.exit(f"备料失败：{exc}")
