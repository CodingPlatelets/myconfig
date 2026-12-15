# Home-Restore 同机恢复

仅适用于保留了下列本地依赖的设备。新设备请使用 [Home-Portable](README.md)。

打开 Surge 的配置列表，选择 **Home-Restore**。要切回原配置，选择 **Home-Gateway**。恢复通过切换配置生效，不会改写原配置。切换可能使部分连接重建。

[下载 Home-Restore.conf](https://raw.githubusercontent.com/CodingPlatelets/myconfig/main/surge/Home-Restore.conf) · [Surge 配置分段引用](https://manual.nssurge.com/profile/format.html) · [动态引用节点](https://manual.nssurge.com/policy-groups/policy-including.html)

### Home-Restore 保留哪些内容

- 本文件提供加密 DNS、域名映射、分流规则和四个策略组。选择节点组自动读取本地代理，过滤校园网专用出口。请在策略页确认选中的出口。
- 同目录的 `Home-Gateway.conf` 只提供 `[Proxy]` 段，包含当前节点、直连测速和校园网 SOCKS5。修改节点后重新加载恢复配置即可读取。不要删除或重命名这个文件。通过恢复配置编辑引用的节点也可能写回源文件。
- 同目录的 `Home-Private.dconf` 保留本机管理参数、DHCP、网关 DNS、上游入口和远程管理直连规则。不要公开这个文件。
- 相对于配置目录的 `../HomeRules/lists/` 提供 18 份分流列表和 2 份 DNS 列表。两套配置共用 mini 上已有的每日更新任务。规则列表更新和代理节点订阅互相独立。

### Home-Restore 适用范围

适用于已经准备好上述本地文件的 Surge Mac 6.13+。GitHub 文件是公开配置快照，不含节点订阅，也不会自动覆盖已安装的配置。若要取回仓库版本，在 Surge 配置目录中备份并替换同名恢复文件，再重新加载。网关虚拟机、系统授权及设备接管状态需单独确认。
