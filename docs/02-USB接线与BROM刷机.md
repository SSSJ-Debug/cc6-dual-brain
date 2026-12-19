# CC6 主板 USB 测试点接线 + BROM 刷机

> **说明**：本文是 2026-12-09 的接线与早期 BROM 探索记录，其中「改 system/prop.default」是当时未落地的设想。
> 最终采用并验证通过的方案是 **只改 boot ramdisk（init.rc + 守护脚本）**，不改 system；完整流程见 `03-复现指南.md`。

板子丝印：`WBT520_MT8167S_MAIN_V1.3  2021-06-20`
主控：MT8167S（屏蔽罩下），存储：eMMC

---

## 一、结论：那不是串口，是 USB

左侧边缘中部那组焊盘，丝印从上到下：

```
GND
DP      ← USB D+
DM      ← USB D-
GND
VCC
```

**DP / DM 就是 USB 2.0 的 D+ / D-。这是 USB OTG 测试点，不是 UART（UART 会是 TX/RX）。**

这比串口强得多：
- 串口只能进 console shell（还要看有没有 root shell）
- **USB 能进 MTK BROM，MT8167S 的 BROM 不校验签名，可以读写全部分区、刷 boot、关 verity、直接 root**

---

## 二、接线（先测，再焊）

### 第 1 步：万用表测 VCC

DC 电源插上（正常 12V 供电），万用表直流档：

- 黑笔接 `GND`，红笔接 `VCC`
- **读数是 5V** → VCC 是 5V 轨。再判断方向：断电后测 VCC 对 GND 电阻，如果几十 kΩ 以上，多半是**输入/双向**；如果接近 0，是输出
- **读数是 0V** → VCC 是悬空的，可能只在 USB 模式下才使能

### 第 2 步：焊线

剪一根 USB 线（A 口那头插电脑），四根线对应：

| USB 线 | 颜色 | 焊到主板 |
|---|---|---|
| VBUS 5V | 红 | `VCC` |
| D- | 白 | `DM` |
| D+ | 绿 | `DP` |
| GND | 黑 | `GND`（两个 GND 任选一个，或两个都焊更稳） |

**焊盘很小，用 0.1mm 漆包线或细飞线，烙铁 300℃ 左右，先上锡再点焊，别拖太久（这些点附近有走线）。**

### 第 3 步：先试「正常开机 + USB」

1. DC 正常供电，USB 插电脑
2. 电脑上 `ls /dev/cu.*` 看有没有新串口（一般不会有，这是 USB 不是串口）
3. `adb devices` 看有没有设备

**如果 `adb devices` 能看到设备** → 说明 adbd 已经在跑，直接进系统（下一步给命令）。
**如果看不到** → 正常，正式版 `adb_enabled=0`，adbd 没启动。走 BROM。

---

## 三、进 BROM

MT8167S 进 BROM 的三种方式，按顺序试：

### 方式 1：按键法（最简单）
1. 拔掉 DC 和 USB
2. **按住机身「静音键」+「开机键」不放**
3. 插上 USB（电脑那头）
4. 保持按住 2~3 秒，然后松手
5. 电脑上看 `system_profiler SPUSBDataType | grep -i mediatek` 或 `lsusb`

### 方式 2：只插 USB 不按键
mtkclient 的 BROM 检测很宽松，很多 MT8167 板子**断电后直接插 USB 就进 BROM**（preloader 没锁）。先试这个。

### 方式 3：短接法（前两个都不行）
- 短接 eMMC 的 **CLK 脚到 GND**，然后插 USB，识别后松开
- 或者找板子上的 `KCOLO` / `BROM` 测试点短接（这块板照片上没看到明确丝印，需要放大找）

**识别成功的标志**（电脑 终端）：
```
$ system_profiler SPUSBDataType | grep -A3 -i "mediatek\|MTK"
```
能看到 `MediaTek Inc. MT65xx Preloader` 或 `MT8167` 之类的设备。

---

## 四、mtkclient 刷机命令

工作目录：`~/tools/mtkclient`

```bash
cd ~/tools/mtkclient

# 1. 先确认能连上（只读，不动任何东西）
python3 mtk.py printgpt

# 2. 备份 boot 和 vbmeta（关键，先备份再动手）
python3 mtk.py r boot,vbmeta boot_stock.img,vbmeta_stock.img

# 3. 关 verity（改 system 前必须做）
python3 mtk.py da vbmeta 3

# 4. 读 system（1.5GB，几分钟）
python3 mtk.py r system system_stock.img

# 5. 改完写回
python3 mtk.py w system system_patched.img

# 6. 重启
python3 mtk.py reset
```

### 要改什么

**方案 A（推荐，改 system 的 prop.default）：**

读出的 `system_stock.img` 是 ext4，挂载后改 `/etc/prop.default`，加四行：

```
persist.sys.usb.config=adb
persist.adb.tcp.port=5555
ro.adb.secure=0
ro.debuggable=1
```

