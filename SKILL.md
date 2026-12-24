---
name: kitt-ios-connect
description: >-
  Connect, verify, and keep alive a USB-connected iOS physical device with WebDriverAgent (WDA)
  and go-ios port forwarding (127.0.0.1:8100). Use when connecting an iPhone, checking pairing,
  Developer Mode, UI Automation, Xcode signing readiness, starting/verifying WDA port forwarding,
  or diagnosing why an iOS real-device automation task cannot reach WDA.
metadata:
  version: "1.0.0"
---

# kitt-ios-connect

将 USB 直连的 iOS 真机一键核查并跑通至 WDA `http://127.0.0.1:8100` 就绪状态，为上层真机浏览与业务点检提供稳定的底层通道。

## 适用场景

- 真机自动化任务启动前做环境体检（`doctor`）与 WDA 端口验活（`status` / `ensure`）。
- 首次接入新 iPhone 或 7 天免费证书过期续签后的排障。
- 诊断 `devicectl` / `go-ios` / 端口转发 / 开发者模式 / UI 自动化模式问题。

## 快速命令

```bash
SCRIPT=~/.agents/skills/kitt-ios-connect/scripts/ios_connect.py

# 1. 全量只读体检（Xcode / go-ios / 真机配对与解锁 / 开发者模式 / 签名证书 / 8100 转发与存活）
python3 "$SCRIPT" doctor --json

# 2. 快速探测 WDA 是否 ready
python3 "$SCRIPT" status --json

# 3. 确保 go-ios 8100 端口转发在运行并验活 WDA（未就绪时返回结构化阻塞原因与恢复动作）
python3 "$SCRIPT" ensure --json
```

常用参数：`--udid <UDID>`、`--port 8100`、`--host 127.0.0.1`、`--developer-dir /Applications/Xcode.app/Contents/Developer`。

## 标准排障顺序

1. **宿主机与 SDK**：确认存在匹配真机 iOS 版本的 Xcode（若本机装有多份 Xcode，通过 `--developer-dir` 显式指定）。
2. **真机基础状态**：USB 有线连接、信任此电脑（`paired`）、保持解锁与常亮。
3. **开发者模式 & UI 自动化**：真机「设置 → 隐私与安全性 → 开发者模式」开启并重启；「设置 → 开发者 → 启用 UI 自动化」打开。
4. **签名与首次信任**：在 Xcode 打开 `WebDriverAgent.xcodeproj`，为 `WebDriverAgentLib` 与 `WebDriverAgentRunner` 勾选自动签名并选择 Team；首次装包后在手机「设置 → 通用 → VPN 与设备管理」信任开发者证书。
5. **端口转发与验活**：`ios forward 8100 8100 --udid=<UDID>` 后请求 `http://127.0.0.1:8100/status`，确认 `"ready": true`。

更多常见错误与恢复步骤见 [references/troubleshooting.md](./references/troubleshooting.md)。

## 安全边界

- 只读核查与端口转发，不读取、不输出、不写入任何 Apple ID 密码、私钥、Token 或 Cookie。
- 涉及 Xcode GUI 钥匙串签名或弹窗确认时，若无图形会话权限则停止并明确提示人工操作，禁止绕过系统安全校验。
