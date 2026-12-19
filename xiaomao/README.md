# 小猫同学（小智 Android 客户端）CC6 定制

基于上游 [`shj4588/LDY-B5_XiaoZhi_Client`](https://github.com/shj4588/LDY-B5_XiaoZhi_Client) 的 `V1.0.2` 分支（V1.0.2-R2，versionCode 73）。
选择它是因为它本身就是给 MT8167 + Android 8.1 + API 27 的带屏音箱写的：sherpa-onnx 离线中文 KWS、官方小智 OTA/WSS、前台服务保活、四麦 HAL 打不开时自动回退 `AudioRecord`。

> 上游仓库**没有 LICENSE 文件**（默认保留所有权利）。因此本仓库**不重新分发上游源码和 APK**，只提供补丁与构建说明；使用前请自行确认上游条款。

## 我们的改动（`patches/cc6-xiaomao.patch`）

| 文件 | 改动 |
|---|---|
| `AndroidManifest.xml` | 应用名「小智」→「小猫」、「小智设置」→「小猫设置」；删除 `CATEGORY_HOME` 与 `CATEGORY_DEFAULT`（不抢原厂桌面）；`BootReceiver` 改 `enabled=false`（不开机自启，不抢麦）；保留 LAUNCHER |
| `src/.../ConvOverlay.java`（新增） | 左下角对话气泡：`TYPE_APPLICATION_OVERLAY`，420×164，位置 `(8,308)`；自绘橘猫头（眨眼/摇头/说话张嘴/聆听声波）+ 状态（在听/在想/在说）+ 两行对话（你：… / 小猫：…）+ 右上角「结束」按钮；**长按左下角猫头 0.9 秒**会结束本次会话并打开 `com.cc6.adbfix`（气泡外观无多余按钮）；会话结束显示「对话结束」1.5 秒后自动移除；平时不挂载 |
| `src/.../ScreenUI.java` | 主界面**长按空白/时钟区域**打开 `com.cc6.adbfix`（无可见按钮） |
| `src/.../SessionController.java` | 新增 `endSessionByUser()`：停 TTS、`ws.close("user-end")`、回 IDLE，不静音不杀服务 |
| `src/.../Ldyb5ClientService.java` | `onCreate` 调 `ConvOverlay.start(this)`，`onDestroy` 调 `ConvOverlay.stop()` |
| `src/.../SettingsUI.java` | 「其他」区、退出按钮前插入「ADB 急救（ADB 命令连不上时点这里）」，点击 `getLaunchIntentForPackage("com.cc6.adbfix")` |

## 应用补丁

```bash
git clone --depth 1 -b V1.0.2 https://github.com/shj4588/LDY-B5_XiaoZhi_Client.git
cd LDY-B5_XiaoZhi_Client
git apply /path/to/xiaomao/patches/cc6-xiaomao.patch
```

## 构建

需要：JDK 17（或 11+）、Android SDK 的 `android.jar`（API 27 或更高）、`aapt2`、R8 9.x。

准备一个 SDK 目录（可用环境变量 `SDK` 指定）：

```
$SDK/
├── android.jar      # API 27
├── r8.jar           # R8 9.x（旧版 R8 对 JDK17 编译产物可能报内部错误）
├── bin/aapt2        # 或 $SDK/aapt2
```

```bash
cd LDY-B5_XiaoZhi_Client
SDK=/path/to/sdk bash /path/to/xiaomao/build.sh
# 产物：/tmp/cc6-xiaomao-build/xiaomao.apk
```

脚本流程：`aapt2 compile` → `aapt2 link`（生成 R.java / base.apk）→ `javac -source 8 -target 8` → `jar` → `D8`（除 `orgjson.jar` 外的所有 `libs/*.jar` 一起 dex）→ 把 `classes.dex` 与 `lib/armeabi-v7a/*.so` 追加进 base.apk → `jarsigner`（用 `debug.keystore`）。

## 安装与授权

```bash
adb install -r /tmp/cc6-xiaomao-build/xiaomao.apk
adb shell 'pm grant cn.workbuddy.ldyb5app android.permission.RECORD_AUDIO'
adb shell 'appops set cn.workbuddy.ldyb5app SYSTEM_ALERT_WINDOW allow'
```

CC6 上四麦 HAL（`libUni4micHalJNI`）打不开 `/dev/snd/pcmC0D0c`，客户端会自动回退 `AudioRecord(VOICE_COMMUNICATION)`，无需处理。

## 设备端配置

改 `shared_prefs`（不要改 APK）：

```bash
adb shell 'am force-stop cn.workbuddy.ldyb5app'
```

`/data/data/cn.workbuddy.ldyb5app/shared_prefs/ldyb5app.xml` 需要包含：

```xml
<string name="wake_word">小猫同学</string>
<boolean name="continuous_chat" value="true" />
<boolean name="island_on" value="false" />
```

改完修属主和 SELinux 标签（uid 用 `dumpsys package cn.workbuddy.ldyb5app | grep userId=` 确认，一般为 10042）：

```bash
P=/data/data/cn.workbuddy.ldyb5app/shared_prefs/ldyb5app.xml
adb shell "chown 10042:10042 $P; chmod 660 $P; chcon u:object_r:app_data_file:s0:c512,c768 $P"
```

回声闸门调参（让 TTS 结束后更快重新开麦）：

```bash
adb shell 'cd /data/data/cn.workbuddy.ldyb5app/files
  echo 700 > echoholdms700; echo 4 > echoframes4
  chown 10042:10042 echoholdms700 echoframes4
  chmod 644 echoholdms700 echoframes4
  chcon u:object_r:app_data_file:s0:c512,c768 echoholdms700 echoframes4'
```

日志确认：

```
KwsEngine ready ... wakeWord=小猫同学 [custom:x iǎo m āo t óng x ué @小猫同学]
conv cfg ... echoGate=8000/4f/hold700ms/max4000ms
```

## 使用

- 喊「**小猫同学**」→ 左下角气泡弹出，应一声后直接说问题；之后可连续追问。
- 说「**结束聊天**」「**不聊了**」或点气泡右上角「**结束**」→ 会话关闭，气泡显示「对话结束」1.5 秒后消失，服务继续后台待命。
- **ADB 修复入口（无悬浮球、无多余按钮）**：
  1. 喊「小猫同学」弹出气泡 → **长按左下角猫头 0.9 秒** → 打开 ADB 急救页并自动重启 adbd。
  2. 打开小猫主界面 → **长按空白/时钟区域**。
  3. 小猫设置最底部「ADB 急救（ADB 命令连不上时点这里）」。
- 回原厂：原厂语音不受影响；两个唤醒词同时监听。
- 首次使用需在 [xiaozhi.me](https://xiaozhi.me) 用 6 位激活码绑定设备并配置人设/模型/音色。

## 注意

- 唤醒词不要用 2 个字的「小猫」：实测喊「天猫精灵」时会误触发（同含 `māo` 音）。4 字「小猫同学」互不误触。
- 半双工：小猫说话期间不收音（防回声自问自答），等它说完再追问。
- 设置页暗门：小猫界面空白处 5 秒内连点 5 下进入「小猫设置」。
