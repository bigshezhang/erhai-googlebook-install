# 国行一加平板 2 Pro 安装 Googlebook OS 单系统

本文把已解锁的国行 OnePlus Pad 2 Pro（OPD2413，开发代号 `erhai`）从原厂 ColorOS C.35 换到 Googlebook OS **native-test-3**。安装保留原厂 GPT 和 A/B 结构，在 A 槽启动 Googlebook；不需要安装 Ubuntu 或 macOS。**这会清空平板全部 Android 用户数据。** 完成标准是能进入桌面、完成首次设置，并在一次普通重启后解锁回到原桌面。

| 项目 | 本教程覆盖的条件与证据 |
| --- | --- |
| 平板 | 国行 OPD2413，16 GB 内存、标称 512 GB。原厂布局、活动 A 槽、Bootloader 已解锁。其他容量、OPD2415、活动 B 槽和其他固件均未由本路径验证。 |
| 起点与目标 | 原厂 ColorOS `OPD2413_16.0.10.600(CN01)`（C.35）→ Googlebook native-test-3。硬件镜像底座固定为 2026-10-25 的 crDroid 13.0，在电脑上取材。 |
| 已在同型设备验证 | 同版 C.35、A 槽写入全部 15 张镜像，格式化 Android 后完成首次设置、Wi-Fi 联网及 USB ADB 连接。一次普通重启后回到 A 槽原有桌面和设置。该设备当时已有额外分区，Android 数据分区已缩小。 |
| 可离线复核 | 15 张目标镜像的发布哈希、原厂与历史安装布局的 `super` 边界、C.35 的分组限额、真实冷备 A/B 分区表的空间演算。原厂 512 GB 样本的 `userdata` 约 460 GiB；电脑上实跑 platform-tools 37.0.1 的 `make_f2fs`，生成的稀疏镜像展开后与原厂两块待格式化分区分别等长。原厂布局上从头安装、以完整容量格式化并重新启动，仍待干净设备实测。 |

