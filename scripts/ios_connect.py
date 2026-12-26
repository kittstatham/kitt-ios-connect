#!/usr/bin/env python3
"""Connect, diagnose, and keep alive a USB-connected iOS WDA endpoint (stdlib only)."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8100
DEFAULT_DEVELOPER_DIR = "/Applications/Xcode.app/Contents/Developer"
GO_IOS_INSTALL_CMD = "npm install -g --allow-scripts=go-ios go-ios"


def is_macos() -> bool:
    return sys.platform == "darwin"


def is_command_line_tools_only(developer_dir: str | None) -> bool:
    if not developer_dir:
        return False
    return "CommandLineTools" in developer_dir


def tail_log(log_path: Path, lines: int = 8) -> list[str]:
    if not log_path.exists():
        return []
    try:
        content = log_path.read_text(encoding="utf-8", errors="replace").splitlines()
        return [line.strip() for line in content[-lines:] if line.strip()]
    except OSError:
        return []


def build_go_ios_hint(env: dict[str, str]) -> str:
    npm_bin = shutil.which("npm", path=env.get("PATH"))
    if npm_bin:
        return f"缺少 go-ios (ios 命令)，请执行：{GO_IOS_INSTALL_CMD}"
    return (
        "缺少 go-ios (ios 命令)，且未检测到 Node.js / npm；"
        f"请先安装 Node.js（如 brew install node），再执行：{GO_IOS_INSTALL_CMD}"
    )


def build_env(developer_dir: str | None = None) -> dict[str, str]:
    env = os.environ.copy()
    extra_paths = [
        str(Path.home() / ".npm-global" / "bin"),
        "/opt/homebrew/bin",
        "/usr/local/bin",
        str(Path.home() / ".local" / "bin"),
    ]
    current = env.get("PATH", "")
    env["PATH"] = ":".join([p for p in extra_paths if p] + ([current] if current else []))
    if developer_dir:
        env["DEVELOPER_DIR"] = developer_dir
    elif "DEVELOPER_DIR" not in env:
        candidates = [Path(DEFAULT_DEVELOPER_DIR)] + sorted(
            Path("/Applications").glob("Xcode*.app/Contents/Developer")
        )
        for cand in candidates:
            if cand.exists():
                env["DEVELOPER_DIR"] = str(cand)
                break
    return env


def run_cmd(cmd: list[str], env: dict[str, str], timeout: int = 15) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            cmd,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=timeout,
        )
        return proc.returncode, proc.stdout.strip()
    except subprocess.TimeoutExpired:
        return 124, f"timeout after {timeout}s"
    except FileNotFoundError as exc:
        return 127, str(exc)


def probe_wda_status(host: str, port: int, timeout: float = 3.0) -> dict[str, Any]:
    url = f"http://{host}:{port}/status"
    try:
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
        val = data.get("value") if isinstance(data.get("value"), dict) else {}
        ready = bool(val.get("ready")) or val.get("state") == "success"
        return {
            "url": url,
            "reachable": True,
            "ready": ready,
            "session_id": data.get("sessionId"),
            "os": val.get("os", {}),
            "device": val.get("device"),
            "message": val.get("message"),
        }
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
        return {
            "url": url,
            "reachable": False,
            "ready": False,
            "error": str(exc),
        }


def find_ios_bin(env: dict[str, str]) -> str | None:
    return shutil.which("ios", path=env.get("PATH"))


def is_forward_running(port: int, udid: str | None = None) -> bool:
    rc, out = run_cmd(["pgrep", "-fl", f"ios forward {port} {port}"], os.environ.copy(), timeout=5)
    if rc != 0 or not out.strip():
        return False
    if not udid:
        return True
    for line in out.splitlines():
        if f"--udid={udid}" in line or f"--udid {udid}" in line:
            return True
    return False


def list_devices_go_ios(ios_bin: str, env: dict[str, str]) -> list[str]:
    rc, out = run_cmd([ios_bin, "list"], env, timeout=10)
    if rc != 0:
        return []
    for line in reversed(out.splitlines()):
        line = line.strip()
        if line.startswith("{") and "deviceList" in line:
            try:
                return json.loads(line).get("deviceList", []) or []
            except json.JSONDecodeError:
                pass
    return []


def get_codesign_count(env: dict[str, str]) -> int:
    rc, out = run_cmd(["security", "find-identity", "-v", "-p", "codesigning"], env, timeout=10)
    if rc != 0:
        return 0
    m = re.search(r"(\d+)\s+valid identities found", out)
    return int(m.group(1)) if m else 0


def start_forward(ios_bin: str, port: int, udid: str, env: dict[str, str]) -> dict[str, Any]:
    if is_forward_running(port, udid=udid):
        return {"started": False, "already_running": True, "alive": True}
    log_path = Path(f"/tmp/wda_forward_{port}.log")
    with log_path.open("ab") as logf:
        proc = subprocess.Popen(
            [ios_bin, "forward", str(port), str(port), f"--udid={udid}"],
            env=env,
            stdout=logf,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
    time.sleep(1.5)
    exit_code = proc.poll()
    alive = exit_code is None
    info: dict[str, Any] = {
        "started": True,
        "already_running": False,
        "pid": proc.pid,
        "alive": alive,
        "log": str(log_path),
    }
    if not alive:
        info["exit_code"] = exit_code
        info["log_tail"] = tail_log(log_path)
    return info


def emit_unsupported_os(as_json: bool) -> int:
    payload = {
        "ok": False,
        "blocker": "unsupported_os",
        "platform": sys.platform,
        "hint": (
            "kitt-ios-connect 仅支持 macOS（依赖 Xcode、devicectl 与 macOS 钥匙串签名）。"
            "当前系统为非 macOS，请改用 Mac 宿主机执行 USB 真机连接。"
        ),
    }
    if as_json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"环境不支持 ({payload['platform']})：{payload['hint']}")
    return 5


def format_doctor_text(report: dict[str, Any]) -> str:
    status_label = "就绪" if report["ok"] else "未就绪"
    lines = [
        f"iOS 真机 WDA 体检：{status_label}",
        f"- 平台：macOS ({report.get('platform')})",
        f"- Xcode：{report.get('xcode_version') or '未就绪'} ({report.get('developer_dir') or '未检测到'})",
        f"- go-ios：{report.get('go_ios_bin') or '未安装'} (npm: {'已安装' if report.get('npm_available') else '未安装'})",
        f"- 设备 UDID：{report.get('target_udid') or '未检测到'}",
        f"- 有效签名证书数：{report.get('codesign_valid_count')}",
        f"- 端口转发：{'运行中' if report.get('forward_running') else '未运行'}",
        f"- WDA /status：{'ready' if report.get('wda', {}).get('ready') else '未就绪'} ({report.get('wda', {}).get('url')})",
    ]
    if report["blockers"]:
        lines.append("\n阻塞项与处理建议：")
        for idx, item in enumerate(report["blockers"], start=1):
            lines.append(f"{idx}. {item}")
        lines.append("\n首次配置指引：参见 references/setup.md；常见报错排查：参见 references/troubleshooting.md。")
    return "\n".join(lines)


def format_ensure_text(res: dict[str, Any]) -> str:
    if res.get("ok"):
        return f"WDA 已就绪（动作：{res.get('action')}，地址：{res.get('wda', {}).get('url')}）"
    lines = [
        f"WDA 未就绪（blocker：{res.get('blocker')}）",
        f"建议：{res.get('hint')}",
    ]
    fwd = res.get("forward") if isinstance(res.get("forward"), dict) else {}
    if fwd.get("log"):
        lines.append(f"转发日志：{fwd['log']}")
    if fwd.get("log_tail"):
        lines.append("日志末尾：")
        for line in fwd["log_tail"]:
            lines.append(f"  {line}")
    return "\n".join(lines)


def cmd_status(args: argparse.Namespace) -> int:
    st = probe_wda_status(args.host, args.port, timeout=args.timeout)
    if args.json:
        print(json.dumps(st, ensure_ascii=False, indent=2))
    else:
        print(f"WDA {st['url']} ready={st['ready']}")
    return 0 if st["ready"] else 1


def cmd_doctor(args: argparse.Namespace) -> int:
    if not is_macos():
        return emit_unsupported_os(args.json)

    env = build_env(args.developer_dir)
    ios_bin = find_ios_bin(env)
    npm_available = shutil.which("npm", path=env.get("PATH")) is not None
    dev_dir = env.get("DEVELOPER_DIR")
    rc_xb, xb_ver = run_cmd(["xcodebuild", "-version"], env, timeout=10)
    rc_dc, dc_list = run_cmd(["xcrun", "devicectl", "list", "devices"], env, timeout=15)
    udids = list_devices_go_ios(ios_bin, env) if ios_bin else []
    target_udid = args.udid or (udids[0] if udids else None)
    codesign_count = get_codesign_count(env)
    forward_alive = is_forward_running(args.port, udid=target_udid)
    forward_any_alive = is_forward_running(args.port)
    wda_status = probe_wda_status(args.host, args.port, timeout=args.timeout)

    blockers: list[str] = []
    if rc_xb != 0:
        if is_command_line_tools_only(dev_dir):
            blockers.append(
                "仅检测到 Command Line Tools，缺少完整版 Xcode；请从 App Store 安装 Xcode 或通过 --developer-dir 指定完整 Xcode 路径"
            )
        else:
            blockers.append(
                "Xcode 未就绪或 DEVELOPER_DIR 无效（请安装完整 Xcode 并在 Settings → Platforms 下载匹配真机 iOS 版本的平台包）"
            )
    if not ios_bin:
        blockers.append(build_go_ios_hint(env))
    if not target_udid:
        blockers.append("未检测到 USB 连接的 iPhone（请使用数据线连接、解锁屏幕并点击「信任此电脑」）")
    if codesign_count == 0:
        blockers.append(
            "本机无有效 Apple Development 签名证书（请在 Xcode → Settings → Accounts 登录 Apple ID，为 WebDriverAgent 配置自动签名）"
        )
    if not forward_alive:
        if forward_any_alive and target_udid:
            blockers.append(
                f"检测到端口 {args.port} 已有转发进程，但未匹配目标 UDID {target_udid}（多设备切换时请检查或重启转发）"
            )
        else:
            blockers.append(f"端口转发 ios forward {args.port} {args.port} 未运行")
    if not wda_status["ready"]:
        blockers.append(
            "WDA /status 未就绪（确认手机已解锁、已开启开发者模式与 UI 自动化、已信任开发者证书，并在 Xcode 运行 WebDriverAgentRunner Test；首次准备见 references/setup.md）"
        )

    report = {
        "ok": wda_status["ready"] and bool(target_udid),
        "platform": sys.platform,
        "developer_dir": dev_dir,
        "xcode_version": xb_ver.splitlines()[0] if rc_xb == 0 and xb_ver else None,
        "npm_available": npm_available,
        "go_ios_bin": ios_bin,
        "udids": udids,
        "target_udid": target_udid,
        "codesign_valid_count": codesign_count,
        "forward_running": forward_alive,
        "wda": wda_status,
        "devicectl_available": rc_dc == 0,
        "devicectl_summary": dc_list.splitlines()[:8] if rc_dc == 0 else [dc_list],
        "blockers": blockers,
    }
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(format_doctor_text(report))
    return 0 if report["ok"] else 1


def cmd_ensure(args: argparse.Namespace) -> int:
    if not is_macos():
        return emit_unsupported_os(args.json)

    env = build_env(args.developer_dir)
    ios_bin = find_ios_bin(env)
    wda_status = probe_wda_status(args.host, args.port, timeout=args.timeout)
    if wda_status["ready"]:
        res = {"ok": True, "action": "already_ready", "wda": wda_status}
        print(json.dumps(res, ensure_ascii=False, indent=2) if args.json else format_ensure_text(res))
        return 0

    if not ios_bin:
        res = {
            "ok": False,
            "blocker": "go_ios_missing",
            "npm_available": shutil.which("npm", path=env.get("PATH")) is not None,
            "hint": build_go_ios_hint(env),
        }
        print(json.dumps(res, ensure_ascii=False, indent=2) if args.json else format_ensure_text(res))
        return 2

    udids = list_devices_go_ios(ios_bin, env)
    target_udid = args.udid or (udids[0] if udids else None)
    if not target_udid:
        res = {
            "ok": False,
            "blocker": "device_not_found",
            "hint": "未检测到 USB iPhone，请检查数据线连接并解锁信任此电脑",
        }
        print(json.dumps(res, ensure_ascii=False, indent=2) if args.json else format_ensure_text(res))
        return 3

    fwd = start_forward(ios_bin, args.port, target_udid, env)
    if not fwd.get("alive", True):
        res = {
            "ok": False,
            "blocker": "forward_exited",
            "target_udid": target_udid,
            "forward": fwd,
            "hint": (
                f"go-ios 端口转发启动后立即退出（exit_code={fwd.get('exit_code')}）。"
                f"请检查端口 {args.port} 是否被占用或设备连接异常，详见转发日志 {fwd.get('log')}。"
            ),
        }
        print(json.dumps(res, ensure_ascii=False, indent=2) if args.json else format_ensure_text(res))
        return 6

    for _ in range(max(1, args.retries)):
        wda_status = probe_wda_status(args.host, args.port, timeout=args.timeout)
        if wda_status["ready"]:
            res = {
                "ok": True,
                "action": "forward_started_and_ready" if fwd.get("started") else "ready_after_retry",
                "target_udid": target_udid,
                "forward": fwd,
                "wda": wda_status,
            }
            print(json.dumps(res, ensure_ascii=False, indent=2) if args.json else format_ensure_text(res))
            return 0
        time.sleep(1.5)

    log_path = Path(fwd.get("log", f"/tmp/wda_forward_{args.port}.log"))
    fwd_with_tail = dict(fwd)
    if not fwd_with_tail.get("log_tail"):
        fwd_with_tail["log_tail"] = tail_log(log_path)
    res = {
        "ok": False,
        "blocker": "wda_not_responding",
        "target_udid": target_udid,
        "forward": fwd_with_tail,
        "wda": wda_status,
        "hint": (
            "端口转发已启动但手机端 WDA 未响应：请确认手机已解锁、已开启「开发者模式」与「启用 UI 自动化」、"
            "已信任开发者证书，并在宿主机 Xcode 对 WebDriverAgentRunner 执行一次 Product → Test。"
            "首次配置参见 references/setup.md。"
        ),
    }
    print(json.dumps(res, ensure_ascii=False, indent=2) if args.json else format_ensure_text(res))
    return 4


def main() -> int:
    parser = argparse.ArgumentParser(description="iOS real-device connect & WDA health check (stdlib only)")
    parser.add_argument("--host", default=DEFAULT_HOST)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--udid", default=None)
    parser.add_argument("--developer-dir", default=None)
    parser.add_argument("--timeout", type=float, default=3.0)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_status = sub.add_parser("status", help="Check WDA /status endpoint")
    p_status.add_argument("--json", action="store_true")
    p_status.set_defaults(func=cmd_status)

    p_doc = sub.add_parser("doctor", help="Full read-only device & WDA diagnostics")
    p_doc.add_argument("--json", action="store_true")
    p_doc.set_defaults(func=cmd_doctor)

    p_ens = sub.add_parser("ensure", help="Ensure go-ios port forwarding and WDA readiness")
    p_ens.add_argument("--retries", type=int, default=6)
    p_ens.add_argument("--json", action="store_true")
    p_ens.set_defaults(func=cmd_ensure)

    args = parser.parse_args()
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
