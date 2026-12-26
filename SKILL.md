---
name: kitt-ios-connect
description: >-
  Connect, verify, and keep alive a USB-connected iOS physical device with WebDriverAgent (WDA)
  and go-ios port forwarding (127.0.0.1:8100). Use when connecting an iPhone, checking pairing,
  Developer Mode, UI Automation, Xcode signing readiness, starting/verifying WDA port forwarding,
  or diagnosing why an iOS real-device automation task cannot reach WDA.
metadata:
  version: "1.0.1"
---

# kitt-ios-connect

将 USB 直连的 iOS 真机一键核查并跑通至 WDA `http://127.0.0.1:8100` 就绪状态，为上层真机浏览与业务点检提供稳定的底层通道。

> **使用前提**：**仅支持 macOS**（依赖 Xcode、`devicectl` 与 macOS 钥匙串签名）。本 Skill 只负责把 `127.0.0.1:8100` 通道连通，不包含 App 点击、滑动、截图能力。首次配置请先按 [references/setup.md](./references/setup.md) 完成 0→1 准备。

## 适用场景

- 真机自动化任务启动前做环境体检（`doctor`）与 WDA 端口验活（`status` / `ensure`）。
- 首次接入新 iPhone 或 7 天免费证书过期续签后的排障。
- 诊断 `devicectl` / `go-ios` / 端口转发 / 开发者模式 / UI 自动化模式问题。

## 快速命令

按本 Skill 实际安装目录定位 `scripts/ios_connect.py`（常见为 `~/.agents/skills/kitt-ios-connect`，若装在其他目录请先替换 `SCRIPT`）：

```bash
SCRIPT=<本 skill 安装目录>/scripts/ios_connect.py

# 1. 全量只读体检（不加 --json 输出面向新手的中文摘要；加 --json 输出结构化报告）
python3 "$SCRIPT" doctor
python3 "$SCRIPT" doctor --json

# 2. 快速探测 WDA 是否 ready
python3 "$SCRIPT" status --json

# 3. 确保 go-ios 8100 端口转发在运行并验活 WDA（未就绪时返回阻塞码、恢复建议与日志尾部）
python3 "$SCRIPT" ensure
python3 "$SCRIPT" ensure --json
```

常用参数：`--udid <UDID>`、`--port 8100`、`--host 127.0.0.1`、`--developer-dir /Applications/Xcode.app/Contents/Developer`。

常见阻塞码（`blocker`）：`unsupported_os`（非 macOS）、`go_ios_missing`（缺 `go-ios` / `npm`）、`device_not_found`（未检测到 USB 真机）、`forward_exited`（转发启动即退出）、`wda_not_responding`（WDA 未响应）。

## 标准排障顺序

1. **宿主机与 SDK**：确认运行在 **macOS** 且存在匹配真机 iOS 版本的完整 Xcode（仅 Command Line Tools 不可用；多份 Xcode 可用 `--developer-dir` 指定）。
2. **工具依赖**：确认已安装 Node.js/npm 与 `go-ios`（`npm install -g --allow-scripts=go-ios go-ios`）。
3. **真机基础状态**：USB 数据线连接、信任此电脑（`paired`）、保持解锁与常亮。
4. **开发者模式 & UI 自动化**：真机「设置 → 隐私与安全性 → 开发者模式」开启并重启；「设置 → 开发者 → 启用 UI 自动化」打开。
5. **签名与首次信任**：获取官方 `WebDriverAgent` 工程并在 Xcode 打开 `WebDriverAgent.xcodeproj`，为 `WebDriverAgentLib` 与 `WebDriverAgentRunner` 勾选自动签名、选择 Team，**修改 `WebDriverAgentRunner` Bundle ID**（免费个人账号必做）；首次装包后在手机「设置 → 通用 → VPN 与设备管理」信任开发者证书。
6. **端口转发与验活**：`ios forward 8100 8100 --udid=<UDID>` 后请求 `http://127.0.0.1:8100/status`，确认 `"ready": true`。

完整 0→1 首配步骤见 [references/setup.md](./references/setup.md)，常见错误与恢复步骤见 [references/troubleshooting.md](./references/troubleshooting.md)。

## 安全边界

- 只读核查与端口转发，不读取、不输出、不写入任何 Apple ID 密码、私钥、Token 或 Cookie。
- 涉及 Xcode GUI 钥匙串签名或弹窗确认时，若无图形会话权限则停止并明确提示人工操作，禁止绕过系统安全校验。
