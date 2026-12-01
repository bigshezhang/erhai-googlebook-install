# 已有成品如何使用，哪些材料可以转发

## 已有 15 张目标镜像

如果你已经依法取得同一版 native-test-3 的全部 15 张**原始分区镜像**，可以省去 crDroid、Google 恢复包、旧版管理器和 Product 构建工具的下载。把 15 张镜像放入教程仓库旁的 `gb-work/images`。在**教程仓库根目录**的 Linux Bash 运行下面的命令。清单来自已固定整包 SHA-256 的 native3 OTA 分区表，由教程提供。

```bash
set -e
GUIDE=$(pwd -P)
WORK="$(dirname "$GUIDE")/gb-work"
(cd "$WORK/images" && sha256sum --strict -c "$GUIDE/native3.SHA256SUMS")
```

须看到 **15 行 OK** 且命令退出码为零。之后回到主教程，完成机型与固件检查、个人数据导出、同机冷备、布局检查和安装。若只有经授权取得的旧 Product 底图，也可以跳过构建这一个中间文件，在电脑上配合固定 native3 和 crDroid 原包复原 15 张镜像。仅有 native3 OTA 两个分片，无法从零刷入。[15 项核验清单](native3.SHA256SUMS) · [整套复原](PREPARE.md) · [仅检查旧 Product](PRODUCT.md) · [主教程](README.md)

## 再分发依据

