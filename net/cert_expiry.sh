#!/usr/bin/env bash
# Show how many days each SENTINEL certificate has left, and warn when one is close to expiring.
# Reads certificates only (public files). It never opens a private key.
#
# Run:  bash net/cert_expiry.sh            # warn threshold 60 days
#       bash net/cert_expiry.sh 90         # warn threshold 90 days
# Exit code: 0 = all fine, 1 = something is expired or inside the warning window.
set -u
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WARN_DAYS="${1:-60}"
worst=0

check() {                                  # check <label> <certificate file>
  local label=$1 file=$2
  [ -f "$file" ] || return
  local end secs days status
  end=$(openssl x509 -in "$file" -noout -enddate 2>/dev/null | cut -d= -f2) || return
  [ -n "$end" ] || return
  secs=$(date -d "$end" +%s)
  days=$(( (secs - $(date +%s)) / 86400 ))
  if   [ "$days" -lt 0 ];            then status="EXPIRED";  worst=1
  elif [ "$days" -lt "$WARN_DAYS" ]; then status="RENEW SOON"; worst=1
  else                                    status="ok"
  fi
  printf '%-34s %5s days left  (%s)  %s\n' "$label" "$days" "$(date -d "$end" +%F)" "$status"
}

echo "Warning window: $WARN_DAYS days"
echo "--- TLS (MQTT, mTLS) ---"
for f in ca server client mosquitto; do check "certs/$f.crt" "$REPO/certs/$f.crt"; done
check "installed broker cert" /etc/mosquitto/certs/mosquitto.crt
echo "--- SROS2 keystore ---"
check "sros2 CA" "$REPO/sros2_keystore/public/ca.cert.pem"
for d in "$REPO"/sros2_keystore/enclaves/sentinel/*/; do
  check "enclave $(basename "$d")" "$d/cert.pem"
done
exit $worst
