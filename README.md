<div align="center">

# kitt-ios-connect

**给 AI 用的 iOS 真机连接与保活 Skill：一键体检配对、开发者模式与签名状态，拉起 WDA 8100 端口转发并输出结构化 JSON 回执，开箱即用。**

[![Version](https://img.shields.io/badge/version-v1.0.1-1d4ed8?style=flat-square)](./SKILL.md)
[![Platform](https://img.shields.io/badge/platform-macOS%20only-475569?style=flat-square)](./references/setup.md)
[![Runtime](https://img.shields.io/badge/python-%E2%89%A53.9-0f2a52?style=flat-square)](./scripts/ios_connect.py)
[![Dependencies](https://img.shields.io/badge/external%20dependencies-0-059669?style=flat-square)](./scripts/ios_connect.py)
[![License](https://img.shields.io/badge/license-MIT-3b82f6?style=flat-square)](./LICENSE)

</div>

> **使用前提（必读）**
> - **仅支持 macOS**（Windows / Linux 会直接提示 `unsupported_os`），且需要提前准备好 **完整版 Xcode、Node.js/`go-ios`、Apple 签名证书与 `WebDriverAgent` 工程**。
> - **只负责“连”，不负责“操”**：本 Skill 只打通 `127.0.0.1:8100` 通道，不包含点击、滑动、截图等 App 操作能力。
> - 首次使用请先照着 **[首次 0→1 准备清单](./references/setup.md)** 配一遍环境；免费个人 Apple ID 证书每 **7 天**过期一次，需在 Xcode 重新 `Product → Test` 续签。

---

每次让 AI 连接 USB iPhone 真机跑自动化前，最容易卡在三件事：手机没开开发者模式或 UI 自动化、Xcode 版本选错或 7 天免费签名过期、`go-ios` 端口转发悄悄掉线导致 `127.0.0.1:8100` 一直超时却说不清卡在哪一步。

这个 Skill 的做法很简单：**把 USB 真机体检、端口转发拉起与 WDA 存活探测收成零依赖 Python 标准库脚本（`doctor / status / ensure`）**。全程只读诊断、自动保活 `8100` 转发，遇到阻塞直接返回结构化 JSON 原因与精确恢复步骤，让上层真机浏览与巡检不再盲猜。

---

## 能解决什么问题

- **卡点一眼定位**：`doctor` 一次核查 Xcode、SDK、`go-ios`、USB 配对、签名证书、端口转发与 WDA `/status`，直接列出所有阻塞项。
- **断线自动拉通**：`ensure` 检测到 WDA 未响应时自动校验设备并拉起 `go-ios` `8100` 端口转发，循环探活至就绪状态。
- **开箱即用、零外部依赖**：核心脚本仅使用 Python 3 标准库，无需 `pip install` 第三方包，离线环境直接可用。
- **清晰的安全红线**：严格限定在只读核查与端口转发，不接触任何 Apple ID 密码、私钥或 Cookie，遇到系统签名/信任弹窗时明确交由人工确认。

---

## 工作流程

```mermaid
flowchart LR
    A["USB 连接 iPhone"] --> B{"选择动作"}
    B -->|"快速探活"| C["status<br/>探测 127.0.0.1:8100"]
    B -->|"全量体检"| D["doctor<br/>查 Xcode / 证书 / 转发"]
    B -->|"自动保活"| E["ensure<br/>拉起 go-ios 转发并重试"]
    C --> F{"WDA 就绪?"}
    D --> F
    E --> F
    F -->|"是"| G["输出 JSON 就绪回执"]
    F -->|"否"| H["返回阻塞码与排查指引"]
```

---

## 支持命令

| 命令 | 适用场景 | 核心行为 |
|---|---|---|
| `status --json` | 日常任务前快速确认通道 | 请求 `http://127.0.0.1:8100/status` 并返回是否 ready |
| `doctor` / `doctor --json` | 首次接入新机、续签或排障 | 全量只读体检宿主机（含非 macOS / Command Line Tools / npm 检测）、证书、`go-ios`、真机与按 UDID 匹配的端口转发；不加 `--json` 输出可读中文摘要 |
| `ensure` / `ensure --json` | 上层自动化任务启动前保活 | 未就绪时自动拉起 `ios forward 8100 8100 --udid=<UDID>` 并重试探活；若转发进程秒退或超时则透出日志路径与尾部报错 |

日常串联自动化任务时，默认先执行 `ensure --json`；若返回未就绪，再运行 `doctor`（或 `doctor --json`）并对照 [references/setup.md](./references/setup.md) 与 [references/troubleshooting.md](./references/troubleshooting.md) 处理。

---

## 安装与使用

无需手动敲命令，直接复制下面任意一段发给 AI 即可（支持 Antigravity / Claude Code / Codex，本机需为 macOS 且已安装 Python 3、Xcode 与 `go-ios`）：

**首次安装并体检当前 iPhone**

```text
请帮我安装 Skill：
https://github.com/kittstatham/kitt-ios-connect
装好后用它帮我做一次 USB iPhone 真机全量体检，
告诉我当前是否已经连通 WDA 8100 端口。
```

**自动化任务前一键连通保活**

```text
用 kitt-ios-connect 检查并拉通 USB iPhone 连接，
确保 WDA 127.0.0.1:8100 处于就绪状态，
如果卡住请按阻塞原因给我下一步恢复指引。
```

**多版本 Xcode 或指定设备排障**

```text
用 kitt-ios-connect 对当前连接的 iPhone 做诊断，
显式指定 /Applications/Xcode.app/Contents/Developer，
排查为什么真机自动化连不上 WDA。
```

---

## 目录结构

```text
kitt-ios-connect/
├── SKILL.md                       # Skill 主入口：适用场景、命令、排障顺序与安全边界
├── README.md                      # 能力说明与安装使用指南
├── LICENSE                        # MIT 许可
├── .gitignore                     # 排除缓存与临时文件
├── scripts/
│   └── ios_connect.py             # 零依赖 Python 脚本（status / doctor / ensure）
└── references/
    ├── setup.md                   # 首次 0→1 准备清单（Xcode / go-ios / WDA / 签名与 Bundle ID）
    └── troubleshooting.md         # 常见开发者模式、签名与钥匙串故障手册
```

---

## 分享给团队 / 同事前的注意事项

- **系统与权限**：仅限 macOS；受限办公网或无管理员权限时，`npm install -g`、拉取 `WebDriverAgent` 源码或下载 Xcode iOS Platform Support 可能需要代理或 IT 协助。
- **合规提醒**：在公司电脑或部门共用测试机上登录 Apple ID / 安装自签 `WebDriverAgentRunner` 前，请确认符合公司终端安全与 MDM 规定，勿共用私人 Team 签名配置。
- **能力边界**：本 Skill 只负责把 `127.0.0.1:8100` 跑通，若同事需要“让 AI 帮我点手机/截图”，请搭配上层真机操作 Skill 一起使用。

---

## 什么时候不用它

- 只需要驱动 iOS 模拟器（Simulator），不涉及 USB 真机与 WDA 签名链路时
- 目标设备是 Android 手机（请直接使用 `adb` 或对应 Android 自动化工具）时
- 已经确认 WDA 就绪、只需要执行具体 App 页面点击、滑动或截图操作时

---

## 开源授权

本项目基于 [MIT License](./LICENSE) 开源，可自由使用、修改与商用，保留版权声明即可。
