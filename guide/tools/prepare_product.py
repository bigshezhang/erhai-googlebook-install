#!/usr/bin/env python3
"""用公开的 R2 恢复盘和固定版上游工具，在电脑上重建增量所需的 Product。"""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

from prepare_images import check_file


def archive_entry(archive, name, data):
    archive.writestr(zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0)), data)


def checker(args, tmp):
    """按 native-test-2 的 build_checker.py 把两个公开 Java 类编为一个 dex。"""
    classes = tmp / "classes"
    dex = tmp / "dex"
    classes.mkdir()
    dex.mkdir()
    source = args.legacy / "native_install/manager"
    subprocess.run(["javac", "--release", "8", "-classpath", args.android_jar, "-d", classes,
                    source / "ManagerDecision.java", source / "SukiSUManagerCheck.java"], check=True)
    with zipfile.ZipFile(tmp / "classes.jar", "x") as jar:
        for file in sorted(classes.glob("*.class")):
            archive_entry(jar, file.name, file.read_bytes())
    subprocess.run(["java", "-cp", args.d8, "com.android.tools.r8.D8", "--min-api", "29",
                    "--output", dex, tmp / "classes.jar"], check=True)
    result = tmp / "checker.jar"
    with zipfile.ZipFile(result, "x") as jar:
        archive_entry(jar, "classes.dex", (dex / "classes.dex").read_bytes())
    check_file(result, CHECKER)
    return result


CHECKER = "4758405679d172ab7d530a18aa4f1c68a7204ec035724848122bc7d1270ac822"


def image(args, tmp):
    sys.path.insert(0, str(args.upstream.resolve()))
    from android_disk import extract, inventory as disk_inventory
    from bootanimation_geometry import fix_geometry
    from build_native_userspace import additions_and_changes, native_properties
    from erofs_overlay import apply, content
    from erofs_sanitize import inventory, rewrite
    from maintenance_workspace import init_linux
    from port_changes import replace_property

    check_file(args.manager, "c7f69280cf468e8415c585ff31f963d0147386831217a1e89b822afddc5f40ed")
    check_file(args.checker, CHECKER)
    check_file(args.recovery, "65e29058bfab7caa7061b11d432bed9e81ee3bd7af560d924a3b1746e38efef2")
    work = init_linux(tmp, args.upstream.resolve())
    donor = work / "donor.img"
    with zipfile.ZipFile(args.recovery) as bundle:
        member = bundle.getinfo("android-desktop_signed_recovery_image.bin")
        with bundle.open(member) as disk:
            partitions = disk_inventory(disk, member.file_size)
            extract(disk, partitions["logical"]["product_a"]["ranges"], donor)
    check_file(donor, "831ccc5a8cca7d902f47d7ac8000b820e038ab6c8ddad8b538e79f8018134394")

    prop = content(donor, "/etc/build.prop")
    for key, old, new in [
        ("ro.product.product.brand", "Dell", "OnePlus"),
        ("ro.product.product.device", "mica", "OP6190L1"),
        ("ro.product.product.manufacturer", "Dell", "OnePlus"),
        ("ro.product.product.model", "XPS Googlebook", "OnePlus Pad 3 Googlebook Test"),
        ("ro.product.product.name", "mica", "googlebook_erhai"),
        ("ro.setupwizard.require_network", "any", ""),
    ]:
        prop = replace_property(prop, key, new, expected=old)

    bootstrap = args.legacy / "native_install/install-sukisu-manager.sh"
    paths = inventory(donor)
    # 此 Product 沿用序号 1 的属性。以 native3 OTA 的旧分区摘要检验整张底图。
    files = {
        "/etc/build.prop": native_properties(prop, "product", 1, 1793231861),
        "/media/bootanimation.zip": fix_geometry(content(donor, "/media/bootanimation.zip")),
        "/app/SukiSU/SukiSU.apk": args.manager.read_bytes(),
        "/etc/googlebook/SukiSUManagerCheck.jar": args.checker.read_bytes(),
        "/etc/googlebook/install-sukisu-manager.sh": bootstrap.read_bytes(),
    }
    changes, additions = additions_and_changes(paths, files)
    overlay = work / "overlay.img"
    apply(donor, overlay, changes, work, additions=additions)
    result = work / "product.img"
    rewrite(overlay, result, {"/adb_keys", "/etc/security/adb_keys"}.intersection(paths), work)
    check_file(result, "0aa9d298d39ae416f6b7ab0569b440b080ff9c63d9d79c8db80ea40519d17c6f")
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    steps = cli.add_subparsers(dest="step", required=True)
    build = steps.add_parser("checker", help="编译并校验配套检查器")
    for field in ("legacy", "android_jar", "d8", "output"):
        build.add_argument(field, type=Path)
    product = steps.add_parser("image", help="在 Linux 上还原 Product 底图")
    for field in ("upstream", "legacy", "recovery", "manager", "checker", "output"):
        product.add_argument(field, type=Path)
    args = cli.parse_args()
    output = args.output.absolute()
    if output.exists() or output.is_symlink():
        cli.error("输出路径已存在")
    with tempfile.TemporaryDirectory(dir=output.parent.resolve()) as tmp:
        result = (checker if args.step == "checker" else image)(args, Path(tmp))
        os.link(result, output)
    print(f"校验通过：{output.name}")


if __name__ == "__main__":
    main()
