#!/bin/sh
set -eu

cd "$(dirname "$0")"

if [ "$#" -ne 1 ]; then
    echo "用法: sh init.sh <客户端将使用的代理 DNS 名称或 IPv4 地址>" >&2
    exit 1
fi
host=$1
case "$host" in
    ''|*[!a-zA-Z0-9.-]*|.*|*..*|*.) echo "无效的代理地址" >&2; exit 1 ;;
esac
case "$host" in
    *[!0-9.]*) san="DNS:$host" ;;
    *) san="IP:$host" ;;
esac
if [ -e .env ] || [ -e secrets ]; then
    echo ".env 或 secrets 已存在，停止初始化以免覆盖配置。" >&2
    exit 1
fi

umask 077
mkdir secrets
username="atrust_$(openssl rand -hex 6)"
password=$(openssl rand -hex 32)
printf '%s:%s\n' "$username" "$password" > secrets/credentials
openssl rand -hex 4 > secrets/vnc-password
openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -days 365 \
    -subj "/CN=$host" -addext "subjectAltName=$san" -addext "extendedKeyUsage=serverAuth" \
    -keyout secrets/server.key -out secrets/server.crt
cat secrets/server.crt secrets/server.key > secrets/server.pem

printf 'ATRUST_TLS_UID=%s\nATRUST_TLS_GID=%s\n' "$(id -u)" "$(id -g)" > .env
echo "初始化完成。请将 secrets/server.crt 安全复制给客户端。"
