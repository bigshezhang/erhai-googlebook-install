# 检查 C.35 的 super 空间

沿用主教程中的 `GUIDE` 和 `WORK`。在第一次写入前，用**这台平板、这次安装前**的完整原始 `super.img` 运行。镜像按字节冷备并已独立校验；如果使用了压缩归档，先在仓库外解压。Python 3 工具仅读取文件头里的 LP 分区表。

```sh
python3 -B "$GUIDE/tools/check_layout.py" "$WORK/pad-rescue/stock/super.img"
```

退出码为 0 表示 C.35 的起始容量、分组限额与空间模拟通过。其他结果请停止。若备份后启动了会更新系统的 Android、更换了活动槽或做过分区操作，重新获取并核验当前冷备。快照是否空闲要在实际安装时另查。LP 表本身无法证明当前活动槽、设备身份、固件版本或备份的数据区完整。

### 工具如何计算

- 读取 A、B 两份 LP 的几何、主副本和校验和。限定本教程覆盖的 C.35 格式、单个 `super`、七个目标的 C.35 初始大小，以及准备删除的 `my_preload_a` 的分组和容量。C.35 全量 OTA 的 manifest 可作前七项和组限额的独立对照。`my_preload_a` 要以设备上实际分配为准。
- 在 A 表内先缩小 `system_ext_a`、`vendor_a`、`odm_a`、`vendor_dlkm_a` 和 `system_dlkm_a`，再移除 `my_preload_a`，最后为 `product_a`、`system_a` 扩容。其余逻辑分区和已有 COW 区段全部视为占用。组限额和物理区段必须同时够用。模拟按 1 MiB 对齐，不依赖分区末尾的碎片。设备实际分配的区段可能略有不同。[AOSP liblp 分配器](https://android.googlesource.com/platform/system/core/+/a3b721a32242006b59cb12bd62c9133632af3a2d/fs_mgr/liblp/builder.cpp)
- B 表用于计算七张镜像可能覆盖多少 B 槽引用的物理空间；同一物理区段可以在 A、B 两份表中分别出现。切到 B 不构成回退方案。完整冷备覆盖 A、B 两套映射及共享的数据区段。[AOSP LP 磁盘结构](https://android.googlesource.com/platform/system/core/+/a3b721a32242006b59cb12bd62c9133632af3a2d/fs_mgr/liblp/include/liblp/metadata_format.h)

### 在 OPD2413 上有哪些证据

512 GB 型号的原厂布局与历史安装布局具有相同的 `super` 起止位置。`userdata` 位于单独的 GPT 分区，扩大或缩小它都不会增加 `super` 的空间。单系统安装使用现有 `userdata` 容量，后续格式化会清除其中内容。

同版 C.35 的真实冷备 LP 主副本均通过校验。完整表含额外的 `system_dlkm_oki` 和 `system_dlkm_ogki` 分配（A、B 各自带槽后缀），此前 Android 的 `lpdump` 文本没有展示这两项。保留它们后，按上述顺序模拟余约 766 MiB，七张写入镜像的模拟区段与 B 表重叠约 4.29 GiB。这些数值描述一次样本；其他设备应运行工具检查自身冷备。历史安装成功时设备已有额外分区，保留原厂大容量 `userdata` 的全新安装仍待实机验收。
