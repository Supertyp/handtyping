#!/usr/bin/env bash
# Fetch the system libraries headless Chromium needs (NSS/NSPR) without sudo:
# download the Ubuntu packages and unpack them into ~/.cache. The browser tests
# (tests/conftest.py) add the folder to LD_LIBRARY_PATH automatically.
# Not needed if `sudo apt-get install libnss3 libnspr4` is possible.
set -euo pipefail
DEST="${HOME}/.cache/handtyping-browser-libs"
mkdir -p "${DEST}/debs"
cd "${DEST}/debs"
apt-get download libnss3 libnspr4
for deb in *.deb; do dpkg -x "${deb}" "${DEST}/root"; done
echo "Libraries unpacked to ${DEST}/root/usr/lib/x86_64-linux-gnu"