**开始前先确认能取得材料。** 这里的旧版指 crDroid 的 2026-10-25 构建。历史首装与本教程的离线复现都用过之前从发布源取得、与发布哈希一致的完整 ZIP。现在原站旧链接已失效，项目仍保留文件名和 SHA-256。请从项目维护者取得授权存档，或使用自己合法保存且哈希一致的原包。若已合法取得 15 张完整 native3 目标镜像，可直接按公开清单逐张核对后跳过重建。材料不齐，可以在电脑准备阶段停下，平板继续使用。取得与分发范围见[材料说明](DISTRIBUTION.md)。上游将这个版本标为实验预览，发布的 ZIP 是增量 OTA。教程只在电脑上重建目标镜像，不能在原厂 Recovery 直接旁加载该 ZIP，也不能套用另一个发布版的升级或刷机指南。上游尚未验证面向任意原厂设备的通用首装和回退。本教程到普通重启验收结束；整个周期保持 Bootloader 解锁，不执行系统 OTA。[上游首装边界](https://github.com/thekozugroup/googlebook-pad3-os/blob/eefca437513ee03c3ba53229e41ce0c1a9f20e0e/native_install/INITIAL_INSTALL.md) · [native-test-3 发布](https://github.com/thekozugroup/googlebook-pad3-os/releases/tag/native-test-3) · [crDroid 版本记录](https://github.com/crdroidandroid/android_vendor_crDroidOTA/blob/41532a66c0e63aa5d82f7cde1dbb442bfbf1fcce/erhai.json)

## 1. 在 ColorOS 确认目标

使用 Ubuntu Linux 电脑和 Bash。准备 Google 官方 Linux 版 platform-tools，保留解压目录中的 `adb`、`fastboot` 和 `make_f2fs` 等文件，把该目录放在 PATH 前面。只用 USB 连接这一台平板，电量充足，电脑在整个操作期间保持供电且不休眠。平板在“关于本机”应显示上述容量、型号和完整系统版本；打开开发者选项、USB 调试，在平板上允许自己的电脑连接。[Android 平台工具](https://developer.android.com/tools/releases/platform-tools) · [erhai 机型与原厂账号准备](https://crdroid.net/erhai/13/install)

在教程仓库根目录打开 Bash。以下步骤中的 `GUIDE` 是教程的绝对路径，`WORK` 是仓库外的私有工作目录。把 `SERIAL` 替换为 `adb devices` 中这台 USB 平板的标记，仅在自己电脑使用。

```bash
set -euo pipefail
umask 077
GUIDE=$(pwd -P)
WORK="$(dirname "$GUIDE")/gb-work"
adb version
fastboot --version
test -x "$(dirname "$(readlink -f "$(command -v fastboot)")")/make_f2fs"
adb devices
serial=SERIAL
prop() { adb -s "$serial" shell getprop "$1" | tr -d '\r'; }
test "$(prop ro.product.model)" = OPD2413
test "$(prop ro.build.version.ota)" = OPD2413_11.C.35_1350_202609120016
test "$(prop ro.boot.slot_suffix)" = _a
case "$(prop ro.build.fingerprint)" in
  OnePlus/OPD2413/OP615EL1:16/*) ;;
  *) echo '原厂机型或 Android 基线不符，停止' >&2; exit 1 ;;
esac
prop ro.product.device
```

`OP615EL1` 是这版原厂 OTA 的设备标识，移植资料用 `erhai`，原厂 fastbootd 还可能报告 `ossi`。以本节确认的型号、固件和同一条 USB 连接辨认设备。若任何命令失败、平板在 B 槽、仍然上锁、正在系统升级或不是原厂分区布局，先停止。不要靠切换活动槽、再次解锁或强制取消快照来满足条件。

## 2. 备齐镜像、个人资料和回退入口

1. 从合法成品核验或按[电脑备料步骤](PREPARE.md)重建，准备 `$WORK/images` 中的 **15 张 native3 镜像**。完成 15 项 SHA-256 核验后再动设备。若重新打开终端，先回教程仓库设置 `GUIDE`、`WORK` 和 `serial`。
2. 将照片、文档、聊天记录、验证码和应用所需的恢复资料导出到电脑，实际打开样本。确认能登录相关账号，在设置中移除已绑定的 Google 账号，并通过设置正常退出已开启查找设备的厂商账号，避免重置后无法通过激活。
3. 进入 `$WORK`，按[冷备与回退](BACKUP.md)第 1–3 节操作。用 USB 临时启动救援环境，在 **本机** 保存并校验完整 `super`、八个 A 槽物理分区、GPT 和实际数据分区容量。选择是否另备两张加密数据镜像。完成后回到 Bootloader。救援系统运行在内存，此处无需为它分区或安装它。
4. 在冷备的 GPT 文本中确认 `super` 后是原厂 `userdata`，其后没有自建系统分区。以后续[布局预检](LAYOUT.md)确认 `super` 内部的 A/B 分配。冷备后直进安装流程；若返回 ColorOS 并更新系统、切过槽或改过分区，需重新确认并备份当前状态。

回到教程仓库根目录，**在一个新的 Bash 中**设置下面的变量，整个安装阶段用这一个终端。依照屏幕和实物再次确认设备标记，替换第二个 `SERIAL`。个人备份和所有提取的二进制都放在仓库外。

```bash
set -euo pipefail
umask 077
GUIDE=$(pwd -P)
WORK="$(dirname "$GUIDE")/gb-work"
IMG="$WORK/images"
STOCK="$WORK/pad-rescue/stock"
serial=SERIAL
test "$(cat "$STOCK/usb-target.txt")" = "$serial"
(cd "$IMG" && sha256sum -c "$GUIDE/native3.SHA256SUMS")
(cd "$STOCK" && sha256sum -c SHA256SUMS)
python3 -B "$GUIDE/tools/check_layout.py" "$STOCK/super.img"
fastboot devices
```

预检只读。看到 15 项镜像全部 OK、冷备校验通过、布局工具退出成功，且 `fastboot devices` 只列出同一台设备，再继续。任一条件不符，平板此时尚可从 Bootloader 普通重启回原系统。

## 3. 核对 Bootloader 和原厂 fastbootd

下面的只读函数用于逐项核对返回值。Android 的 fastboot 将 `getvar` 的结果写到标准错误，因此这里合并读取，并按完整键名匹配。命令返回失败、读不出字段或数值不符，当前 Bash 即停止。每次跨模式重启后，`wait_mode` 会等待同一设备重新枚举并报告目标模式。超时请核实屏幕、线缆和设备标记；只重试对应的只读模式与容量检查。发生写入错误时，按最后一节处理，不要从头重放含写入的代码块。

```bash
fb() { fastboot -s "$serial" "$@"; }
var() {
  local output
  output=$(timeout 8s fastboot -s "$serial" getvar "$1" 2>&1) || { echo "$output" >&2; return 1; }
  awk -v key="$1: " '
    {sub(/\r$/, ""); sub(/^\(bootloader\) /, "")}
    index($0,key)==1 {print substr($0,length(key)+1); n++}
    END {if(n!=1) exit 1}' <<<"$output"
}
expect() {
  local got
  got=$(var "$1") || return 1
  [[ $got == "$2" ]] || { echo "$1 值不符，停止" >&2; return 1; }
}
bytes() {
  local value
  value=$(var "partition-size:$1") || return 1
  [[ $value =~ ^0[xX][0-9a-fA-F]+$|^[0-9]+$ ]] || return 1
  printf '%d\n' "$value"
}
mode() {
  expect current-slot a || return 1
  expect unlocked yes || return 1
  expect is-userspace "$1"
}
wait_mode() {
  local wanted=$1 observed deadline=$((SECONDS + 150))
  while (( SECONDS < deadline )); do
    if observed=$(var is-userspace 2>/dev/null) && [[ $observed == "$wanted" ]]; then
      mode "$wanted" || return 1
      return 0
    fi
    sleep 2
  done
  echo '同一设备未在规定时间进入目标模式，停止' >&2
  return 1
}
physical=(boot init_boot vendor_boot dtbo recovery vbmeta_system vbmeta_vendor vbmeta)
physical_sizes=(100663296 8388608 100663296 25165824 104857600 65536 65536 65536)
check_physical() {
  local i p n
  for i in "${!physical[@]}"; do
    p=${physical[i]}; n=${physical_sizes[i]}
    test "$(bytes "${p}_a")" = "$n"
    test "$(stat -c %s "$IMG/$p.img")" = "$n"
    test "$(stat -c %s "$STOCK/${p}_a.img")" = "$n"
    awk -v f="${p}_a.img" '$2==f {n++} END {exit n!=1}' "$STOCK/SHA256SUMS"
  done
}
mode no
check_physical
```

`is-userspace=no` 表示 Bootloader fastboot。现在从它重启到**原厂 fastbootd**，这是能调整 `super` 逻辑分区的环境。此时尚未刷入 Googlebook recovery。

```bash
fb reboot fastboot
wait_mode yes
expect snapshot-update-status none
expect super-partition-name super
logical=(system_ext vendor odm vendor_dlkm system_dlkm product system)
old=(879341568 631541760 1536503808 142594048 12169216 8953856 980852736)
new=(230633472 328105984 824217600 60530688 7507968 2150932480 1112219648)
for i in "${!logical[@]}"; do
  p=${logical[i]}
  expect "is-logical:${p}_a" yes
  test "$(bytes "${p}_a")" = "${old[i]}"
  test "$(stat -c %s "$IMG/$p.img")" = "${new[i]}"
done
expect is-logical:my_preload_a yes
test "$(bytes my_preload_a)" = 1327632384
test "$(stat -c %s "$STOCK/super.img")" = 13304619008
awk '$2=="super.img" {n++} END {exit n!=1}' "$STOCK/SHA256SUMS"
check_data_sizes() {
  local p saved
  for p in metadata userdata; do
    saved=$(awk -v p="$p" '$1==p && NF==2 && $2~/^[0-9]+$/ {print $2; n++}
      END {if(n!=1) exit 1}' "$STOCK/android-sizes.txt") || return 1
    test "$(bytes "$p")" = "$saved" || return 1
    printf '%s  %s 字节\n' "$p" "$saved"
  done
}
check_data_sizes
```

只有快照状态明确为 `none` 才继续。512 GB 原厂样本的 `metadata` 为 64 MiB，`userdata` 约 460 GiB。核对所打印的两个实际字节数和备份时的读数。若发现数据分区曾经缩容或出现其他意外大小，停止。原厂 fastbootd 可能无法直接查询物理 `super` 的长度；上面已使用冷备的整分区长度和当前逻辑表分别核对。

## 4. 在原厂 fastbootd 写入七张逻辑镜像

**从这里起修改平板。** 调整逻辑分区会截断原 ColorOS 内容，之后无法依赖原系统启动或切换 B 槽恢复。再次确认实体平板为本次 OPD2413、私下保存的同机冷备完整，并已实际进入过临时救援环境。接下来只改 A 槽的七个目标分区和 `my_preload_a`；其他已有分配（含 COW）保留。

先缩小五个分区，删除配套挂载表不使用的 A 槽原厂预装分区，再扩容 Product 和 System。每次操作完成后查实际容量。删除后的明确远端错误 `Partition not found` 用来确认该表项已消失，传输错误或其他失败都应停止。

```bash
mode yes
expect snapshot-update-status none
for i in 0 1 2 3 4; do
  p=${logical[i]}_a
  fb resize-logical-partition "$p" "${new[i]}"
  test "$(bytes "$p")" = "${new[i]}"
done
fb delete-logical-partition my_preload_a
if message=$(fb getvar is-logical:my_preload_a 2>&1); then
  echo 'my_preload_a 仍有表项，停止' >&2; exit 1
else
  [[ $message == *"FAILED (remote: 'Partition not found')"* ]]
fi
for i in 5 6; do
  p=${logical[i]}_a
  fb resize-logical-partition "$p" "${new[i]}"
  test "$(bytes "$p")" = "${new[i]}"
done
```

仍在**原厂 fastbootd**。写入七张刚通过公开哈希核验的镜像，显式指定 A 槽。每张镜像可分为多个 128 MiB 以内的传输段。

```bash
mode yes
expect snapshot-update-status none
for i in "${!logical[@]}"; do
  p=${logical[i]}
  fb -S 128M flash "${p}_a" "$IMG/$p.img"
  test "$(bytes "${p}_a")" = "${new[i]}"
done
```

## 5. 回到 Bootloader 写八个物理分区

本段会覆盖 A 槽的内核、启动镜像、Recovery 和 AVB 校验配置。确认第 4 节七张镜像各自都已成功写入、未发生断线，并有第 2 节同机的八张原始镜像。下一步会让原厂 Recovery 让位于目标 Recovery。保持 Bootloader 解锁，配套刷入清单中的三张 `vbmeta*`，不添加改写 AVB 的参数。native3 顶层 AVB 标志为 3，包含关闭校验与 dm-verity 的设置。

```bash
fb reboot bootloader
wait_mode no
check_physical
for p in "${physical[@]}"; do
  fb flash "${p}_a" "$IMG/$p.img"
done
```

## 6. 在目标 fastbootd 清空 Android 数据

八项都成功后，从 Bootloader 重启到刚刷入的 **目标 fastbootd**。先核对活动槽、模式、快照、七个逻辑分区，以及两块待格式化分区的字节数。

```bash
fb reboot fastboot
wait_mode yes
expect snapshot-update-status none
for i in "${!logical[@]}"; do
  test "$(bytes "${logical[i]}_a")" = "${new[i]}"
done
check_data_sizes
```

**下面将永久清除这台 OPD2413 的原 Android 加密信息、应用和所有本地用户文件。** 此时应能在电脑上打开已经导出的个人资料，同机 `super` 和启动链备份已通过校验，屏幕显示 fastbootd，活动槽为 A。确认接受此次清除，且两个分区大小仍与自己的记录一致，再单独执行下一段。使用设备报告的完整分区容量建立 F2FS，命令没有指定固定的 `userdata` 尺寸。

```bash
test "$(cat "$STOCK/usb-target.txt")" = "$serial"
mode yes
expect snapshot-update-status none
check_data_sizes
fb -S 128M format:f2fs metadata
fb -S 128M format:f2fs userdata
check_data_sizes
fb reboot
```

历史目标 fastbootd 将这两块物理分区的类型报告为 `raw`，指定 `format:f2fs` 时出现类型提示。每个格式化命令都应成功完成写入；工具缺失、容量不符、`FAILED` 或断线时停止，不要把警告和写入失败混在一起。

## 7. 首次启动和普通重启验收

1. 保持供电，等 Googlebook 欢迎页出现。首次启动会初始化数据，期间 ADB 可能暂时不出现。若明显反复重启、进入 Recovery 或出现重新格式化提示，先查下节。
2. 在平板上走完首次设置，用触屏进入桌面，连接 Wi-Fi 并实际打开网页。在设置中开启开发者选项、USB 调试，重新授权自己的电脑。运行 `adb devices` 确认同一条 USB 连接；新版系统显示的标记若有变化，依实物和列表重新设置 `serial`。
3. 读取版本、槽位和数据文件系统。native3 实机曾返回 `OPD2413`、`erhai`、`Googlebook/erhai/erhai:17/GBOS/3:user/release-keys`、槽位 `_a` 和 `sys.boot_completed=1`。上游为此版本写入 `ro.googlebook.pad3.release_sequence=3`；优先核对发布序号、完整指纹和槽位。目标系统的 `/data` 应已挂载 F2FS，`df` 的文件系统可用容量会小于物理分区。

```bash
adb -s "$serial" shell getprop ro.product.model
adb -s "$serial" shell getprop ro.product.device
adb -s "$serial" shell getprop ro.googlebook.pad3.release_sequence
adb -s "$serial" shell getprop ro.build.fingerprint
adb -s "$serial" shell getprop ro.boot.slot_suffix
adb -s "$serial" shell getprop sys.boot_completed
adb -s "$serial" shell cat /proc/mounts | tr -d '\r' | awk '
  $2=="/data" {print $2, $3; if ($3=="f2fs") ok=1} END {exit !ok}'
adb -s "$serial" shell df -h /data
```

4. 记住一项自己可辨认的设置，例如显示字号。执行普通重启，等锁屏或桌面出现，再用自己的凭据解锁。复查上述属性、Wi-Fi 和该设置。如果仍是 A 槽 native3、已回到原有桌面、设置保留，此次单系统安装通过基本验收。

```bash
adb -s "$serial" reboot
# 平板重新启动、解锁并允许 USB 调试后执行
adb -s "$serial" shell getprop sys.boot_completed
adb -s "$serial" shell getprop ro.boot.slot_suffix
adb -s "$serial" shell getprop ro.googlebook.pad3.release_sequence
adb -s "$serial" shell getprop ro.build.fingerprint
```

native3 有上游已确认的自动旋转问题，重启并登录后横竖屏切换可能失效。当前公开版本的普通重启验收看发布序号、A 槽、解锁回桌面和设置保留；旋转请单独记录。上游修正来自后续未公开构建，不能用它推定本版已修复。[上游已知问题](https://github.com/thekozugroup/googlebook-pad3-os/blob/eefca437513ee03c3ba53229e41ce0c1a9f20e0e/LAUNCH_READINESS.md) · [发布序号写入实现](https://github.com/thekozugroup/googlebook-pad3-os/blob/eefca437513ee03c3ba53229e41ce0c1a9f20e0e/build_native_userspace.py#L148)

## 中断时从哪里恢复

| 发生时点 | 可采取的动作 |
| --- | --- |
| 尚未调整分区 | 在 Bootloader 或原厂 fastbootd 对同一台平板执行 `fastboot -s "$serial" reboot`，可返回原系统。 |
| 已开始调整逻辑分区或刷镜像 | 停在可用的 fastboot 界面，记录失败的分区和步骤。不要继续格式化、切 B、删除 COW、刷别人的 `super` 或重锁。可进入 Bootloader 后临时启动救援环境，按[同机覆盖还原](BACKUP.md#4-已有写入决定退回-c35)恢复原始整块 `super` 和八个物理分区。 |
| 已清空数据，或 Googlebook 无法正常启动 | 恢复原始系统分区后，按冷备说明选择同次数据镜像或原厂 Recovery 清空数据。旧加密密钥可能已经失效，个人文件应从安装前导出副本取回。 |
| 无法进入 Bootloader 或启动已验证的 RAM 救援入口 | 停止写入，联系一加官方维修。本教程不覆盖 EDL、授权线刷和其他机型的救砖包。 |

Git 中收录教程、公开发布校验值和离线工具。所有厂商、Google、Android 及第三方镜像须由设备所有者自行合法取得；设备备份、日志和身份信息请留在自己的私有工作目录。
