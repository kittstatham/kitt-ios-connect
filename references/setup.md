# iOS 真机 WDA 首次 0→1 准备清单

> **开始前先确认两件事**
> 1. **仅支持 macOS**：本 Skill 依赖 Xcode、`devicectl` 与 macOS 钥匙串签名，**Windows / Linux 无法直接运行**。
> 2. **只负责“连”，不负责“操”**：本 Skill 只把 USB iPhone 打通到 `http://127.0.0.1:8100`，不含点击/滑动/截图能力（需搭配上层真机自动化工具使用）。

如果你是第一次在自己的 Mac 上配真机自动化，按以下 6 步顺序完成，通常 15～30 分钟可跑通。

---

## Step 1：确认 macOS 与完整 Xcode

1. 打开 App Store 或 Apple Developer 下载安装 **Xcode**（必须安装完整版 Xcode，仅装 Command Line Tools 无法驱动真机）。
2. 打开 Xcode → `Settings → Components`（或 `Platforms`），确认已下载与测试机 **iOS 版本匹配**的平台支持包。
3. 若电脑装有多份 Xcode，先记住高版本路径（通常为 `/Applications/Xcode.app/Contents/Developer`），后续脚本支持用 `--developer-dir` 显式指定。

检查命令：

```bash
xcodebuild -version
```

---

## Step 2：安装 Node.js 与 `go-ios`

`go-ios` 用于把手机端的 `8100` 端口转发到 Mac 的 `127.0.0.1:8100`。

1. 若本机还没有 `node` / `npm`，先安装 Node.js（推荐 Homebrew：`brew install node` 或官网 LTS 安装包）。
2. 安装 `go-ios`：

```bash
npm install -g --allow-scripts=go-ios go-ios
```

3. 验证 `ios` 命令可用：

```bash
which ios
ios --version
```

> **办公网 / 权限提醒**：如果公司电脑无全局写权限或处于受限代理网络，`npm install -g` 可能失败。可改用用户级 npm 前缀（如 `~/.npm-global`），或联系 IT 确认代理与权限策略。

---

## Step 3：获取 `WebDriverAgent` 工程

脚本不会替你下载 `WebDriverAgent`。请在本地固定目录拉取 Appium 维护的官方仓库：

```bash
mkdir -p ~/ios-tools && cd ~/ios-tools
git clone https://github.com/appium/WebDriverAgent.git
```

之后用 Xcode 打开 `~/ios-tools/WebDriverAgent/WebDriverAgent.xcodeproj`。

> 若内网无法直连 GitHub，请先配置代理或向部门内部获取已镜像的源码包。

---

## Step 4：配置签名与 Bundle ID（最容易踩坑）

1. 在 Xcode 菜单打开 `Settings → Accounts`，点击左下角 `+` 登录你的 **Apple ID**（免费个人账号即可，但证书每 **7 天**过期一次）。
2. 在左侧项目导航选中 `WebDriverAgent` 根节点，分别为以下两个 Target 打开 **`Signing & Capabilities`**：
   - **`WebDriverAgentLib`**
   - **`WebDriverAgentRunner`**
3. 勾选 **`Automatically manage signing`**，在 **Team** 下拉中选择你的账号。
4. **关键一步**：使用免费个人 Apple ID 时，**必须修改 `WebDriverAgentRunner` 的 `Bundle Identifier`**（默认 `com.facebook.WebDriverAgentRunner` 已被占用，不改会签名失败）。例如改为：
   `com.<你的名字或拼音>.WebDriverAgentRunner`

> **合规提醒**：在公司配发电脑或部门共用测试机上登录个人 Apple ID / 安装自签 App 前，请先确认符合公司终端安全与 MDM 策略；请勿在群里分享含个人 Team 信息的配置。

---

## Step 5：USB 连接 iPhone 并开启手机开关

1. 用**可传输数据的 USB 线**（不要用纯充电线）将 iPhone 接到 Mac，解锁屏幕并在弹窗点击「**信任**」。
2. 在 Xcode 打开 `Window → Devices and Simulators`（`⌘⇧2`），选中对应 iPhone 等待几秒（用于触发隐藏的开发者模式入口）。
3. 在 iPhone 上依次开启：
   - **设置 → 隐私与安全性 → 开发者模式** → 开启并按提示重启手机；
   - **设置 → 开发者 → 启用 UI 自动化** → 开启（需输入一次锁屏密码）。
4. 回到 Xcode，顶部运行目标选择你的 **iPhone 真机**，Scheme 选择 **`WebDriverAgentRunner`**，执行菜单 **`Product → Test`**（`⌘U`）。
5. 首次安装若提示 `Untrusted Developer`，在 iPhone 上进入 **设置 → 通用 → VPN 与设备管理**，找到对应开发者证书点击「**信任**」，然后重新执行一次 `Product → Test`。

---

## Step 6：用 `kitt-ios-connect` 验证通道就绪

保持 `Product → Test` 运行（手机屏幕可能提示 Automation Running，属于正常现象），回到终端运行：

```bash
# 按你实际安装的 Skill 路径调整（常见为 ~/.agents/skills/kitt-ios-connect）
SCRIPT=~/.agents/skills/kitt-ios-connect/scripts/ios_connect.py

# 全量体检
python3 "$SCRIPT" doctor

# 确保 8100 端口转发在运行并探活 WDA
python3 "$SCRIPT" ensure --json
```

看到 `ok: true` 且 `ready: true`（或终端提示「WDA 已就绪」）即表示真机底层通道已跑通。

---

## 常见问题

卡住时直接看 [troubleshooting.md](./troubleshooting.md)，覆盖隐藏开发者模式、UI 自动化超时、未受信任开发者、SSH 钥匙串报错、多 Xcode 版本冲突、7 天免费证书过期与 iPhone 镜像限制。
