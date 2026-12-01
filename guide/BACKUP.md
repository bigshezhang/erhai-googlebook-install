# 原厂 A 槽的冷备与回退

先在 ColorOS 里把照片、文档、聊天记录、验证器和需要的应用数据单独导出，在电脑上实际打开几个文件，确认外部账号的登录和恢复方式。Android 的文件加密与安全硬件有关。即使完整备份了密文，重置后也未必能用原凭据解开。能直接打开的个人备份最重要。

本文在 **Linux 电脑的 Bash** 中操作，适用于主教程的国行 OPD2413、16 GB + 512 GB、C.35、原厂布局、A 槽、Bootloader 已解锁。电脑需有 Python 3、Git、curl、OpenSSH 客户端、GNU coreutils、iproute2 和 Android platform-tools。可在从 USB 启动的 Linux 电脑上操作，把文件存到自己容量足够的加密硬盘。以下所有工作目录均建在教程仓库外。只连接要操作的这一台平板，备份和恢复期间让设备保持供电充足、电脑不休眠。

临时救援环境由 `fastboot boot` 放入内存，通过 USB 下载只读 squashfs，再在内存上启动桌面。它不要求 ColorOS 有 root。曾在同型 C.35 的一台改过布局的设备上，以这个入口冷读并校验启动链、super 和数据；原厂布局下从头安装再恢复的整轮演练仍待实测。AOSP 对 `fastboot fetch` 有构建类型、分区名等限制，不能据此读取量产机的完整 super。[救援镜像发布](https://github.com/yzddmr6/onepluspad-2pro-mainline/releases/tag/v0.12.2) · [临时启动实现](https://github.com/yzddmr6/onepluspad-2pro-mainline/blob/v0.12.2/initramfs/init-ncm) · [Android fastbootd](https://source.android.com/docs/core/architecture/bootloader/fastbootd)

## 1. 在电脑准备救援镜像

打开终端，进入自己选好的私密工作盘。下方建一个新目录。后续命令通过同一个 Bash 会话保留变量。再次救援时可复用这个目录和已经授权的镜像，见第 2 节。

```bash
set -euo pipefail
umask 077
mkdir pad-rescue && cd pad-rescue
base=$PWD
tag=v0.12.2
prefix=ubuntu-pad2pro-$tag
mkdir files serve stock
git clone --depth 1 --branch "$tag" https://github.com/yzddmr6/onepluspad-2pro-mainline.git rescue-source
test "$(git -C rescue-source rev-parse HEAD)" = 7b862f9066dbc53f8646e7513188c7adb4400280
release="https://github.com/yzddmr6/onepluspad-2pro-mainline/releases/download/$tag"

(
  cd files
  for f in SHA256SUMS "$prefix"-setup-boot.{img,manifest.json} "$prefix"-rootfs.squashfs.part{0,1,2}; do
    curl -fL --retry 3 -o "$f" "$release/$f"
  done
  echo '72a14198917e2520af5cba9410a7041874d82055ad133611388eb176be893cf2  SHA256SUMS' | sha256sum -c -
  sha256sum -c --ignore-missing SHA256SUMS
  cat "$prefix"-rootfs.squashfs.part{0,1,2} > ../serve/rootfs.squashfs
)
echo '50476a50a792fd21eca27264ceb49347b67504e492703fb4577205de6e4da450  serve/rootfs.squashfs' | sha256sum -c -

ssh-keygen -q -t ed25519 -C OPD2413 -N '' -f rescue-key
python3 rescue-source/tools/authorize-setup-ssh.py \
  "files/$prefix-setup-boot.img" rescue-key.pub setup-local.img
```

`serve` 里只放上面校验过的公共根镜像。另开一个终端，进入同一个 `pad-rescue` 目录，运行 `python3 -m http.server 8088 --directory serve`，在救援桌面可连接后按 Ctrl+C 即可关掉。HTTP 服务会监听电脑的网络接口，勿将备份、密钥或个人文件放进这个目录。

## 2. 临时启动并验证救援通道

如已关闭最初的终端，请重新进入之前的 `pad-rescue` 目录，在该目录打开 Bash 并重新设置以下变量。文件服务器需重新在另一个终端启动。

```bash
set -euo pipefail
umask 077
base=$PWD
prefix=ubuntu-pad2pro-v0.12.2
test -s "$base/setup-local.img"
```

在 ColorOS 开启 USB 调试并允许自己的电脑连接。从 `adb devices` 确认本机标记，把下面的 `SERIAL` 换成该值。已在 Bootloader 时跳过 `adb`。核对平板页面、连接线和槽位，要求 `current-slot: a`、`unlocked: yes`、`is-userspace: no`。如果已经刷过部分镜像而活动槽发生变化，停在 Bootloader 核实情况。

```bash
serial=SERIAL
adb -s "$serial" reboot bootloader
fastboot -s "$serial" getvar current-slot
fastboot -s "$serial" getvar unlocked
fastboot -s "$serial" getvar is-userspace
```

在同一终端运行下面的命令临时启动，切勿把 `boot` 改成 `flash`。额外的 `getvar product` 值可随 Bootloader 实现而异，前一阶段已核实的型号、固件与设备标记才用于确认目标。

```bash
fastboot -s "$serial" boot "$base/setup-local.img"
```

等电脑识别新 USB 网卡，运行 `ip -br link`。默认 USB DHCP 会给电脑分配镜像所需地址。若没有，核实新增的 USB 接口名，用下面的命令把发布清单指定的地址加到该接口。这个地址必须经 USB 到达平板。若与现有网络冲突，断开冲突的网络再试。首次下载可能遇到 USB 重新枚举，保持文件服务器运行。

```bash
host_usb=$(python3 -c 'import json,sys,urllib.parse as u; print(u.urlsplit(json.load(open(sys.argv[1]))["ram_rootfs"]["url"]).hostname)' "files/$prefix-setup-boot.manifest.json")
# 仅在 USB 网络没有获得指定主机地址时执行以下两行，先替换接口名
# sudo ip link set dev USB_INTERFACE up
# sudo ip addr replace "$host_usb/24" dev USB_INTERFACE

unit=rescue-source/packaging/erhai-debug/tree/usr/lib/systemd/system/erhai-debug-ssh.service
tablet_usb=$(sed -n 's/.* -p \([0-9.]*\):22$/\1/p' "$unit")
test -n "$tablet_usb"
ip route get "$tablet_usb"
```

路由输出的 `dev` 必须是刚插入的平板 USB 网卡。等到 RAM 桌面出现，再建立 SSH。每次临时启动都会生成新的服务端主机密钥，让本次会话有自己的 known_hosts 文件。在物理隔离的 USB 线上核实首次提示后接纳，此后本次会话的主机密钥会被校验。钥匙、备份、网络地址和生成的文件均留在自己的工作盘上。

```bash
known=$(mktemp "$base/session-hosts.XXXXXX")
ram() { ssh -T -o IdentitiesOnly=yes -o ServerAliveInterval=15 -o ServerAliveCountMax=4 \
  -o UserKnownHostsFile="$known" -i "$base/rescue-key" "root@$tablet_usb" "$@"; }
ram 'findmnt -no SOURCE,FSTYPE /; lsblk -o NAME,SIZE,TYPE,PARTLABEL,RO,MOUNTPOINTS'
```

根挂载必须显示 `overlay`。内置 Android 分区必须没有挂载点，且没有设备映射占用。救援镜像默认会在约 28 分钟后重启，可能打断大容量复制，尤其是写回。请先在 **已核实的 RAM 根** 停止本次会话的超时定时器。读写结束后按下面的步骤主动返回 Bootloader。

```bash
ram 'set -e
test "$(findmnt -no FSTYPE /)" = overlay
systemctl stop erhai-session-expiry.timer
test "$(systemctl show -p ActiveState --value erhai-session-expiry.timer)" = inactive
test "$(systemctl show -p ActiveState --value erhai-session-expiry.service)" = inactive'
```

## 3. 私下保留磁盘布局和完整 super

以下只读出设备内容。主教程使用 `stock/super.img`，需保留完整、未稀疏化的原始文件。另保存 A 槽的八个物理分区。默认的 `parts` 适用于接受清空旧 Android 数据、已单独导出资料的人。若还要保留重置前加密状态，请在开始前用注释中的一行**同时**加入 `metadata`、`userdata`。它会读取整个用户分区，包括空闲块；512 GB 型号按真实分区长度预留空间，文件盘需支持单文件超过 4 GiB。

```bash
parts=(super boot_a init_boot_a vendor_boot_a dtbo_a recovery_a vbmeta_a vbmeta_system_a vbmeta_vendor_a)
# parts+=(metadata userdata)
```

在主机的同一个 Bash 中定义两个命令。第一个取得六个 UFS 逻辑盘的 GPT 布局供同机比对。第二个按分区标签寻找实际块设备，遇到重名、挂载点或正在使用的设备映射就停止。

```bash
gpt_layout() {
  ram 'set -e; for d in /dev/sd[a-f]; do test -b "$d"; /usr/sbin/sfdisk --dump "$d"; done'
}
idle_block() {
  ram "bash -se -- '$1'" <<'CHECK'
label=$1
[[ $(findmnt -no FSTYPE /) == overlay ]]
mapfile -t nodes < <(lsblk -nrpo NAME,PARTLABEL | awk -v label="$label" '$2 == label { print $1 }')
[[ ${#nodes[@]} == 1 ]]
d=${nodes[0]}
[[ -b $d && -z $(lsblk -nr -o MOUNTPOINTS "$d" | tr -d '[:space:]') ]]
[[ -z $(ls -A "/sys/class/block/${d##*/}/holders") ]]
printf '%s\n' "$d"
CHECK
}
```

先打印总字节数并检查电脑可用空间，再开始备份。各分区在 RAM 内核中设为只读；每张镜像先写临时文件，长度和分区端独立计算的 SHA-256 全部相符后才改成正式名称。断线或空间不足时保留旧结果，回到第 2 节核实同一环境后在新的空备份目录重做所需备份。私有清单是恢复凭据，妥善保存。

```bash
test -z "$(ls -A stock)"
printf '%s\n' "$serial" > stock/usb-target.txt
gpt_layout > stock/gpt-layout.txt
for p in metadata userdata; do
  d=$(idle_block "$p")
  bytes=$(ram "/usr/sbin/blockdev --getsize64 '$d'")
  printf '%s %s\n' "$p" "$bytes"
done > stock/android-sizes.txt
total=0
for p in "${parts[@]}"; do
  d=$(idle_block "$p")
  bytes=$(ram "/usr/sbin/blockdev --getsize64 '$d'")
  total=$((total + bytes))
done
printf '本次原始备份需要 %s 字节\n' "$total"
free=$(df -B1 --output=avail stock | tail -1)
(( free > total ))
for p in "${parts[@]}"; do
  d=$(idle_block "$p")
  ram "/usr/sbin/blockdev --setro '$d' && test \"\$(/usr/sbin/blockdev --getro '$d')\" = 1"
  bytes=$(ram "/usr/sbin/blockdev --getsize64 '$d'")
  expected=$(ram "sha256sum '$d'")
  expected=${expected%% *}
  ram "cat '$d'" > "stock/$p.img.partial"
  test "$(stat -c %s "stock/$p.img.partial")" = "$bytes"
  echo "$expected  stock/$p.img.partial" | sha256sum -c -
  mv "stock/$p.img.partial" "stock/$p.img"
  printf '%s  %s.img\n' "$expected" "$p" >> stock/SHA256SUMS
done
(cd stock && sha256sum -c SHA256SUMS)
```

冷备阶段到此结束，可在 RAM 桌面的终端运行 `systemctl reboot --reboot-argument=bootloader`。也可在电脑运行 `ram 'systemctl reboot --reboot-argument=bootloader'`，连接会随重启断开。在电脑用 `fastboot -s "$serial" getvar current-slot` 确认同一台设备回到 Bootloader。此时尚未刷入 Googlebook，可直接 `fastboot -s "$serial" reboot` 回 ColorOS，或按主教程继续。若平板无响应，可按住电源＋音量上约 15 秒强制重启，关机状态进 Bootloader 按音量上＋音量下＋电源。[机型按键](https://crdroid.net/erhai/13/install) · [强制重启与救援入口](https://github.com/yzddmr6/onepluspad-2pro-mainline/blob/v0.12.2/docs/FLASHING.md)

## 4. 已有写入，决定退回 C.35

这一节是**覆盖还原**。若要保留现有 Googlebook 数据，先另行导出。准备好**同一台平板**操作前的备份，确认当前平板的 Bootloader 设备标记、硬件和原厂底层固件一致。再次启动 RAM 时，同样需开启第 1 节的 HTTP 服务。对应的分区写回会覆盖现有 Googlebook。若底层固件、GPT、回滚保护版本已变，设备失去 Bootloader/RAM 入口，或自己只取得第三方的备份，请停止并联系官方维修。这套方法只覆盖主教程改动的系统分区；请勿向 GPT、persist 或别的设备写入。

先完成第 2 节，重新定义 `ram`、`gpt_layout`、`idle_block`，确认 RAM 根、无挂载、超时定时器已停止。用同一时刻的整份 `super` 同时恢复 LP 分配与分区内容。A/B 槽某些逻辑分区可能使用同一片物理空间，切 B 无法替代这个恢复步骤。

```bash
parts=(super boot_a init_boot_a vendor_boot_a dtbo_a recovery_a vbmeta_a vbmeta_system_a vbmeta_vendor_a)
# 仅在备齐同次冷备的两张镜像、决定覆盖当前数据并尝试恢复旧加密数据时启用
# parts+=(metadata userdata)
test "$(cat stock/usb-target.txt)" = "$serial"
gpt_layout > "$base/layout-before-restore.txt"
cmp stock/gpt-layout.txt "$base/layout-before-restore.txt"
(cd stock && sha256sum -c SHA256SUMS)
for p in "${parts[@]}"; do
  d=$(idle_block "$p")
  awk -v f="$p.img" '$2 == f {n++} END {exit n != 1}' stock/SHA256SUMS
  test "$(stat -c %s "stock/$p.img")" = "$(ram "/usr/sbin/blockdev --getsize64 '$d'")"
done
```

**下一段开始写平板。** 确认上一段所有检查成功，目标是同机 C.35，已接受覆盖所选分区。保持数据线和电源稳定。发生任何错误即停止，保持 RAM 环境，查明原因；有未完成的分区时不要启动 Android。

```bash
for p in "${parts[@]}"; do
  d=$(idle_block "$p")
  ram "/usr/sbin/blockdev --setrw '$d' && dd of='$d' bs=4M conv=fsync status=none" < "stock/$p.img"
  got=$(ram "/usr/sbin/blockdev --flushbufs '$d' && sha256sum '$d'")
  expected=$(awk -v f="$p.img" '$2 == f {print $1}' stock/SHA256SUMS)
  test "${got%% *}" = "$expected"
done
```

全部读回一致后，临时环境内执行 `systemctl reboot --reboot-argument=bootloader`。确认 `fastboot -s "$serial" getvar current-slot` 仍为 A。按你实际恢复的内容选择下面一项。

- **同时恢复了原 metadata 和 userdata。** 执行 `fastboot -s "$serial" reboot`，用旧锁屏凭据尝试解锁。即使分区读回一致，出厂重置可能已使原有硬件密钥失效。这条密文还原路径没有整机实测通过记录。无法解密时先保留备份。
- **首装在格式化之前就中断，旧数据从未被更改。** 在完整恢复 C.35 系统后，可以先执行 `fastboot -s "$serial" reboot`，尝试用原凭据进入 ColorOS。系统要求格式化时，先返回恢复入口，确认个人备份。
- **数据已清空或已由 Googlebook 初始化，只恢复了旧系统；或决定舍弃无法解密的旧数据。** 这会清除平板当前的所有 Android 数据。先确认电脑上的文件备份可用，再执行 `fastboot -s "$serial" reboot recovery` 进入刚恢复的 C.35 原厂 Recovery，按其界面选择格式化用户数据并确认，然后重启，完成 ColorOS 初始设置，用文件或应用自身的备份恢复资料。界面没有对应选项或进不去时停在恢复入口。
