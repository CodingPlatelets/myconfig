# 通过 aTrust 代理连接 SSH

在 macOS 或 Linux 上为一台目标机器创建独立的 OpenSSH 配置。客户端通过 TLS 验证代理证书，再用 HTTP CONNECT 和代理账号密码建立连接。目标机器仍使用自己的 SSH 密钥或登录密码。无需安装第三方 Python 包。

## 掉线恢复

已安装恢复工具时，运行 `atrust-login --check` 测试连接，运行 `atrust-login` 打开 VNC 并重新认证。参阅[一键安装、重新登录与换机复刻](RECOVERY.md)。

## 一键配置

需要 Python 3.9+、OpenSSH 和已启用 HTTPS CONNECT 的代理。先通过可信渠道取得代理的 PEM 公共证书。只使用客户端时，无需部署服务端。

```sh
( set -e; f=$(mktemp); trap 'rm -f "$f"' EXIT; curl -fsSL https://raw.githubusercontent.com/CodingPlatelets/myconfig/main/atrust/setup.py -o "$f"; python3 "$f" )
```

也可以先查看 [setup.py](setup.py)，在仓库根目录运行 `python3 atrust/setup.py`。请在交互终端执行，密码输入时不回显。

| 提示 | 示例 |
| --- | --- |
| 目标机器登录账户 | `alice` |
| 目标机器 IP | `192.0.2.8` |
| 目标 SSH 端口 | 回车使用 `22` |
| TLS 代理 IP 或域名 | `proxy.example.org`，须匹配证书，勿填协议前缀 |
| TLS 代理端口 | 回车使用 `443`，自建服务填实际端口 |
| 代理账户、代理密码 | 分两次输入，使用代理服务分配的凭据 |
| 本地证书路径 | `~/Downloads/server.crt`，脚本会复制证书，禁止使用私钥 |
| SSH 别名 | `gpu-atrust`，回车使用目标 IP |

配置完成后执行 `ssh gpu-atrust`，或在跳过别名时执行 `ssh 192.0.2.8`。首次登录前请核对目标主机指纹。可用 `ssh -G gpu-atrust` 检查生效配置。安装只验证本地配置，实际登录时才验证 TLS、代理凭据和 SSH 身份。

## 文件和维护

- 每次安装创建独立的 `~/.ssh/atrust-proxy/profile-*/` 目录（700）。其中 `proxy.json` 含明文代理凭据，`server.crt` 是证书副本，`connect.py` 是运行脚本。三个文件权限均为 600。不要上传这些文件或整个 SSH 目录。
- 脚本在 `~/.ssh/config` 开头加入一段 Host 配置，保留原文。主文件内已明确列出的同名 Host 会被拒绝。使用 Include、通配符或 Match 时请自行检查别名是否冲突。脚本不会更换 SSH 私钥或代理程序。
- 再次运行并选择新别名可添加其他机器。更新密码或证书时修改对应目录中的文件。卸载时只移除该别名对应的 Host 段、脚本附加的空 `Host *` 分隔行和该专用目录。
- 证书校验失败时检查证书来源、有效期和代理地址。无法访问校内主机时检查服务端 aTrust 登录状态。原生明文 SOCKS5 端口无法用于此客户端。
- 本地测试需要 OpenSSL，执行 `cd atrust && python3 -B -m unittest -v`。测试使用临时目录和临时证书。

自建代理请参阅[服务端示例](server/README.md)。
