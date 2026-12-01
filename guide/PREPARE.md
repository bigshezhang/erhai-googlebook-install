# 在电脑上还原 native3 的 15 张镜像

保持平板断开。本节在 Linux 的本地文件系统内完成。准备 Python 3.11 或更新版、Git、curl、lz4 命令行和 sha256sum。仓库旁的私有工作目录预留至少 35 GiB，设备备份另算。[Product 重建说明](PRODUCT.md)列有该步另外用到的工具。

## 1. 建工作目录

在教程仓库根目录打开 Bash，后续命令使用同一终端。选择你有写权限、没有同名工作目录的位置。

```sh
set -eu
umask 077
GUIDE="$(pwd -P)"
WORK="$(dirname "$GUIDE")/gb-work"
mkdir "$WORK"
cd "$WORK"
git clone https://github.com/thekozugroup/googlebook-pad3-os.git upstream
git -C upstream checkout --detach eefca437513ee03c3ba53229e41ce0c1a9f20e0e
```

只使用所需版本并遵守来源条款。所有下载、生成镜像和备份留在自己的电脑上。这里使用上游源码的 EROFS 和启动镜像处理函数。上游示例的机型、发布版与固件支持说明见[固定源码](https://github.com/thekozugroup/googlebook-pad3-os/tree/eefca437513ee03c3ba53229e41ce0c1a9f20e0e)。

## 2. 准备三个来源，验证整包

**Googlebook native-test-3。** 下载同一发布的两段和发布者的校验清单。两段分别为 1,073,741,824 和 383,353,446 字节。按文件名拼接一次，得到的标准 ZIP 包含 `payload.bin`、`payload_properties.txt` 和 OTA 元数据。发布说明限定了从 native2 A 槽更新的情形。本教程只把它当成电脑上的镜像来源。[native3 发布页](https://github.com/thekozugroup/googlebook-pad3-os/releases/tag/native-test-3) · [固定版 OTA 描述](https://github.com/thekozugroup/googlebook-pad3-os/blob/eefca437513ee03c3ba53229e41ce0c1a9f20e0e/updates/erhai/stable.json)

```sh
BASE=https://github.com/thekozugroup/googlebook-pad3-os/releases/download/native-test-3
for file in GoogleBook-erhai-native.zip.part001 GoogleBook-erhai-native.zip.part002 SHA256SUMS.txt; do
  curl -fL --retry 3 -C - -o "$file" "$BASE/$file"
done
sha256sum -c <<'SUMS'
3036e59ba392d5f9ec3dd200f385e02a33d82b539aa709b52a883481942459ed  GoogleBook-erhai-native.zip.part001
1592bbeb35fe4c80b4098c96706b92a2207fe28330ef1fd3929a915959d0104f  GoogleBook-erhai-native.zip.part002
SUMS
cat GoogleBook-erhai-native.zip.part001 GoogleBook-erhai-native.zip.part002 > native3.zip
echo 'c8b160e87f952d17344a8cad2cbe96c51d16980a95c48637fcc7e9263594663b  native3.zip' | sha256sum -c -
```

**crDroid 的平板硬件层。** 准备 `crDroidAndroid-17.0-20261025-erhai-v13.0.zip`，放到 `$WORK`。整包为 1,896,863,407 字节。项目的历史发布记录保存了这个文件名、尺寸、哈希和下载位置。2026-12-02 检查时，原下载链接和多个镜像返回 404。如链接失效，请通过 crDroid 的官方支持渠道询问该构建的授权存档，或使用自己合法保存的原版 ZIP。取得同哈希文件后继续。原厂 C.35 和当时仍能下载的 8 个 crDroid 11 月构建均已比对 OTA 分区清单。所需的 10 个底座分区在每个候选包中都是 0 项匹配。换用这些包会中止还原。[项目历史发布记录](https://github.com/crdroidandroid/android_vendor_crDroidOTA/blob/41532a66c0e63aa5d82f7cde1dbb442bfbf1fcce/erhai.json) · [原始下载页](https://sourceforge.net/projects/crdroid/files/erhai/13.x/crDroidAndroid-17.0-20261025-erhai-v13.0.zip/download) · [机型支持入口](https://crdroid.net/erhai/13)

```sh
echo '7beba96ab641233a0b9f57d461f5a74590cfe7b3165e3f8e8020e827a1846046  crDroidAndroid-17.0-20261025-erhai-v13.0.zip' | sha256sum -c -
```

**Google mica R2。** 锁定 build 16560795 的恢复包，7,601,781,259 字节。Google 当前恢复目录可能另列新版本，使用下面的固定地址。这个笔记本镜像只在电脑上提取 Product。完整原盘和内部 Product 也有独立上游哈希。[移植项目锁定的 Google 输入](https://github.com/thekozugroup/googlebook-pad3-os/blob/eefca437513ee03c3ba53229e41ce0c1a9f20e0e/inputs.json) · [Google 原包](https://dl.google.com/device/recovery/mica-user/16560795/recovery.zip)

```sh
curl -fL --retry 3 -C - -o mica-R2.zip \
  https://dl.google.com/device/recovery/mica-user/16560795/recovery.zip
echo '65e29058bfab7caa7061b11d432bed9e81ee3bd7af560d924a3b1746e38efef2  mica-R2.zip' | sha256sum -c -
```

## 3. 先重建 Product，再还原整套

按 [Product 重建说明](PRODUCT.md)得到 `$WORK/product-native2.img` 后回到本节。这里的 native2 是 native3 差分所需的旧 Product 字节，平板全程仍然断开。上游发布页的 native-test-2 ZIP 同样是增量包，整个过程无需下载它。[native2 发布说明](https://github.com/thekozugroup/googlebook-pad3-os/releases/tag/native-test-2)

```sh
cd "$WORK"
python3 -B "$GUIDE/tools/prepare_images.py" \
  --ota "$WORK/native3.zip" \
  --crdroid "$WORK/crDroidAndroid-17.0-20261025-erhai-v13.0.zip" \
  --product "$WORK/product-native2.img" \
  --upstream "$WORK/upstream" \
  --output "$WORK/images"
(cd "$WORK/images" && sha256sum -c "$GUIDE/native3.SHA256SUMS")
```

最后一条应显示 **15 项全部 OK**。工具先校验两个整包和旧 Product，按两个 OTA 的分区清单复原数据，逐张通过 native3 的目标哈希后才生成 `images` 目录。采用全新的输出目录。失败可以改正输入后重跑。要复查已生成的目录，单独执行最后一条命令即可。

| 目标镜像 | 字节来源 |
| --- | --- |
| `init_boot`、`recovery`、`system`、`system_ext` | native3 payload 中的完整替换块 |
| `product` | 从核验过的旧 Product 取 SOURCE_COPY 块，与 native3 中的替换块按目标偏移组合 |
| `boot`、`dtbo`、`odm`、`vendor`、`system_dlkm`、`vendor_dlkm` | 固定 crDroid payload，提取后与 native3 目标逐字节哈希相符 |
| `vbmeta`、`vbmeta_system`、`vbmeta_vendor` | 提取 crDroid 的 AVB 镜像，各自用零填充至 native3 指定的 65,536 字节 |
| `vendor_boot` | 由固定上游函数修改 crDroid 的 first-stage fstab 以挂载 EROFS，并核验完整镜像 |

[15 张镜像的校验清单](native3.SHA256SUMS)取自 native3 发布包 `DeltaArchiveManifest.partitions[].new_partition_info.hash`。整份 ZIP 的 SHA-256 将分区哈希和操作一同固定。清单只适用于这次目标输出。[AOSP payload 字段定义](https://android.googlesource.com/platform/system/update_engine/+/dc84c2552b2d4cf00d2a843cb1c091d99d0499f1/update_metadata.proto) · [上游 fstab 处理](https://github.com/thekozugroup/googlebook-pad3-os/blob/eefca437513ee03c3ba53229e41ce0c1a9f20e0e/native_install/fstab.py)
