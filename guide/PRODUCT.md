# 还原增量包所需的旧 Product

这一页在电脑上做。目标只有一个文件 `$WORK/product-native2.img`。它给 native3 的增量指令提供旧的数据块，**请勿刷入平板**。若你已经合法持有这张底图，可直接核对本页最后的 SHA-256。若已经备齐全部 15 张成品并通过[整套校验](native3.SHA256SUMS)，直接回主教程备份设备。

## 准备工具和旧组件

沿用 [PREPARE.md](PREPARE.md) 的 Linux Bash、`GUIDE`、`WORK`、`$WORK/mica-R2.zip` 与固定版本的 `$WORK/upstream`。使用 Linux 本地、支持稀疏文件和硬链接的文件系统，如 ext4。工作目录放在教程和上游源码目录之外，避开云同步目录。需要 Python 3.11 或更高、Git、带 `javac` 的 JDK、Android SDK，以及带 LZ4HC 的 erofs-utils **1.9.4**、liblz4 **1.10.0**。检查器用 OpenJDK 24 生成过匹配的字节。其他 JDK 以工具的输出哈希为准。[JDK 归档](https://jdk.java.net/archive/) · [Android SDK 命令行工具](https://developer.android.com/tools/sdkmanager) · [erofs-utils 固定源码](https://github.com/erofs/erofs-utils/tree/f36cadb5c563995ab3aa8572a60ed6b721b9557d)

在 Debian 系发行版可先查询 `apt-cache policy erofs-utils liblz4-1`。若发行版提供上述版本，安装软件包后继续；旧版工具无法复现该文件系统。已有 liblz4 1.10.0 开发包时，也可以在工作目录编译固定版 EROFS 工具。下列命令所需构建依赖为 Git、C 编译器、make、autoconf、automake、libtool、pkg-config、uuid-dev、liblz4-dev 和 zlib1g-dev。工具安装到自己的工作目录。[上游编译说明](https://github.com/erofs/erofs-utils/blob/f36cadb5c563995ab3aa8572a60ed6b721b9557d/README)

```bash
cd "$WORK"
# 已有符合版本的工具，可跳过这个子 shell
(
  set -eu
  git clone --depth 1 --branch v1.9.4 https://github.com/erofs/erofs-utils.git erofs-src
  cd erofs-src
  test "$(git rev-parse HEAD)" = f36cadb5c563995ab3aa8572a60ed6b721b9557d
  ./autogen.sh
  ./configure --prefix="$WORK/erofs-tools"
  make -j2
  make install
)
export PATH="$WORK/erofs-tools/bin:$PATH"
mkfs.erofs -V
command -v dump.erofs fsck.erofs javac java
```

在 Android Studio 的 SDK Manager 或已安装的 `sdkmanager` 中，接受官方条款并取得 **Android 37.2 平台**和 **36.0.0 构建工具**。下方 `ANDROID_HOME` 指向你自己的 SDK 根目录。两个 JAR 都是电脑上的编译工具。

```bash
sdkmanager "platforms;android-37.2" "build-tools;36.0.0"
test -s "$ANDROID_HOME/platforms/android-37.2/android.jar"
test -s "$ANDROID_HOME/build-tools/36.0.0/lib/d8.jar"
```

从上游仓库取 native2 时代的两份 Java 源码和配套启动脚本。其余 EROFS 处理使用 PREPARE 固定的新提交。旧管理器是 SukiSU **4.2.1 / 40994**。上游原下载链接已失效，下面的存档附件按移植作者固定的 SHA-256 校验；只取该 APK。整个过程无需启动 APK、向设备安装 Root 或生成签名密钥。[旧版固定清单](https://github.com/thekozugroup/googlebook-pad3-os/blob/c9b46eda9979832b015494d1db2acef543538f76/native_install/source-pins.json) · [上游检查器构建方法](https://github.com/thekozugroup/googlebook-pad3-os/blob/c9b46eda9979832b015494d1db2acef543538f76/native_install/manager/build_checker.py)

```bash
cd "$WORK"
set -euo pipefail
mkdir native2-source
git -C upstream archive c9b46eda9979832b015494d1db2acef543538f76 \
  native_install/manager native_install/install-sukisu-manager.sh | tar -x -C native2-source
curl -fL --retry 3 -o manager.apk \
  'https://github.com/AuroraMythweaver/iqoo-neo9-ghostlock-pc/releases/download/v1.1/SukiSU-Ultra-v4.2.1-40994-arm64-v8a.apk'
echo 'c7f69280cf468e8415c585ff31f963d0147386831217a1e89b822afddc5f40ed  manager.apk' | sha256sum -c -
python3 -B "$GUIDE/tools/prepare_product.py" checker native2-source \
  "$ANDROID_HOME/platforms/android-37.2/android.jar" \
  "$ANDROID_HOME/build-tools/36.0.0/lib/d8.jar" checker.jar
```

## 在电脑上生成并核验底图

下面的命令先核对 Google 恢复 ZIP，再从中读 GPT 和动态分区表，取出 `product_a`。它通过上游工具重建平板属性、开机动画和旧组件，保留文件权限、扩展属性和硬链接。旧 Product 沿用序号 1 的构建属性，配方使用时间戳 `1793231861`。整张输出必须与 native3 增量声明的旧分区一致。构建过程中临时文件的表观大小可能很大，Linux 上用 `du -h` 查看实际占用。[Product 基准摘要](https://github.com/thekozugroup/googlebook-pad3-os/blob/eefca437513ee03c3ba53229e41ce0c1a9f20e0e/native_install/product_cleanup.py) · [Google R2 与原始分区摘要](https://github.com/thekozugroup/googlebook-pad3-os/blob/eefca437513ee03c3ba53229e41ce0c1a9f20e0e/inputs.json)

```bash
cd "$WORK"
python3 -B "$GUIDE/tools/prepare_product.py" image \
  "$WORK/upstream" "$WORK/native2-source" "$WORK/mica-R2.zip" \
  "$WORK/manager.apk" "$WORK/checker.jar" "$WORK/product-native2.img"
echo '0aa9d298d39ae416f6b7ab0569b440b080ff9c63d9d79c8db80ea40519d17c6f  product-native2.img' | sha256sum -c -
```

通过后回到 [15 张目标镜像的组装步骤](PREPARE.md)。如校验失败，先核对工具版本、源码提交和输入哈希；这一步可以在电脑上反复执行。
