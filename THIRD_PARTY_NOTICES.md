# 第三方组件与许可证说明

本仓库不包含以下项目的源代码或二进制文件（除特别注明外），仅通过调用、补丁或文档引用它们。

| 组件 | 用途 | 许可证 / 说明 |
|---|---|---|
| [bkerler/mtkclient](https://github.com/bkerler/mtkclient) | MTK BROM 读写分区、`da seccfg unlock`、备份/刷机 | GPL-3.0，未修改，不随本仓库分发 |
| [shj4588/LDY-B5_XiaoZhi_Client](https://github.com/shj4588/LDY-B5_XiaoZhi_Client) V1.0.2-R2 | 小智 Android 客户端基础（MT8167 / Android 8.1 适配） | 上游仓库**未声明 LICENSE**，默认保留所有权利。本仓库只提供 `xiaomao/patches/cc6-xiaomao.patch` 与构建说明，不分发上游源码与 APK |
| [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) | 离线中文关键词唤醒（KWS） | Apache-2.0，经 LDY 客户端 `libs/sherpa-onnx-classes.jar` 与 `jniLibs` 使用 |
| [xiaozhi-esp32](https://github.com/78/xiaozhi-esp32) / xiaozhi.me | 小智协议与官方云端服务 | 官方服务为第三方托管服务；设备需自行在 xiaozhi.me 绑定；可替换为自建 `xiaozhi-esp32-server` |
| [apktool](https://github.com/iBotPeaches/Apktool) | APK 解包/重打包（早期适配用） | Apache-2.0 |
| [uber-apk-signer](https://github.com/patrickfav/uber-apk-signer) | APK 对齐与签名 | Apache-2.0 |
| [R8 / D8](https://r8.googlesource.com/r8) | Java 字节码转 dex | BSD-3-Clause |
| Android SDK `aapt2`、`android.jar` | 资源编译与打包 | Android SDK License（Google） |
| Eclipse Temurin JDK 17 | 编译运行环境 | GPL-2.0 with Classpath Exception |

## 原厂内容声明

以下内容归阿里巴巴及相关权利人所有，**本仓库不包含、不分发**：

- 天猫精灵 CC6 官方固件（`cc6-6.1.8-RS-20220413.1612.zip` 及解包产物）
- 原厂 `system` / `vendor` / `boot` / `lk` / `seccfg` 等分区镜像与整机备份
- 原厂 App（GenieLauncher、优酷系 App 等）
- 天猫精灵商标、唤醒词资源与云服务

请勿将上述内容提交到公开仓库。
