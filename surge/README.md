# Surge Mac 原生配置

## 新设备使用 Home-Portable

[下载 Home-Portable.conf](https://raw.githubusercontent.com/CodingPlatelets/myconfig/main/surge/Home-Portable.conf)，在 Surge Mac 6.13+ 导入为**本地副本**。这份配置没有本地文件引用。它提供加密 DNS、分流规则、四个策略组、通用 DHCP 租期和 20 个线上规则资源。**导入后先配置节点，再接管设备。**

1. 在副本的代理列表添加节点，或在「🔰 选择节点」中添加自己的 Surge 格式外部策略列表（policy-path）。请勿将订阅地址提交到公开仓库。
2. 在「🔰 选择节点」中把默认的 REJECT 切换到可用节点。未选节点时，命中代理策略的请求会被拒绝。校园网默认直连，只有本机运行对应的 SOCKS5 服务时才选择校园代理。
3. 在外部资源中执行更新，核对 18 个分流列表、2 个 DNS 列表及实际出口。首次下载需要网络。只在确认代理、DNS 和管理通道可用后启用网关。

Surge 定期刷新列表。17 个 URL 直接跟随上游。另 3 个 URL 从本仓库读取兼容快照，分别是 applications、openai、geolocation-cn。它们随仓库文件更新，未自动追踪原始 YAML。每个文件头注明来源，转换版以 [GPL-3.0](rules/LICENSE) 提供。

配置没有远程管理密钥、家庭地址、服务器入口固定映射或设备授权。若使用域名节点，请为入口配置可信的 IP 映射，避免海外 DoH 因循环解析回退到直连。网关模式、系统授权、端口和设备接管需按新机器配置。配置文件本身不会覆盖本地修改。

## 原 mini 使用 Home-Restore

在已配置好的 Mac mini 上，打开 Surge 的配置列表，选择 **Home-Restore**。要切回原配置，选择 **Home-Gateway**。恢复通过切换配置生效，不会改写原配置。切换可能使部分连接重建。

[下载 Home-Restore.conf](https://raw.githubusercontent.com/CodingPlatelets/myconfig/main/surge/Home-Restore.conf) · [Surge 配置分段引用](https://manual.nssurge.com/profile/format.html) · [动态引用节点](https://manual.nssurge.com/policy-groups/policy-including.html)

### Home-Restore 保留哪些内容

- 本文件提供加密 DNS、域名映射、分流规则和四个策略组。选择节点组自动读取本地代理，过滤校园网专用出口。请在策略页确认选中的出口。
- 同目录的 `Home-Gateway.conf` 只提供 `[Proxy]` 段，包含当前节点、直连测速和校园网 SOCKS5。修改节点后重新加载恢复配置即可读取。不要删除或重命名这个文件。通过恢复配置编辑引用的节点也可能写回源文件。
- 同目录的 `Home-Private.dconf` 保留本机管理参数、DHCP、网关 DNS、上游入口和远程管理直连规则。不要公开这个文件。
- 相对于配置目录的 `../HomeRules/lists/` 提供 18 份分流列表和 2 份 DNS 列表。两套配置共用 mini 上已有的每日更新任务。规则列表更新和代理节点订阅互相独立。

### Home-Restore 适用范围

适用于已经准备好上述本地文件的 Surge Mac 6.13+。GitHub 文件是公开配置快照，不含节点订阅，也不会自动覆盖已安装的配置。若要取回仓库版本，在 Surge 配置目录中备份并替换同名恢复文件，再重新加载。全新设备还需从私人备份恢复本地依赖和更新任务。网关虚拟机、系统授权及设备接管状态需单独确认。
