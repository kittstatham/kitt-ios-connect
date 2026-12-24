# iOS 真机 WDA 跑通常见故障排查

## 1. 手机「设置 → 隐私与安全性」里找不到开发者模式
- **原因**：iOS 默认隐藏该入口，直到被 Xcode 或调试工具连接触发。
- **解决**：打开 Xcode → `Window → Devices and Simulators`（`⌘⇧2`），选中对应 iPhone 停留数秒后回到手机「设置 → 隐私与安全性」最底部即可看到开关，开启后重启确认。

## 2. `Timed out while enabling automation mode`
- **原因**：iOS 首次启动 XCUITest/WDA 需要开启 UI 自动化模式，等待手机端输密码确认超时。
- **解决**：在 iPhone 上进入「设置 → 开发者 → 启用 UI 自动化」，输入一次锁屏密码打开开关。

## 3. `Untrusted Developer`（未受信任开发者）
- **原因**：使用 Personal Team / 企业证书首次安装 `WebDriverAgentRunner-Runner`。
- **解决**：在 iPhone 上进入「设置 → 通用 → VPN 与设备管理」，找到对应开发者证书点击「信任」，然后重新触发 `Product → Test`。

## 4. SSH 下 `xcodebuild` 报 `errSecInternalComponent`
- **原因**：macOS 钥匙串拒绝非 GUI / SSH 会话直接读取签名私钥。
- **解决**：在 macOS 图形会话的 Xcode 中触发 `Product → Test`（人工操作，或通过已授权的本机 GUI 自动化工具）。

## 5. `iOS X.Y is not installed` / 找不到真机 destination
- **原因**：系统存在多份 Xcode，`xcode-select` 指向的旧版本缺少匹配真机 iOS 版本的平台支持。
- **解决**：显式指定高版本 Xcode 的 `DEVELOPER_DIR`（例如 `/Applications/Xcode.app/Contents/Developer`）。

## 6. 免费个人证书 7 天过期
- **现象**：`WebDriverAgentRunner-Runner` 无法启动或提示签名过期。
- **解决**：在 Xcode 中重新执行一次 `Product → Test` 自动续签并装包；如更换了 Bundle ID 或 Team，先删除手机上的旧 Runner 再装。

## 7. iPhone 镜像与不同 Apple ID
- **限制**：macOS 原生「iPhone 镜像」强制要求 Mac 与 iPhone 登录同一个 Apple ID，且仅走蓝牙/Wi-Fi。测试机若为独立 Apple ID，请直接走 USB + WDA 链路。
