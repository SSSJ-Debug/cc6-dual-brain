# ADB 急救（com.cc6.adbfix）

CC6 上 ADB 连不上时的兜底入口。普通 App 没有 `su`，所以它**不直接操作 adbd**，只做三件事：

1. 往 `/sdcard/.cc6_adb_fix.req` 写请求文件；root 守护 `cc6_guard.sh` 看到后 `stop/start adbd` 并补齐 `adb_keys`，成功后写 `/sdcard/.cc6_adb_fix.result`。
2. App 读取 `.result` 的修改时间判断成功，显示本机 WiFi IP 与 `adb connect <ip>:5555`。
3. 提供「打开小猫（小智）」和「退出（回到桌面）」按钮。

## 界面

- 标题：ADB 急救 · 小猫开关
- 按钮 1：一键开启 / 修复 ADB
- 按钮 2：打开小猫（小智）
- 按钮 3：退出（回到桌面）

打开页面（`onResume`）会自动触发一次自检，ADB 会短暂重启几秒。

## 构建

```bash
chmod +x build.sh
SDK=~/Android/Sdk ./build.sh
adb install -r /tmp/cc6-adbfix-build/adbfix.apk
```

没有 Gradle 依赖；`minSdk 21 / targetSdk 22`，使用系统默认图标。

## 入口

原厂「应用」页是云端商店，不显示侧载 App；语音也不认侧载应用名。入口在「小猫设置」最底部（见 `xiaomao/README.md`），也可通过 `adb shell am start -n com.cc6.adbfix/.MainActivity` 或 `genie://com.alibaba.genie.proxy/launch?pkg=com.cc6.adbfix` 打开。
