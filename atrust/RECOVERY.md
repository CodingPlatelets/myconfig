# aTrust 掉线恢复与迁移

日常直接执行 `ssh h200-atrust` 即可。VNC 和网页回调隧道只在登录时使用。下面的 `aliyun` 是运行 Docker 的网关 SSH 别名，`h200-atrust` 是通过代理连接的目标机别名。网关 SSH 必须能独立登录，避免依赖已经掉线的 VPN。

## 在 Mac 上安装一次

需要 Python 3.9+、OpenSSH 和系统「屏幕共享」。Linux 图形桌面需安装支持 `vnc://` 的客户端和 `xdg-open`。从仓库根目录执行：

```sh
mkdir -p "$HOME/.local/bin"
install -m 700 atrust/reconnect.py "$HOME/.local/bin/atrust-login"
export PATH="$HOME/.local/bin:$PATH"
```

没有克隆仓库时也可以直接下载[单文件脚本](reconnect.py)：

```sh
( set -e; f=$(mktemp); trap 'rm -f "$f"' EXIT; curl -fsSL https://raw.githubusercontent.com/CodingPlatelets/myconfig/main/atrust/reconnect.py -o "$f"; mkdir -p "$HOME/.local/bin"; install -m 700 "$f" "$HOME/.local/bin/atrust-login" )
export PATH="$HOME/.local/bin:$PATH"
```

如果新终端找不到命令，可直接执行 `~/.local/bin/atrust-login`。

## 掉线后

```sh
atrust-login --check
atrust-login
```

1. 第一条命令检查网关两个容器，并通过新的 SSH 连接执行 `hostname` 和 `id -un`。成功就可以继续使用。如果失败，先区分网关连接、代理证书、目标 SSH 权限和 VPN 登录问题。
2. 第二条命令只启动已停止的容器，自动读取 Docker 回环端口映射，临时转发 VNC 与网页登录回调，并打开远程桌面。**保持终端运行**。需要 VNC 密码时，在另一个可信终端执行 `atrust-login --password`。密码会显示在屏幕上，不要分享或录屏。
3. 黑色桌面时双击左上角 aTrust 托盘图标。如果已经在线，输入 `v` 验证即可。需要认证时，先在 VNC 中点击登录，再回到终端按回车。脚本只读取本次启动后新增的 HTTPS 登录链接。请核对显示的认证域名，确认属于你的机构后再按回车。
4. 在本机浏览器完成认证，回终端输入 `v` 并回车。验证成功会退出并关闭本次临时隧道。输入 `q` 可直接退出。退出不会停止容器、注销 VPN 或关闭原有隧道。

只想检查 VNC 时使用 `atrust-login --test-tunnel`。本地回调端口固定为 `127.0.0.1:54631`。脚本仅复用能用 `lsof` 和 `ps` 核对网关及端口的现有 SSH 转发。遇到冲突可用 `lsof -nP -iTCP:54631 -sTCP:LISTEN` 检查占用者，勿直接终止未知进程。

## 在其他机器复刻

- **已有网关，换客户端**。先配置独立的网关 SSH 别名。通过可信渠道复制代理公共证书，按[客户端配置](README.md)运行 `setup.py`，再安装上面的恢复工具。只需要公共证书和代理账号密码，保留目标机原有的 SSH 身份验证方式。不要复制网关私钥或整份 SSH 配置。
- **重建网关**。按[服务端部署](server/README.md)初始化，使用固定项目名，例如将部署命令统一写为 `docker compose -p vpn up -d`。使用新生成的公共证书和凭据配置客户端。若由其他人管理网关，请向管理员获取证书和凭据。
- **适配容器名**。默认使用独立容器 `atrust-vnc` 和 `atrust-tls`。Compose 部署请使用 `--project`，项目名可在网关运行 `docker compose ls` 查看。所有模式都接受下面的参数。

```sh
atrust-login --host vpn-host --target gpu-atrust --project vpn
atrust-login --host vpn-host --target gpu-atrust --project vpn --check
```

网关需允许当前 SSH 用户操作 Docker，镜像需将网页登录链接写入 `/root/open-urls`。只支持 VNC 和回调端口映射到 IPv4 回环地址的部署。脚本不重建已删除的容器，也不自动填写机构密码或验证码。若机构强制使用容器内浏览器完成认证，请改用支持该流程的镜像。
