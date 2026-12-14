// Clash Verge Rev: 全局扩展脚本（桌面端 / Mihomo）
// 按需修改 CUSTOM_RULES、校园网 SOCKS 端口和策略组名称。
function main(content, profileName) {
  const SELECT = "🔰 选择节点";
  const CAMPUS = "校园网";
  const REJECT = "🛑 广告拦截";
  const FINAL = "🐟 漏网之鱼";
  const CAMPUS_PROXY = "HITSZ Connect Verge";
  // 内置 DIRECT 不会在 Verge 中保留延迟记录；此可配置直连出站用于测速。
  const DIRECT_TEST = "DIRECT 测速";

  const isPlainObject = (value) => value !== null && typeof value === "object" && !Array.isArray(value);
  // 只保留确有兼容性需求的条目；不要把整个 QQ / 腾讯 / Apple / Google 域名加入此处，
  // 否则会绕开 fake-ip，降低规则匹配与嗅探的一致性。
  const fakeIpFilter = [
    "+.lan", "+.local", "*.localdomain", "*.example", "*.invalid", "*.localhost", "*.test", "*.home.arpa",
    "+.msftconnecttest.com", "+.msftncsi.com",
    "localhost.ptlogin2.qq.com", "localhost.sec.qq.com", "localhost.work.weixin.qq.com",
    "+.srv.nintendo.net", "+.stun.playstation.net", "+.xboxlive.com",
    "stun.*.*", "stun.*.*.*", "+.stun.*.*", "+.stun.*.*.*",
    "+.pool.ntp.org", "time.apple.com", "time-ios.apple.com", "time1.cloud.tencent.com",
    "+.linksys.com", "+.linksyssmartwifi.com", "+.router.asus.com",
    // 音乐 App / 游戏如遇登录、播放或联机异常，再有针对性地添加域名即可。
  ];

  const domesticNameservers = [
    "https://dns.alidns.com/dns-query#DIRECT",
    "https://doh.pub/dns-query#DIRECT",
  ];
  // #策略组 让境外 DoH 请求随所选节点发出，避免直连被污染或阻断。
  const foreignNameservers = [
    `https://cloudflare-dns.com/dns-query#${SELECT}`,
    `https://dns.google/dns-query#${SELECT}`,
    `https://dns.quad9.net/dns-query#${SELECT}`,
  ];

  const dnsConfig = {
    enable: true,
    // Verge 是桌面客户端，避免占用 53 端口或向局域网暴露 DNS 服务。
    listen: "127.0.0.1:1053",
    ipv6: true,
    "use-system-hosts": true,
    "cache-algorithm": "arc",
    "prefer-h3": false,
    "respect-rules": true,
    "enhanced-mode": "fake-ip",
    "fake-ip-range": "198.18.0.1/16",
    "fake-ip-filter": fakeIpFilter,
    // 用国内 IP 直连 DoH，解析上游 DNS 主机名时也无需明文 53 端口。
    "default-nameserver": [
      "https://223.5.5.5/dns-query#DIRECT",
      "https://1.12.12.12/dns-query#DIRECT",
    ],
    // 默认查询只走代理 DoH，避免未知域名同时向国内和境外 DNS 查询。
    nameserver: foreignNameservers,
    // 节点服务器域名必须在代理建立前解析，故只放可直连的国内 DNS。
    "proxy-server-nameserver": domesticNameservers,
    // 国内域名使用国内加密 DNS 以获取本地 CDN；这些域名会被 DNS 服务商看到。
    // 其他域名仍使用上面的代理 DoH。显式列出常见站点，避免规则库遗漏子域名。
    "nameserver-policy": {
      "+.cn": domesticNameservers,
      "+.apple.com": domesticNameservers,
      "+.apple.com.cn": domesticNameservers,
      "+.cdn-apple.com": domesticNameservers,
      "+.qq.com": domesticNameservers,
      "+.jd.com": domesticNameservers,
      "+.taobao.com": domesticNameservers,
      "+.byte-test.com": domesticNameservers,
      "geosite:cn,geolocation-cn": domesticNameservers,
    },
  };

  const ruleProviderBase = {
    type: "http",
    behavior: "domain",
    format: "yaml",
    interval: 86400,
    // 更新规则集也使用所选代理；首次无可用节点时可暂时删除这一行排障。
    proxy: SELECT,
  };
  const ruleUrl = (name) => `https://cdn.jsdelivr.net/gh/Loyalsoldier/clash-rules@release/${name}.txt`;
  const domainRule = (name) => ({ ...ruleProviderBase, url: ruleUrl(name), path: `./ruleset/loyalsoldier/${name}.yaml` });
  const ipRule = (name) => ({ ...ruleProviderBase, behavior: "ipcidr", url: ruleUrl(name), path: `./ruleset/loyalsoldier/${name}.yaml` });
  const codingProviders = ["openai", "anthropic", "google-gemini", "cursor"];

  const ruleProviders = {
    reject: domainRule("reject"),
    icloud: domainRule("icloud"),
    apple: domainRule("apple"),
    google: domainRule("google"),
    private: domainRule("private"),
    direct: domainRule("direct"),
    proxy: domainRule("proxy"),
    gfw: domainRule("gfw"),
    greatfire: domainRule("greatfire"),
    "tld-not-cn": domainRule("tld-not-cn"),
    applications: { ...domainRule("applications"), behavior: "classical" },
    telegramcidr: ipRule("telegramcidr"),
    lancidr: ipRule("lancidr"),
    cncidr: ipRule("cncidr"),
  };
  for (const name of codingProviders) {
    ruleProviders[name] = {
      ...ruleProviderBase,
      url: `https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geosite/${name}.yaml`,
      path: `./ruleset/metacubex/${name}.yaml`,
    };
  }

  const codingSuffixes = [
    "ct.sendgrid.net", "intercom.io", "intercomcdn.com", "workos.com", "workoscdn.com", "hcaptcha.com",
    "antigravity.google.com", "antigravity.google.dev", "antigravity.dev", "antigravity.static.usercontent.goog",
    "gemini.google.dev", "geminicodeassist.google.com", "githubassets.com", "githubusercontent.com",
  ];
  const codingHosts = [
    "challenges.cloudflare.com", "js.stripe.com", "workos.imgix.net",
    "rum.browser-intake-datadoghq.com", "cdn.usefathom.com",
    "accounts.google.com", "accounts.googleusercontent.com", "developers.google.com", "auth.cloud.google",
    "lh3.googleusercontent.com", "lh5.googleusercontent.com", "modelsandbox.google.com",
    "aicode.clients.google.com", "aicode.clients6.google.com", "signaler-pa.clients6.google.com",
    "alkalicore-pa.clients.google.com", "alkalimakersuite-pa.clients.google.com",
    "webchannel-alkalimakersuite-pa.clients.google.com",
    "edgedl.me.gvt1.com", "us-central1-apt.pkg.dev", "us-central1-yum.pkg.dev",
    "accounts.spacexsi.com", "accounts.x.ai", "auth.x.ai", "api.x.ai", "grok.com", "auth.grok.com",
    "auth.grokipedia.com", "auth.grokusercontent.com", "cursor.blob.core.windows.net",
    "agent-stores.s3.amazonaws.com", "agent-stores.s3.us-east-1.amazonaws.com",
    "anysphere-binaries.s3.us-east-1.amazonaws.com", "registry.npmjs.org", "formulae.brew.sh",
  ];
  const codingGoogleApis = [
    "apihub", "cloudresourcemanager", "discoveryengine", "discoveryengine.mtls",
    "eu-discoveryengine", "eu-discoveryengine.mtls", "us-discoveryengine", "us-discoveryengine.mtls",
    "feedback-pa", "firebaselogging-pa", "identitytoolkit", "jetski-webchannel", "modelarmor",
    "oauth2", "oauth2.mtls", "openidconnect", "people", "play", "securetoken", "serviceusage",
    "storage", "sts", "www",
  ];
  const codingRules = [
    ...codingProviders.map(name => `RULE-SET,${name},${SELECT}`),
    ...codingSuffixes.map(domain => `DOMAIN-SUFFIX,${domain},${SELECT}`),
    ...codingHosts.map(host => `DOMAIN,${host},${SELECT}`),
    ...codingGoogleApis.map(api => `DOMAIN,${api}.googleapis.com,${SELECT}`),
    `DOMAIN-REGEX,^chatgpt-async-webps-prod-[a-z0-9-]+\\.webpubsub\\.azure\\.com$,${SELECT}`,
    `DOMAIN-REGEX,^antigravity-(cli-|hub-|ide-)?auto-updater-974169037036\\.us-central1\\.run\\.app$,${SELECT}`,
    `DOMAIN-REGEX,^([a-z0-9-]+-)?(aiplatform|businessaicode|cloudcode-pa|aicode|generativelanguage)(\\.[a-z0-9-]+\\.rep|\\.sandbox|\\.mtls)?\\.googleapis\\.com$,${SELECT}`,
  ];

  // 所有自定义规则必须放在通用规则集之前。规则字段中不要在逗号后留空格。
  const CUSTOM_RULES = [
    "DOMAIN-SUFFIX,apple.com,DIRECT",
    "DOMAIN-SUFFIX,apple.com.cn,DIRECT",
    "DOMAIN-SUFFIX,cdn-apple.com,DIRECT",
    "DOMAIN-SUFFIX, hf.co,DIRECT",
    "DOMAIN,vpn.hust.edu.cn,DIRECT",
    `DOMAIN-SUFFIX,hust.edu.cn,${CAMPUS}`,
    `IP-CIDR,202.114.0.0/16,${CAMPUS},no-resolve`,
    `IP-CIDR,211.68.0.0/16,${CAMPUS},no-resolve`,
    `DOMAIN-SUFFIX,github.com,${SELECT}`,
    // Google 登录页的交互脚本依赖 gstatic，必须与登录请求一起走代理。
    `DOMAIN-SUFFIX,gstatic.com,${SELECT}`,
    `DOMAIN-SUFFIX,ipv6boy.xyz,${SELECT}`,
    `DOMAIN-SUFFIX,edaplayground.com,${SELECT}`,
    `DOMAIN-SUFFIX,docker.io,${SELECT}`,
    "DOMAIN-SUFFIX,byr.pt,DIRECT",
    "DOMAIN-SUFFIX,pandapt.net,DIRECT",
    "DOMAIN-SUFFIX,acm.org,DIRECT",
    "DOMAIN-SUFFIX,ieee.org,DIRECT",
    `DOMAIN,hdlbits.01xz.net,${SELECT}`,
    `DOMAIN,sub.198477.xyz,${SELECT}`,
    "DOMAIN-SUFFIX,steamcontent.com,DIRECT",
    "DOMAIN-SUFFIX,steamstatic.com,DIRECT",
    "DOMAIN-SUFFIX,steamserver.net,DIRECT",
    "DOMAIN-SUFFIX,test.steampowered.com,DIRECT",
    "DOMAIN-SUFFIX,rmbgame.net,DIRECT",
    "DOMAIN,clash.razord.top,DIRECT",
    "DOMAIN,local.adguard.org,DIRECT",
    "DOMAIN,yacd.haishan.me,DIRECT",
    `DOMAIN,injections.adguard.org,${SELECT}`,
    `DOMAIN,垃圾场珀.com,${SELECT}`,
    `DOMAIN,垃圾场六.com,${SELECT}`,
    `DOMAIN-SUFFIX,akamaized.net,${SELECT}`,
  ];

  // 仅将常见 STUN/TURN 流量交给代理，其余 UDP 继续按原有规则分流。
  // 端口匹配也覆盖直接使用 IP 的请求，但这些端口上的游戏语音等也会走代理。
  // 这不是协议识别：未列出的服务器使用其他端口时，仍按普通规则处理。
  const stunMatchers = [
    "DST-PORT,3478",
    "DST-PORT,5349",
    "DST-PORT,19302",
    "DOMAIN,stun.cloudflare.com",
    "DOMAIN,turn.cloudflare.com",
    "DOMAIN,stun.l.google.com",
    "DOMAIN,stun1.l.google.com",
    "DOMAIN,stun2.l.google.com",
    "DOMAIN,stun3.l.google.com",
    "DOMAIN,stun4.l.google.com",
  ];
  const stunRule = `AND,((NETWORK,UDP),(OR,(${stunMatchers.map((rule) => `(${rule})`).join(",")})))`;

  const rules = [
    "GEOIP,LAN,DIRECT,no-resolve",
    `${stunRule},${SELECT}`,
    // 仅在匹配上述范围且节点不支持 UDP 时拒绝，避免继续落入直连规则。
    `${stunRule},REJECT`,
    ...CUSTOM_RULES,
    ...codingRules,
    "RULE-SET,applications,DIRECT",
    "RULE-SET,private,DIRECT",
    `RULE-SET,reject,${REJECT}`,
    "RULE-SET,icloud,DIRECT",
    "RULE-SET,apple,DIRECT",
    `RULE-SET,google,${SELECT}`,
    `RULE-SET,tld-not-cn,${SELECT}`,
    `RULE-SET,gfw,${SELECT}`,
    `RULE-SET,greatfire,${SELECT}`,
    `RULE-SET,telegramcidr,${SELECT}`,
    "RULE-SET,lancidr,DIRECT,no-resolve",
    "RULE-SET,cncidr,DIRECT,no-resolve",
    "RULE-SET,direct,DIRECT",
    `RULE-SET,proxy,${SELECT}`,
    "GEOIP,LAN,DIRECT,no-resolve",
    "GEOIP,CN,DIRECT,no-resolve",
    `MATCH,${FINAL}`,
  ];

  const existingProxies = Array.isArray(content.proxies) ? content.proxies.filter(isPlainObject) : [];
  // 在加入本地出站前记录订阅节点，主选择组只显示这些节点和可测速直连。
  const subscriptionProxyNames = [...new Set(
    existingProxies.map((proxy) => proxy.name).filter((name) =>
      typeof name === "string" && name && name !== CAMPUS_PROXY && name !== DIRECT_TEST
    )
  )];
  if (!existingProxies.some((proxy) => proxy.name === DIRECT_TEST)) {
    existingProxies.push({ name: DIRECT_TEST, type: "direct", udp: true });
  }
  if (!existingProxies.some((proxy) => proxy.name === CAMPUS_PROXY)) {
    existingProxies.push({ name: CAMPUS_PROXY, type: "socks5", server: "127.0.0.1", port: 11080, udp: true });
  }
  // select 组同样支持健康检查；DIRECT 在该组中，所以会一并得到延迟数据。
  // 这只负责测速，不会自动切换你手动选定的节点。
  const selectionHealthCheck = {
    url: "https://www.gstatic.com/generate_204",
    interval: 300,
    timeout: 5000,
    lazy: true,
    "max-failed-times": 3,
  };
  const groups = [
    { ...selectionHealthCheck, name: SELECT, type: "select", proxies: [...subscriptionProxyNames, DIRECT_TEST] },
    { name: REJECT, type: "select", proxies: ["REJECT", "DIRECT", SELECT] },
    { name: FINAL, type: "select", proxies: [SELECT, "DIRECT", "REJECT"] },
    { name: CAMPUS, type: "select", proxies: ["DIRECT", CAMPUS_PROXY] },
  ];

  content.proxies = existingProxies;
  content.dns = dnsConfig;
  // 保留 Verge 的 TUN 开关和自定义劫持地址。OpenSurge 的下游 IPv6 另由
  // opensurge/dns-guard.yaml 接管，避免在订阅里重复添加 LAN-DNS 出站。
  const tun = isPlainObject(content.tun) ? content.tun : {};
  const hijack = Array.isArray(tun["dns-hijack"]) ? tun["dns-hijack"] : [];
  content.tun = { ...tun, "dns-hijack": [...new Set([...hijack, "any:53", "tcp://any:53"])] };
  content["proxy-groups"] = groups;
  content["rule-providers"] = ruleProviders;
  content.rules = rules;
  content["unified-delay"] = true;
  content["tcp-concurrent"] = true;
  content.profile = { ...(isPlainObject(content.profile) ? content.profile : {}), "store-selected": true, "store-fake-ip": true };
  content.sniffer = {
    enable: true,
    sniff: {
      TLS: { ports: [443, 8443] },
      HTTP: { ports: [80, "8080-8880"], "override-destination": true },
    },
  };
  content["geodata-mode"] = true;
  content["geo-auto-update"] = true;
  content["geo-update-interval"] = 24;
  content["geox-url"] = {
    geoip: "https://github.com/MetaCubeX/meta-rules-dat/releases/download/latest/geoip-lite.dat",
    geosite: "https://github.com/MetaCubeX/meta-rules-dat/releases/download/latest/geosite.dat",
    mmdb: "https://github.com/MetaCubeX/meta-rules-dat/releases/download/latest/country-lite.mmdb",
  };

  return content;
}
