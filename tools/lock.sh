#!/bin/bash
# Used during the session to keep this repository encrypted at rest while any subject was running.
# Kept here as a record of how blinding was done. The passphrase was never written to disk.
#   KXP=<passphrase> /opt/kx <command...>   decrypt, run the command in /opt/k, encrypt again
#   KXP=<passphrase> /opt/kx unlock         decrypt and leave it open
#   KXP=<passphrase> /opt/kx lock           encrypt and remove the plaintext
set -euo pipefail
: "${KXP:?set KXP}"
if [ -f /opt/k.enc ] && [ ! -d /opt/k ]; then
  openssl enc -d -aes-256-cbc -pbkdf2 -pass env:KXP -in /opt/k.enc | tar -xz -C /opt
fi
[ "${1:-}" = unlock ] && { echo open; exit 0; }
rc=0
if [ "${1:-}" != lock ]; then (cd /opt/k && "$@") || rc=$?; fi
tar -cz -C /opt k | openssl enc -aes-256-cbc -pbkdf2 -pass env:KXP -out /opt/k.enc.tmp
openssl enc -d -aes-256-cbc -pbkdf2 -pass env:KXP -in /opt/k.enc.tmp | tar -tz >/dev/null
[ -f /opt/k.enc ] && mv /opt/k.enc /opt/k.enc.bak
mv /opt/k.enc.tmp /opt/k.enc
rm -rf /opt/k
exit $rc
