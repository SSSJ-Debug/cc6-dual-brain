# 天猫精灵 CC6「双脑」改造：保留原厂天猫精灵 + 外挂小智同学

> 把一台天猫精灵 CC6（AILABS_S4A02 / MT8167S / Android 8.1）拿到 **WiFi ADB root**，保留原厂桌面与原厂语音不动，同时常驻一个开源小智（xiaozhi）语音客户端「小猫同学」。
>
> 最终效果：喊「**天猫精灵**」走原厂语音；喊「**小猫同学**」唤醒小智，左下角弹出小猫对话气泡；说「结束聊天 / 不聊了」或点气泡上的「结束」自动收起。重启不掉 ADB，开机第一屏不再显示 Orange State 警告。

本项目是**改造记录 + 可复现的补丁与源码**，不是官方固件，也不包含任何阿里原厂固件、分区备份或账号信息。

---

## 1. 这是不是「全部自己研发」？

不是从零造轮子。整套方案建立在几个成熟开源项目之上，**我们的原创部分集中在逆向、刷机链路、root 自愈、去警告、UI 与双唤醒适配**：

| 部分 | 来源 | 说明 |
|---|---|---|
| 进 MTK BROM、备份分区、解锁 seccfg、刷 boot | [`bkerler/mtkclient`](https://github.com/bkerler/mtkclient)（GPL-3.0） | 第三方工具，未修改，本仓库不包含其代码 |
| 小智 Android 客户端本体 | [`shj4588/LDY-B5_XiaoZhi_Client`](https://github.com/shj4588/LDY-B5_XiaoZhi_Client) V1.0.2-R2 | 上游仓库未声明 LICENSE；本仓库**只发布针对它的 diff 补丁与增量源码**，不重新分发上游源码或 APK |
| 离线中文唤醒词 | sherpa-onnx（Apache-2.0，随 LDY 客户端内置） | 第三方库 |
| 小智云端服务 | `api.tenclass.net` / xiaozhi.me（第三方服务） | 非本项目，需自行注册并绑定设备 |
| 构建工具 | apktool、uber-apk-signer、R8、aapt2、Temurin JDK | 各自许可证，见 `THIRD_PARTY_NOTICES.md` |
| **逆向分析与结论**（六扇门封死、WAFT、OTA 签名、adbd 属性等） | **本项目原创** | 见 `docs/01-逆向分析笔记.md` |
| **boot ramdisk 补丁 + 自愈守护 `cc6_guard.sh`** | **本项目原创**（MIT） | `tools/patchboot.py`、`tools/patchboot5.py` |
| **LK Orange State 警告补丁（4 字节）** | **本项目原创**（MIT） | `tools/patch_lk_orange.py` |
| **ADB 急救 App**（`com.cc6.adbfix`） | **本项目原创**（MIT） | `adbfix/` |
| **小猫对话气泡 `ConvOverlay`（长按猫头打开修复页）+ 结束会话接口 + 主界面/设置页入口** | **本项目原创**（MIT） | `xiaomao/patches/cc6-xiaomao.patch` |
| **双唤醒常驻方案与实测**（原厂 + 小智同时监听、回声闸门调参） | **本项目原创** | 见 `docs/03-复现指南.md` |

> 结论：**约 70% 的「让它能跑起来」来自现成开源项目，核心难点（逆向、root 加固、去警告、气泡 UI、双唤醒共存）是本项目自己做的。** 我们改了 LDY 客户端 5 个文件（其中 1 个新增文件），没有重写客户端。

---

## 2. 目录结构

```
.
├── README.md
├── LICENSE                     # 本项目原创代码：MIT
├── THIRD_PARTY_NOTICES.md      # 第三方组件与许可证说明
├── docs/
│   ├── 01-逆向分析笔记.md       # 完整逆向过程（已脱敏）：为什么纯网络走不通、ADB 总闸、WAFT、OTA 签名、adbd 反编译等
│   ├── 02-USB接线与BROM刷机.md  # 拆机、主板 USB 测试点线序、BROM 进法、早期记录
│   ├── 03-复现指南.md           # 从零到双唤醒的最终可复现流程（推荐先看这篇）
│   └── 04-脱敏与发布清单.md     # 脱敏了什么、哪些东西绝对不能上传 GitHub
├── tools/
│   ├── patchboot.py            # cpio newc 解析/打包 + 早期 boot 补丁
│   ├── patchboot5.py           # 最终版 boot 补丁（v5：root adbd + 守护 + 急救请求 + 小猫保活）
│   ├── patch_lk_orange.py      # LK 去 Orange State 警告（4 字节补丁，带 MD5/字节校验）
│   └── cc6shot.sh              # 通过 /dev/graphics/fb0 截屏（CC6 的 screencap 不可用）
├── adbfix/                     # ADB 急救 App 源码（com.cc6.adbfix，v1.2）
│   ├── MainActivity.java
│   ├── AndroidManifest.xml
│   └── build.sh
└── xiaomao/                    # 「小猫同学」客户端定制（基于 LDY-B5 V1.0.2-R2）
    ├── README.md               # 如何给上游打补丁、编译、安装、配置唤醒词
    ├── build.sh
    └── patches/
        └── cc6-xiaomao.patch   # 改名/去 HOME/禁自启 + 设置页急救入口 + 对话气泡 + 结束会话
```

---

## 3. 最终实现清单（已实测）

设备：天猫精灵 CC6，型号 `AILABS_S4A02`，MT8167S，Android 8.1（API 27），固件 `6.1.8-RS-20220413.1612`。**其他固件/型号未验证，分区偏移可能不同。**

| 能力 | 做法 | 验证 |
|---|---|---|
| 拿到 root | BROM `da seccfg unlock` + 改 boot ramdisk `init.rc`，让 `adbd` 以 root 身份监听 TCP 5555 | `adb connect <IP>:5555` → `uid=0(root)` |
| ADB 不掉线 | ramdisk 内置 `cc6_guard.sh`：每 2s 检查 adbd/5555/6 个属性，掉线自动重启；30s 校验 `adb_keys`，内嵌公钥自动补回 | 连续 10 次重启、`kill -9 adbd`、删除 `adb_keys` 均自愈 |
| 防 OTA 覆盖 | `cmd package suspend --user 0 com.alibaba.ailabs.genie.osupdate` | 更新包已挂起 |
| 急救入口 | `ADB 急救` App 写 `/sdcard/.cc6_adb_fix.req`，root 守护执行重启 adbd 并写 `.result`；入口在**气泡左下角猫头长按 0.9 秒**、小猫主界面长按空白处、小猫设置最底部（无悬浮球、无多余按钮） | 点击后数秒 ADB 恢复 |
| 去开机警告 | 改 `lk` / `lk2` 的 boot-state 分发函数直接返回 0，只动 4 字节 | 开机无三行黑字，快约 5 秒；`verifiedbootstate=orange` 不变 |
| 小智客户端 | LDY-B5 V1.0.2-R2 改「小猫」：去 `CATEGORY_HOME`、关 BootReceiver、保留 LAUNCHER | 不抢原厂桌面、不自启 |
| 唤醒词 | `shared_prefs/ldyb5app.xml` 的 `wake_word=小猫同学`（2~8 汉字，客户端自动转拼音） | KWS 日志确认；避免 2 字「小猫」被「天猫精灵」误触 |
| 双唤醒共存 | Android 8.1 允许多路录音：原厂 `XEGNLocalEngine` 与小猫 `AudioRecord` 同时拿麦 | 喊「天猫精灵」只起原厂，喊「小猫同学」只起小猫 |
| 对话气泡 | 新增 `ConvOverlay.java`：会话期间左下角 420×164 悬浮窗，橘猫头动画 + 状态 + 两行对话 + 「结束」按钮；结束停留 1.5s 自动收起 | 真机实测弹出/收起/点击结束 |
| 连续对话提速 | `continuous_chat=true`；回声闸门调到 `hold=700ms + 4 帧`（`files/echoholdms700`、`files/echoframes4`） | TTS 停后约 0.8~1.1s 可接话，无自问自答 |
| PCDN 清理（可选） | 无独立挖矿程序，是优酷系 3 个 App 内置 SDK；`cmd package suspend --user 0` 挂起三个包 | 见 `docs/01` 第 14 节 |

---

## 4. 快速导航

1. **只想看结论和原理** → 读 `docs/01-逆向分析笔记.md`（第 13~19 节是最终落地部分）。
2. **想自己复刻一台** → 按 `docs/03-复现指南.md` 从头做；接线细节看 `docs/02-USB接线与BROM刷机.md`。
3. **想改小猫** → 看 `xiaomao/README.md`，对上游仓库 `git apply patches/cc6-xiaomao.patch`。
4. **想改 ADB 急救** → 看 `adbfix/` 和 `adbfix/build.sh`。
5. **准备 push 到 GitHub** → 先读 `docs/04-脱敏与发布清单.md`，确认没有把固件/备份/密钥/log 带进去。

---

## 5. 风险与免责声明

- 本改造需要**拆机**并焊接主板上的 USB 测试点（DP/DM/GND/VCC），操作不当会损坏硬件；刷错 `lk` 或 `boot` 会导致不开机，需要重新焊线进 BROM 救砖。
- 修改 bootloader 解锁状态、关闭开机校验提示，会**失去保修**并降低设备安全性；请只对自己拥有的设备操作。
- 原厂固件、系统 APK、优酷系 App、天猫精灵商标与云服务均归阿里巴巴及相关权利人所有；**本仓库不包含、也不分发这些内容**，请不要把官方固件 zip、分区备份、带个人数据的镜像上传到公开仓库。
- 小智官方服务 `api.tenclass.net` / xiaozhi.me 是第三方服务，可用性、资费与隐私政策以其官方说明为准；也可以改用自建的 `xiaozhi-esp32-server`。
- 本项目仅供个人学习、研究与设备改造参考；因操作导致的设备损坏、数据丢失或账号问题由操作者自行承担。

---

## 6. License

- 本项目原创代码与文档：**MIT**（见 `LICENSE`）。
- `xiaomao/patches/` 是对第三方项目 `shj4588/LDY-B5_XiaoZhi_Client` 的修改补丁，补丁本身以 MIT 提供，但使用前提是遵守上游项目的条款（上游仓库当前未声明 LICENSE，默认保留所有权利，请自行确认）。
- 其他第三方组件见 `THIRD_PARTY_NOTICES.md`。
