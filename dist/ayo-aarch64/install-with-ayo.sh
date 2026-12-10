#!/bin/bash
# Install the adjacent local package through Ayo's normal transaction engine.
set -euo pipefail
[[ $(uname -s) == Linux && $(uname -m) == aarch64 ]] || {
    echo "Axon package requires Linux aarch64." >&2; exit 1;
}
[[ $(id -u) == 0 ]] || { echo "Run as root." >&2; exit 1; }
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
ayo_bin=${AYO:-$(command -v ayo)}
# Retain the configured persistent database and transaction history.
conf=${KPPM_CONF:-/etc/kryptoport.conf}
[[ ! -f $conf ]] || source "$conf"
db=${KPPM_DB:-${KPPM_ROOT:-/var/lib/kryptoport}/db}
transactions=${KPPM_TRANSACTIONS:-${KPPM_ROOT:-/var/lib/kryptoport}/transactions}
[[ $db == /* && $transactions == /* ]] || {
    echo "Ayo database and transaction paths must be absolute." >&2; exit 1;
}
# Runtime dependencies are part of the KryptOS base image, not recipe packages.
# No compiler or Krypton standard library is needed by the static executable.
/usr/bin/python3 -I -c 'import ctypes, termios; ctypes.CDLL("libpam.so.0"); ctypes.CDLL("libpam_misc.so.0")'
scratch=$(mktemp -d /tmp/axon-ayo.XXXXXX)
trap 'rm -rf "$scratch"' EXIT
cp "$here/index" "$scratch/index.aarch64"
# Keep the local repository index isolated from the signed remote index.
# Ayo still checks the archive's SHA-256 against this local index.
KPPM_CONF=/dev/null KPPM_ROOT="$scratch" KPPM_TREE="$here/tree" \
KPPM_DB="$db" KPPM_TRANSACTIONS="$transactions" KPPM_ARCH=aarch64 \
KPPM_CACHE="$scratch/src" KPPM_BINCACHE="$scratch/bin" \
KPPM_BINREPO_URL="file://$here" "$ayo_bin" install axon
