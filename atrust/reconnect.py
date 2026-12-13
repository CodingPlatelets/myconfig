#!/usr/bin/env python3
"""Recover an existing aTrust session without restarting healthy containers."""
import argparse
import contextlib
import re
import shlex
import shutil
import socket
import subprocess as sp
import sys
import time
from urllib.parse import urlsplit

LOCAL = "127.0.0.1"
CALLBACK = 54631


def remote(host, *args):
    return sp.check_output(["ssh", "-T", "-o", "ConnectTimeout=10", host,
                            shlex.join(args)], text=True)


def discover(host, project):
    def service(name):
        matches = remote(host, "docker", "ps", "-a", "--filter",
                         f"label=com.docker.compose.project={project}", "--filter",
                         f"label=com.docker.compose.service={name}", "--format", "{{.Names}}")
        if len(matches.split()) != 1:
            raise ValueError(f"找不到唯一的 Compose 服务 {project}/{name}")
        return matches.strip()

    if project:
        return service("atrust"), service("tls")
    return "atrust-vnc", "atrust-tls"


def containers(host, names, start):
    for name in names:
        state = remote(host, "docker", "inspect", "-f", "{{.State.Status}}", name).strip()
        if state in ("created", "exited") and start:
            remote(host, "docker", "start", name)
            state = remote(host, "docker", "inspect", "-f", "{{.State.Status}}", name).strip()
        print(f"{name}  {state}", flush=True)
        if state != "running":
            raise ValueError(f"{name} 未运行，请检查容器状态和日志")


def ports(host, name):
    mappings = remote(host, "docker", "port", name)
    result = []
    for port in (5901, CALLBACK):
        rows = [x for x in mappings.splitlines() if x.startswith(f"{port}/tcp ")]
        if len(rows) != 1 or not re.fullmatch(r"\d+/tcp -> 127\.0\.0\.1:\d+", rows[0]):
            raise ValueError(f"容器端口 {port} 需要唯一的 IPv4 回环映射")
        result.append(int(rows[0].rsplit(":", 1)[1]))
    return result


def existing_callback(host, dest):
    with socket.socket() as sock:
        try:
            sock.bind((LOCAL, CALLBACK))
            return False
        except OSError:
            pass
    if shutil.which("lsof"):
        pids = sp.run(["lsof", "-nP", "-t", f"-iTCP:{CALLBACK}", "-sTCP:LISTEN"],
                      capture_output=True, text=True).stdout.split()
        if len(pids) == 1:
            cmd = sp.check_output(["ps", "-p", pids[0], "-o", "command="], text=True).split()
            if (cmd and cmd[0].split("/")[-1] == "ssh" and cmd[-1] == host
                    and f"{LOCAL}:{CALLBACK}:{LOCAL}:{dest}" in cmd):
                return True
    raise ValueError("本机 54631 已占用且无法确认是同一条 SSH 转发，未接管现有连接")


@contextlib.contextmanager
def tunnel(host, vnc, callback):
    with socket.socket() as sock:
        sock.bind((LOCAL, 0))
        port = sock.getsockname()[1]
    args = ["ssh", "-NT", "-S", "none", "-o", "ExitOnForwardFailure=yes",
            "-o", "ServerAliveInterval=30", "-o", "ConnectTimeout=10",
            "-L", f"{LOCAL}:{port}:{LOCAL}:{vnc}"]
    if not existing_callback(host, callback):
        args += ["-L", f"{LOCAL}:{CALLBACK}:{LOCAL}:{callback}"]
    process = sp.Popen([*args, host])
    try:
        for _ in range(40):
            if process.poll() is not None:
                raise ValueError("临时 SSH 隧道启动失败")
            try:
                with socket.create_connection((LOCAL, port), timeout=2) as conn:
                    if conn.recv(4, socket.MSG_WAITALL) == b"RFB ":
                        break
            except OSError:
                pass
            time.sleep(0.5)
        else:
            raise ValueError("VNC 未就绪，请检查容器日志")
        yield f"vnc://{LOCAL}:{port}"
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=4)
            except sp.TimeoutExpired:
                process.kill()
                process.wait()


def verify(target):
    sp.run(["ssh", "-T", "-S", "none", "-o", "ConnectTimeout=15", target,
            "hostname && id -un"], check=True)


def login_url(value):
    parsed = urlsplit(value)
    if (parsed.scheme != "https" or not parsed.hostname or parsed.username is not None
            or any(ord(c) <= 32 or ord(c) == 127 for c in value) or "\\" in value):
        raise ValueError("认证链接格式异常，已停止")
    return parsed.hostname


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="aliyun", help="网关 SSH 别名")
    parser.add_argument("--target", default="h200-atrust", help="目标 SSH 别名")
    parser.add_argument("--project", help="使用 Compose 时填写项目名")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="检查容器和目标 SSH")
    mode.add_argument("--test-tunnel", action="store_true", help="只验证临时 VNC 隧道")
    mode.add_argument("--password", action="store_true", help="在本机终端显示 VNC 密码")
    args = parser.parse_args()
    for value in (args.host, args.target):
        if not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.@:-]*", value):
            raise ValueError("请使用有效的 SSH 别名")
    host = args.host
    names = discover(host, args.project)
    app = names[0]
    if args.password:
        if not sys.stdout.isatty():
            raise ValueError("只允许在交互终端显示密码")
        command = ("cat", "/run/secrets/vnc-password") if args.project else ("printenv", "PASSWORD")
        print(remote(host, "docker", "exec", app, *command).strip())
        return
    containers(host, names, not (args.check or args.test_tunnel))
    if args.check:
        verify(args.target)
        return
    with tunnel(host, *ports(host, app)) as address:
        print("VNC 握手成功")
        if args.test_tunnel:
            return

        def browser(url):
            sp.run(["open" if sys.platform == "darwin" else "xdg-open", url], check=True)

        def latest():
            record = remote(host, "docker", "exec", app, "sh", "-c",
                            "if test -s /root/open-urls; then wc -c < /root/open-urls; "
                            "tail -n 1 /root/open-urls; else echo 0; fi")
            size, _, url = record.partition("\n")
            return int(size), url.rstrip("\r\n")

        baseline, _ = latest()
        print(f"请保持终端开启。若未自动打开，请连接 {address}")
        browser(address)
        while True:
            action = input("在 VNC 点击登录后按回车打开新链接，输入 v 验证 SSH，q 退出：").strip()
            if action == "q":
                return
            if action == "v":
                try:
                    verify(args.target)
                    return
                except sp.CalledProcessError:
                    print("SSH 验证失败，请检查登录状态、网络和目标 SSH 配置")
                    continue
            current, url = latest()
            if current <= baseline or not url:
                print("未发现新链接，请在远端重新点击登录。若已登录，输入 v")
                continue
            domain = login_url(url)
            if input(f"确认认证域名为 {domain} 后按回车打开，其他输入取消：") == "":
                browser(url)
                baseline = current
                print("完成浏览器认证后输入 v 验证 SSH")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, sp.CalledProcessError, EOFError, KeyboardInterrupt) as exc:
        sys.exit(f"已结束：{exc or type(exc).__name__}")
