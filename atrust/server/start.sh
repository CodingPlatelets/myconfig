#!/bin/sh
set -eu

# Supply credentials without the upstream startup script's password logging.
unset SOCKS_USER SOCKS_PASSWD
IFS=: read -r username password < /run/secrets/credentials
IFS= read -r PASSWORD < /run/secrets/vnc-password
case "$username" in
    atrust_*) suffix=${username#atrust_} ;;
    *) exit 1 ;;
esac
case "$suffix" in
    ''|*[!a-z0-9_]*) exit 1 ;;
esac
case "$password" in
    ''|*[!a-zA-Z0-9_-]*) exit 1 ;;
esac
case "$PASSWORD" in
    ''|*[!a-zA-Z0-9_-]*) exit 1 ;;
esac
[ "${#username}" -le 32 ]
[ "${#password}" -ge 24 ]
[ "${#password}" -le 127 ]
[ "${#PASSWORD}" -eq 8 ]
export PASSWORD

if ! id "$username" >/dev/null 2>&1; then
    useradd -M -s /usr/sbin/nologin "$username"
fi
printf '%s:%s\n' "$username" "$password" | chpasswd

umask 077
# Preserve the original configs across restarts and regenerate the authenticated variants.
for config in /etc/danted.conf.sample /etc/tinyproxy.conf; do
    if [ ! -f "$config.atrust-base" ]; then
        cp "$config" "$config.atrust-base"
    fi
done
# Only authenticated TCP CONNECT is supported through the TLS frontend.
grep -q '^socks pass {' /etc/danted.conf.sample.atrust-base
{
    sed -e 's/^socksmethod: none$/socksmethod: username/' \
        -e '/^socks pass {/,$d' /etc/danted.conf.sample.atrust-base
    cat <<EOF
socks pass {
    from: 0/0 to: 0/0
    command: connect
    socksmethod: username
    user: $username
}
EOF
} > /etc/danted.conf.sample
grep -qx 'socksmethod: username' /etc/danted.conf.sample
grep -q "^ *user: $username\$" /etc/danted.conf.sample

chmod 600 /etc/tinyproxy.conf
{
    sed '/^BasicAuth[[:space:]]/d' /etc/tinyproxy.conf.atrust-base
    printf '\nBasicAuth %s %s\n' "$username" "$password"
} > /etc/tinyproxy.conf

umask 022
exec /usr/local/bin/start.sh
