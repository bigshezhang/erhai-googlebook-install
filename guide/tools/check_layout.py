#!/usr/bin/env python3
"""检查 OPD2413 C.35 原始 super 冷备能否按 native-test-3 A 槽顺序分配。只读。"""

import argparse
import hashlib
import os
from pathlib import Path
import struct
import sys

SECTOR = 512
SUPER = 13_304_619_008
GROUP = 13_300_424_704
# 前列取自 C.35 OTA 的 new_partition_info，my_preload 取已验证布局。
# 后列取自 native-test-3 目标分区清单。顺序与 fastbootd 写入指南一致。
PLAN = {
    "system_ext_a": (879341568, 230633472),
    "vendor_a": (631541760, 328105984),
    "odm_a": (1536503808, 824217600),
    "vendor_dlkm_a": (142594048, 60530688),
    "system_dlkm_a": (12169216, 7507968),
    "my_preload_a": (1327632384, 0),
    "product_a": (8953856, 2150932480),
    "system_a": (980852736, 1112219648),
}


def require(test, message):
    if not test:
        raise ValueError(message)


def size(extents):
    return sum(end - start for start, end in extents)


def checksum(data, offset):
    zeroed = data[:offset] + bytes(32) + data[offset + 32:]
    return hashlib.sha256(zeroed).digest() == data[offset:offset + 32]


