# Home-Portable · Surge Mac 新设备配置

**无需旧 Mac、私有文件或本地脚本。** 只需导入下面的配置，再添加自己的节点或 Surge 格式订阅。

[下载 Home-Portable.conf](https://raw.githubusercontent.com/CodingPlatelets/myconfig/main/surge/Home-Portable.conf)，在 Surge Mac 6.13+ 导入为**本地副本**。这份配置没有本地文件引用。它提供加密 DNS、分流规则、四个策略组、通用 DHCP 租期和 20 个线上规则资源。**导入后先配置节点，再接管设备。**

1. 在副本的代理列表添加节点，或在「🔰 选择节点」中添加自己的 Surge 格式外部策略列表（policy-path）。请勿将订阅地址提交到公开仓库。
2. 在「🔰 选择节点」中把默认的 REJECT 切换到可用节点。未选节点时，命中代理策略的请求会被拒绝。校园网默认直连，只有本机运行对应的 SOCKS5 服务时才选择校园代理。
3. 在外部资源中执行更新，核对 18 个分流列表、2 个 DNS 列表及实际出口。首次下载需要网络。只在确认代理、DNS 和管理通道可用后启用网关。

Surge 定期刷新列表。17 个 URL 直接跟随上游。另 3 个 URL 从本仓库读取兼容快照，分别是 applications、openai、geolocation-cn。它们随仓库文件更新，未自动追踪原始 YAML。每个文件头注明来源，转换版以 [GPL-3.0](rules/LICENSE) 提供。

配置没有远程管理密钥、家庭地址、服务器入口固定映射或设备授权。若使用域名节点，请为入口配置可信的 IP 映射，避免海外 DoH 因循环解析回退到直连。网关模式、系统授权、端口和设备接管需按新机器配置。配置文件本身不会覆盖本地修改。

---

[旧版 Home-Restore 同机恢复说明](Home-Restore.md) 仅供维护旧配置时参考。
