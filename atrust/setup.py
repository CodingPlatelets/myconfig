#!/usr/bin/env python3
"""Install an OpenSSH alias or relay its traffic through an HTTPS CONNECT proxy."""
import asyncio
import base64
import getpass
import warnings
import ipaddress
import json
import os
from pathlib import Path
import re
import shutil
import ssl
import subprocess
import sys
import tempfile


def ask(label, default=""):
    value = input(label + (f" [{default}]" if default else "") + "：").strip() or default
    if not value or any(c in value for c in "\r\n\0"):
        raise ValueError("必填项不能为空或包含控制字符")
    return value


def port(label, default):
    value = int(ask(label, str(default)))
    if not 1 <= value <= 65535:
        raise ValueError("端口须在 1 到 65535 之间")
    return value


def proxy_host(value):
    try:
        return str(ipaddress.ip_address(value))
    except ValueError:
        if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9.-]*", value):
            raise ValueError("请输入代理 IP 或域名，不带协议和端口") from None
        return value


def tls_context(cert):
    data = cert.read_bytes()
    if b"PRIVATE KEY" in data or b"BEGIN CERTIFICATE" not in data:
        raise ValueError("请选择 PEM 公共证书，文件中不能含私钥")
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.load_verify_locations(cadata=data.decode("ascii"))
    return context


def install():
    if not sys.stdin.isatty():
        raise ValueError("请在交互终端中执行，以便安全输入密码")
    user = ask("目标机器登录账户")
    if not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.@-]*", user):
        raise ValueError("登录账户包含不支持的字符")
    host = str(ipaddress.ip_address(ask("目标机器 IP")))
    ssh_port = port("目标 SSH 端口", 22)
    server = proxy_host(ask("TLS 代理 IP 或域名"))
    proxy_port = port("TLS 代理端口", 443)
    account = ask("代理账户")
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        password = getpass.getpass("代理密码（输入时不显示）：")
    if ":" in account or not password or any(c in password for c in "\r\n\0"):
        raise ValueError("代理账户不能包含冒号，密码不能为空或包含换行")
    cert = Path(ask("本地证书路径（PEM）").strip("'\"")).expanduser()
    tls_context(cert)
    alias = ask("SSH 别名（回车使用目标 IP）", host)
    if not re.fullmatch(r"[a-zA-Z0-9_:][a-zA-Z0-9_.:-]*", alias):
        raise ValueError("别名只能使用字母、数字、点、冒号、下划线和短横线")
    save(user, host, ssh_port, alias, cert, dict(
        server=server, port=proxy_port, account=account, password=password))


def save(user, host, ssh_port, alias, cert, proxy):
    os.umask(0o077)
    ssh = Path.home() / ".ssh"
    ssh.mkdir(mode=0o700, exist_ok=True)
    config = ssh / "config"
    root = ssh / "atrust-proxy"
    if config.is_symlink() or root.is_symlink():
        raise ValueError("配置路径为符号链接，已停止以保护原文件")
    original = config.read_bytes() if config.exists() else b""
    for line in original.decode().splitlines():
        fields = line.split("#", 1)[0].replace("=", " ").split()
        if fields and fields[0].lower() == "host" and alias.lower() in [
                f.strip('"').lower() for f in fields[1:]]:
            raise ValueError("同名 Host 已存在，请换一个别名，原配置未修改")
    root.mkdir(mode=0o700, exist_ok=True)
    profile = Path(tempfile.mkdtemp(prefix="profile-", dir=root))
    try:
        shutil.copyfile(cert, profile / "server.crt")
        tls_context(profile / "server.crt")
        shutil.copyfile(__file__, profile / "connect.py")
        (profile / "proxy.json").write_text(json.dumps(proxy) + "\n")
        block = f"""Host {alias}
    HostName {host}
    User {user}
    Port {ssh_port}
    ServerAliveInterval 30
    ServerAliveCountMax 3
    ProxyCommand python3 "$HOME/.ssh/atrust-proxy/{profile.name}/connect.py" --connect %h %p

Host *
"""
        with tempfile.NamedTemporaryFile(dir=ssh, delete=False) as out:
            candidate = Path(out.name)
            out.write(block.encode() + original)
        try:
            result = subprocess.check_output(["ssh", "-G", "-T", "-F", str(candidate), alias])
            if not any(line.startswith(b"proxycommand ") and profile.name.encode() in line
                       for line in result.splitlines()):
                raise ValueError("SSH 未选中新代理配置")
            if (config.read_bytes() if config.exists() else b"") != original:
                raise ValueError("SSH 配置已被其他程序修改，请重试")
            candidate.replace(config)
        finally:
            candidate.unlink(missing_ok=True)
    except Exception:
        shutil.rmtree(profile)
        raise
    print(f"已配置 ssh {alias}，专用目录 {profile}")


async def connect(target, port_number):
    root = Path(__file__).resolve().parent
    cfg = json.loads((root / "proxy.json").read_text())
    ctx = tls_context(root / "server.crt")
    reader, writer = await asyncio.open_connection(
        cfg["server"], cfg["port"], ssl=ctx, server_hostname=cfg["server"])
    addr = ipaddress.ip_address(target)
    dest = f"[{addr}]:{port_number}" if addr.version == 6 else f"{addr}:{port_number}"
    auth = base64.b64encode((cfg["account"] + ":" + cfg["password"]).encode())
    writer.write(f"CONNECT {dest} HTTP/1.1\r\nHost: {dest}\r\n".encode()
                 + b"Proxy-Authorization: Basic " + auth + b"\r\n\r\n")
    await writer.drain()
    head = await reader.readuntil(b"\r\n\r\n")
    if not re.match(rb"HTTP/1\.[01] 200(?: |\r)", head):
        writer.close()
        raise ConnectionError("代理拒绝 CONNECT，请检查代理凭据及目标地址")
    return reader, writer


async def relay(target, port_number):
    reader, writer = await asyncio.wait_for(connect(target, port_number), 15)
    loop = asyncio.get_running_loop()
    stdin = asyncio.StreamReader()
    await loop.connect_read_pipe(lambda: asyncio.StreamReaderProtocol(stdin), sys.stdin.buffer)
    transport, protocol = await loop.connect_write_pipe(
        asyncio.streams.FlowControlMixin, sys.stdout.buffer)
    stdout = asyncio.StreamWriter(transport, protocol, None, loop)

    async def pump(src, dst):
        while data := await src.read(65536):
            dst.write(data)
            await dst.drain()

    tasks = [asyncio.create_task(pump(stdin, writer)), asyncio.create_task(pump(reader, stdout))]
    try:
        done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        for task in done:
            task.result()
    finally:
        for task in tasks:
            task.cancel()
        writer.close()


if __name__ == "__main__":
    try:
        if len(sys.argv) == 1:
            install()
        elif len(sys.argv) == 4 and sys.argv[1] == "--connect":
            asyncio.run(relay(sys.argv[2], int(sys.argv[3])))
        else:
            sys.exit("用法：python3 setup.py")
    except (getpass.GetPassWarning, OSError, ValueError, EOFError, subprocess.CalledProcessError,
            asyncio.IncompleteReadError, asyncio.TimeoutError, KeyboardInterrupt) as exc:
        sys.exit(f"aTrust 连接或配置失败：{exc or type(exc).__name__}")
