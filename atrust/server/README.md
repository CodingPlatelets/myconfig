# aTrust TLS 代理服务端

在有 `/dev/net/tun` 的 Linux 主机上，用 Docker Compose 运行 aTrust 和 HAProxy。HAProxy 在一个 TCP 端口提供 HTTPS 代理和 SOCKS5 over TLS。两种协议共用一组独立的代理凭据。aTrust 自身仍使用机构的登录流程。

## 初始化

在本目录执行以下命令。将示例域名换成客户端实际使用的代理域名或 IPv4 地址。

```sh
sh init.sh proxy.example.com
docker compose config --quiet
docker compose up -d
```

脚本生成证书、一组随机代理凭据和独立 VNC 密码。用运行 Compose 的同一个用户执行初始化，HAProxy 会用这个 UID 和 GID 读取证书。容器启动需要 Docker、Compose 和主机 TUN 设备。初始化需要支持 `-addext` 的 OpenSSL。

默认只在本机监听 TLS 端口。确认客户端信任证书后，可在 `.env` 中追加以下配置，再执行 `docker compose up -d`。

```dotenv
ATRUST_BIND_ADDRESS=0.0.0.0
ATRUST_TLS_PORT=54443
```

如果需要公网访问，只开放这一个 TCP 端口。有固定来源地址时可在防火墙或安全组中限制来源。默认 VNC 和网页登录回调端口分别是主机回环地址的 `15901` 和 `54631`。

## 登录和连接

用 SSH 转发 VNC 和回调端口。将 `vpn-host` 换成 Linux 主机的 SSH 别名或地址。

```sh
ssh -N -L 127.0.0.1:15901:127.0.0.1:15901 -L 127.0.0.1:54631:127.0.0.1:54631 vpn-host
```

通过 VNC 打开 `127.0.0.1:15901`，用 `secrets/vnc-password` 中的密码登录桌面，然后在 aTrust 中完成机构认证。若 aTrust 显示网页认证链接，在浏览器打开该链接并完成认证。

将 `secrets/server.crt` 经可信渠道复制到客户端。客户端配置时使用相同的代理地址、代理端口、`secrets/credentials` 中的用户名和密码，以及复制后的证书路径。客户端需要验证代理证书。普通 SOCKS5 客户端需要另有 TLS 支持才能连接此入口。

`secrets/server.crt` 是可分发给客户端的公开证书。将 `server.key`、`server.pem`、凭据及 aTrust 数据保存在可信主机上。证书默认有效期一年。更换证书时应通过可信渠道同步给客户端。内部 1080 和 8888 只在 Compose 网络里使用。

## 运行和持久化

两个容器使用 `unless-stopped` 重启策略。命名卷 `atrust-data` 保存 aTrust 的 `/root` 数据，认证配置和证书保存在部署目录。备份时一并保留命名卷和部署目录中的 `secrets/` 与 `.env`。学校认证过期后可能需要再次登录。保留持久化数据时避免执行 `docker compose down -v`。

部署后可通过 `docker compose logs` 查看启动情况。此示例基于 [docker-easyconnect 的 aTrust 镜像](https://github.com/docker-easyconnect/docker-easyconnect)。替换镜像版本时，应再次核对 Dante 和 Tinyproxy 配置及匿名请求的拒绝行为。可在 `.env` 中用 `ATRUST_IMAGE` 指定镜像标签或摘要。