写回后重启，adbd 会：
1. 读 `persist.sys.usb.config=adb` → init `start adbd`
2. 读 `persist.adb.tcp.port=5555` → 监听 TCP 5555
3. `ro.adb.secure=0` → 不需要授权

然后 `adb connect 192.168.1.50:5555` 直接进。

**方案 B（改 boot ramdisk）：**

boot 只有 16MB，读写快。解包 ramdisk（`~/cc6-work/unpack/ramdisk.cpio.gz` 已有），改 `default.prop` 加同样四行，重打包写回。

但 `persist.*` 属性在 ramdisk 的 default.prop 里设置，可能被 `UsbDeviceManager` 覆盖，不如方案 A 稳。

---

## 五、风险与回滚

- **先备份 `boot_stock.img` / `vbmeta_stock.img` / `system_stock.img`，出问题能刷回**
- BROM 模式刷机不校验签名，写错了也能再进 BROM 重刷，不会变砖（除非写坏 preloader）
- **不要动 preloader 分区**
- 关 verity（`da vbmeta 3`）后，如果 system 改坏，开机可能卡 logo，但 BROM 还能进，重刷即可

---

## 六、板子其他信息

- 主控：MT8167S（屏蔽罩下）
- eMMC：屏蔽罩内方形芯片
- 右侧丝印：`WBT520_MT8167S_MAIN_V1.3  2021-06-20`
- 右下角有 `VBUS` 丝印（DC 输入附近）
- 左下角 `VCC` 丝印（DC 输入）
- 板上有多处大圆环焊盘（螺丝固定孔/接地）

---

# 七、到货后量线序（万用表操作，2026-12-09 补）

## 买了什么

| 件 | 规格 | 作用 |
|---|---|---|
| USB 公头转杜邦线 | 4P **母头**（4 孔） | 插电脑 |
| 杜邦线 | 40P 彩色排线，**公对公**（两头针） | 撕 4 根做桥接 |
| pogo pin 烧录夹 | 单排 **1.25mm 4P**（丝印标 1.27，同物） | 夹主板焊盘 |
| 防静电手环 | — | 拆板/夹焊盘时戴 |

**链路**：夹子(母头) → 杜邦公对公(针-针) → USB转杜邦(母头) → USB公头 → 电脑

## 量线序（万用表通断档/蜂鸣档）

**目的：搞清楚「USB 公头哪个触点」最终通到「夹子哪个探针」，中间转了两道，颜色完全不可信（40P 排线是彩虹色，不是红黑绿白）。**

### 步骤

1. **万用表调到通断档**（蜂鸣档，两支表笔碰一下会叫）
2. **先量 USB 转杜邦线**：一支笔戳 USB 公头里面的金属片（A 口从正面看，4 个触点从左到右），另一支笔逐个试 4 个杜邦孔，记下哪个孔通
3. **再量杜邦公对公**：每根线两头各戳一下，确认这根线是通的，并且记住这根线是什么颜色
4. **最后量夹子**：一支笔戳夹子的探针（顶针），另一支笔戳夹子尾部的杜邦孔，确认探针对应哪个孔、什么颜色
5. **串起来复核**：把三段插好，从 USB 公头触点一路量到夹子探针，确认最终对应

### 必须得到的对应表

| 夹子探针（从上到下） | 主板丝印 | 最终要通到 USB 的 |
|---|---|---|
| 第 1 个 | `DP` | D+ |
| 第 2 个 | `DM` | D- |
| 第 3 个 | `GND` | GND |
| 第 4 个 | `VCC` | VBUS 5V |

**USB A 口触点定义**（公头，金属面朝上、从左到右）：
`VBUS(红) / D-(白) / D+(绿) / GND(黑)`

**VCC 和 GND 接反 = 直接烧板。这一条量三遍。**

## 夹上去之后、插电脑之前

万用表量**夹子 VCC 探针 与 GND 探针之间**的电阻：

- **几百欧以上** → 正常
- **接近 0 欧** → 短路，夹子歪了（pogo pin 偏位压到相邻焊盘），重新夹

确认不短路，再插电脑。

## 插上电脑之后

```bash
cd ~/tools/mtkclient
python3 mtk.py printgpt
```

能打印出分区表 = BROM 通了。接着：

```bash
python3 mtk.py r boot,vbmeta boot_stock.img,vbmeta_stock.img   # 先备份
python3 mtk.py da vbmeta 3                                      # 关 verity
```

## 进不去 BROM 时依次试

1. 只插 USB 不按键
2. 按住「静音键」+「开机键」不放，插 USB，保持 2~3 秒
3. 短接 eMMC CLK 到 GND，插 USB，识别后松开

电脑上确认识别：

```bash
system_profiler SPUSBDataType | grep -A3 -i "mediatek\|MTK"
```

*2026-12-09 补记*