def parse_slot(buf, slot):
    magic, major, minor, head_size = struct.unpack_from("<IHHI", buf)
    require((magic, major, minor, head_size) == (0x414C5030, 10, 1, 128),
            "LP 元数据版本或头部不在已验证范围")
    header = buf[:head_size]
    table_size, = struct.unpack_from("<I", header, 44)
    tables = buf[head_size:head_size + table_size]
    require(len(tables) == table_size and checksum(header, 12)
            and hashlib.sha256(tables).digest() == header[48:80], "LP 表校验失败")

    def rows(descriptor, fmt):
        offset, count, width = struct.unpack_from("<III", header, descriptor)
        end = offset + count * width
        require(width == struct.calcsize(fmt) and end <= len(tables), "LP 表项越界或格式不符")
        return list(struct.iter_unpack(fmt, tables[offset:end]))

    parts = rows(80, "<36s4I")
    extents = rows(92, "<QIQI")
    groups = rows(104, "<36sIQ")
    devices = rows(116, "<QIIQ36sI")
    require(len(devices) == 1, "要求单一 super 块设备")
    first, alignment, offset, disk_size, name, flags = devices[0]
    require(name.rstrip(b"\0") == b"super" and disk_size == SUPER and first == 2048
            and (alignment, offset) == (524288, 81920) and flags == 0, "super 几何与已覆盖范围不符")
    group_name = f"qti_dynamic_partitions_{slot}"
    limits = {name.rstrip(b"\0").decode("ascii"): maximum for name, _, maximum in groups}
    require(all(flags == 0 for _, flags, _ in groups) and len(limits) == len(groups)
            and limits.get(group_name) == GROUP, "动态分区组或限额不符")

    allocation = {}
    members = set()
    used = set()
    for raw_name, attrs, index, count, group_index in parts:
        name = raw_name.rstrip(b"\0").decode("ascii")
        require(name not in allocation and attrs & ~5 == 0 and index + count <= len(extents)
                and group_index < len(groups), "分区属性或索引有误")
        owner = groups[group_index][0].rstrip(b"\0").decode("ascii")
        if owner == group_name:
            members.add(name)
        span = []
        for i in range(index, index + count):
            sectors, kind, start, device = extents[i]
            require(i not in used and kind == device == 0 and sectors > 0
                    and sectors % 8 == start % 8 == 0 and first <= start
                    and start + sectors <= SUPER // SECTOR, "非线性、重复或越界的物理区段")
            used.add(i)
            span.append((start, start + sectors))
        allocation[name] = span
    ordered = sorted(region for span in allocation.values() for region in span)
    require(len(used) == len(extents)
            and all(left[1] <= right[0] for left, right in zip(ordered, ordered[1:])),
            "同一份 LP 表存在未归属或重叠区段")
    return allocation, members


def free_ranges(allocation):
    occupied = sorted(region for span in allocation.values() for region in span)
    cursor = 2048
    for start, end in occupied + [(SUPER // SECTOR, SUPER // SECTOR)]:
        # 按较保守的 1 MiB 向上对齐。忽略 liblp 可复用的尾部碎片。
        aligned = (cursor + 2047) // 2048 * 2048
        if start > aligned:
            yield aligned, start
        cursor = end


def simulate(allocation, members):
    for name, (old, target) in PLAN.items():
        require(name in members and size(allocation[name]) * SECTOR == old,
                f"{name} 的 C.35 起始容量或分组不匹配")
    for name, (old, target) in PLAN.items():
        span = allocation[name]
        if target == 0:
            del allocation[name]
            continue
        if target < old:
            keep = target // SECTOR
            new_span = []
            for start, end in span:
                take = min(keep, end - start)
                if take:
                    new_span.append((start, start + take))
                    keep -= take
            allocation[name] = new_span
            continue
        growing = (target - old) // SECTOR
        group_sectors = sum(size(allocation[p]) for p in members if p in allocation)
        require((group_sectors + growing) * SECTOR <= GROUP, f"{name} 超出 A 槽组限额")
        for start, end in list(free_ranges(allocation)):
            take = min(growing, end - start)
            span.append((start, start + take))
            growing -= take
            if not growing:
                break
        require(growing == 0, f"保留其他分配后 {name} 无足够对齐空间")
    return sum(end - start for start, end in free_ranges(allocation)) * SECTOR


def inspect(image):
    require(os.fstat(image.fileno()).st_size == SUPER, "请输入完整、未压缩且未稀疏编码的 C.35 super 镜像")
    image.seek(4096)
    geo = image.read(4096)[:52]
    backup = image.read(4096)[:52]
    magic, length, _, maximum, slots, block = struct.unpack("<II32sIII", geo)
    require(geo == backup and checksum(geo, 8)
            and (magic, length, maximum, slots, block) == (0x616C4467, 52, 65536, 2, 4096),
            "LP 几何或其备用副本不匹配")
    primary = [image.read(maximum) for _ in range(slots)]
    for original in primary:
        spare = image.read(maximum)
        # 未用填充不影响 LP 表；比较已经使用的头部和表。
        length = 128 + struct.unpack_from("<I", original, 44)[0]
        require(length <= maximum and len(spare) == maximum and original[:length] == spare[:length],
                "主用与备用 LP 表不同")
    active, members = parse_slot(primary[0], "a")
    other, _ = parse_slot(primary[1], "b")
    remaining = simulate(active, members)
    other_ranges = [region for span in other.values() for region in span]
    # 最终会写入的七张镜像与 B 表引用区段的交集（两个按槽独立的地址视图）。
    shared = sum(max(0, min(a1, b1) - max(a0, b0))
                 for name in PLAN if name in active for a0, a1 in active[name]
                 for b0, b1 in other_ranges)
    return remaining, shared * SECTOR


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("super_image", type=Path, metavar="super.img")
    args = parser.parse_args()
    try:
        with args.super_image.open("rb") as image:
            remaining, shared = inspect(image)
    except (OSError, ValueError, struct.error) as err:
        sys.exit(f"停止：{err}")
    print(f"离线空间检查通过。按保守对齐模拟余 {remaining / 2**20:.2f} MiB 对齐空间。")
    print(f"模拟写入与 B 表已分配区段重叠约 {shared / 2**20:.2f} MiB。回退使用完整 super 冷备。")
    print("继续前仍须在目标 fastbootd 确认活动 A、快照 none、分区容量和冷备归属。")


if __name__ == "__main__":
    main()