以下结论针对本教程固定的构建。核对 SHA-256 可以证明文件内容一致；公开托管或代传一个文件，还需要权利人许可或其他适用的法律依据。移植作者把供体材料再分发、完整内核与模块源码及原创代码许可列为待解决事项。未查到覆盖这 15 张镜像的统一再分发许可。[上游发布条件](https://github.com/thekozugroup/googlebook-pad3-os/blob/eefca437513ee03c3ba53229e41ce0c1a9f20e0e/LAUNCH_READINESS.md)

| 涉及的文件 | 核实到的范围与获取方式 |
| --- | --- |
| `system.img`、`system_ext.img`、`product.img` 及旧 Product 底图 | 来自移植系统与 Googlebook 供体。Google 的恢复说明供相应 Googlebook 用户为自己的机型制作恢复介质。Google 服务条款对其软件授予个人、不可转让的使用许可，并另行承认开源组件的许可。未找到允许将整份 mica R2 或含其专有组件的平板镜像公开转存的条款。按适用条款从原发布者获取所需材料。[Googlebook 恢复说明](https://support.google.com/googlebook/answer/17452429) · [Google 服务条款](https://policies.google.com/terms?hl=zh-CN) · [固定供体](https://github.com/thekozugroup/googlebook-pad3-os/blob/eefca437513ee03c3ba53229e41ce0c1a9f20e0e/inputs.json) |
| `boot.img`、`dtbo.img`、`odm.img`、`vendor.img`、`system_dlkm.img`、`vendor_dlkm.img`、`vendor_boot.img`、`vbmeta.img`、`vbmeta_system.img`、`vbmeta_vendor.img` | 这十项取自指定 crDroid 或经适配、填充生成。设备树的构建文件有 Apache-2.0 标识，仓库同时列出从厂商固件取用的专有库与固件。未找到涵盖这些现成分区文件的统一许可。可复用自己依法取得的同版原包。公开链接可指向项目的版本记录与许可说明。[设备构建文件](https://github.com/crdroidandroid/android_device_oneplus_erhai/blob/24633e3fbf51c4b425589b6fd356d436e9dfc527/device.mk) · [专有文件](https://github.com/crdroidandroid/android_device_oneplus_erhai/blob/24633e3fbf51c4b425589b6fd356d436e9dfc527/proprietary-files.txt) · [crDroid 条款](https://crdroid.net/legal) |
| `init_boot.img`、`recovery.img`、native3 OTA 分片 | 由移植作者通过 OTA 发布。`init_boot` 含适配过的 SukiSU 启动组件。固定的 41100 上游源码根目录使用 GPLv3，内核目录使用 GPLv2；单独分发相应二进制须按各自许可提供对应源码、修改说明与必要声明。其他启动内容、Recovery、整份增量仍需分别取得依据。直接取作者发布，复用本教程已校验的成品时无需单独安装新版管理器。[原始发布](https://github.com/thekozugroup/googlebook-pad3-os/releases/tag/native-test-3) · [组件固定版本](https://github.com/thekozugroup/googlebook-pad3-os/blob/eefca437513ee03c3ba53229e41ce0c1a9f20e0e/native_install/source-pins.json) · [SukiSU GPLv3](https://github.com/SukiSU-Nova/SukiSU-Nova/blob/e67b14e6bbbbd3e67f24df658a01d3e73a64159c/LICENSE) · [内核 GPLv2](https://github.com/SukiSU-Nova/SukiSU-Nova/blob/e67b14e6bbbbd3e67f24df658a01d3e73a64159c/kernel/LICENSE) |
| 重建用的旧管理器、Android SDK、RAM 救援包、ColorOS | 旧管理器 40994 用于重现旧 Product，APK 版本与摘要见固定清单。SDK 可按官方条款下载。救援项目的 GPLv2 覆盖原创集成代码，其 NOTICE 单列第三方固件。ColorOS 和同机冷备保留在自己的工作盘上。上述材料各有独立来源。[旧管理器固定清单](https://github.com/thekozugroup/googlebook-pad3-os/blob/c9b46eda9979832b015494d1db2acef543538f76/native_install/source-pins.json) · [SDK 条款及下载](https://developer.android.google.cn/tools/releases/platform-tools?hl=zh-cn) · [救援项目 NOTICE](https://github.com/yzddmr6/onepluspad-2pro-mainline/blob/v0.12.2/NOTICE) |

许可明确且确实用得上的独立组件包括电脑端的 liblz4 1.10.0（库为 BSD-2-Clause，命令行程序通常为 GPL-2.0-or-later）和 erofs-utils 1.9.4（按固定提交的 COPYING 及各文件声明）。需要本地编译时可从原发行版软件仓库或项目源码取得。即使满足这些工具自己的再分发条件，它们也不赋予对输入 ROM 或生成镜像的再分发许可。[liblz4 固定许可](https://github.com/lz4/lz4/blob/v1.10.0/LICENSE) · [erofs-utils 固定许可](https://github.com/erofs/erofs-utils/blob/f36cadb5c563995ab3aa8572a60ed6b721b9557d/COPYING)

## 中国大陆读者的下载入口

- **ADB、fastboot 和 SDK** 可从 Android 开发者中国站进入官方平台工具下载页或 SDK Manager。桌面 Ubuntu 的编译依赖可使用发行版签名的软件源；清华 TUNA 提供 x86 主机镜像和配置说明，需确认包版本符合 Product 配方。[Android 官方中文页](https://developer.android.google.cn/tools/releases/platform-tools?hl=zh-cn) · [清华 TUNA 的 Ubuntu 软件源说明](https://mirrors.tuna.tsinghua.edu.cn/help/ubuntu/)
- **ROM 和救援附件**优先使用各发布者的下载。Google 固定 mica R2 直链已用字节范围请求核对 ZIP 文件头和 7,601,781,259 字节总长，完整下载后仍需核对 SHA-256。GitHub Release 附件可以在有权使用并能正常访问的平台下载，再离线复制至操作电脑。两边核对同一份清单，通常可以省掉大文件重复下载。[Google 固定 R2](https://dl.google.com/device/recovery/mica-user/16560795/recovery.zip) · [native3 两个分片](https://github.com/thekozugroup/googlebook-pad3-os/releases/tag/native-test-3) · [救援附件](https://github.com/yzddmr6/onepluspad-2pro-mainline/releases/tag/v0.12.2)
- **crDroid 旧版**可在 SourceForge 的下载页通过 “Problems Downloading?” 选择项目分发镜像。2026-12-02 实际请求多个镜像，均未取得 10 月 25 日这份指定 ZIP。若已有合法副本，按固定长度及 SHA-256 校验；否则请通过设备项目的支持入口询问授权存档。没有在中国大陆运营商线路上测试上述入口，也未核实这套 ROM 的获授权境内公共镜像。[crDroid 镜像说明](https://crdroid.net/blog/2022-07-03-how-to-use-SourceForge-mirror) · [固定文件记录](https://github.com/crdroidandroid/android_vendor_crDroidOTA/blob/41532a66c0e63aa5d82f7cde1dbb442bfbf1fcce/erhai.json) · [设备支持入口](https://crdroid.net/erhai/13)
