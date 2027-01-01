# SENTINEL monitoring timers

These turn the two hand-run checkers into automatic jobs:

- `gateway-check.*` runs `net/gateway_check.py` every 15 min (ARP-table / gateway-MAC spoof check).
- `cert-expiry.*`  runs `net/cert_expiry.sh` once a day at 09:00 (certificate-expiry warning).

Both run as user `vinay` from the repo root (they read your own device list and
certificates, which are not world-readable). They only read; they send no packets.

## Install (needs sudo)

    sudo cp net/systemd/gateway-check.service net/systemd/gateway-check.timer \
            net/systemd/cert-expiry.service  net/systemd/cert-expiry.timer \
            /etc/systemd/system/
    sudo systemctl daemon-reload
    sudo systemctl enable --now gateway-check.timer cert-expiry.timer

## Check

    systemctl list-timers 'gateway-check*' 'cert-expiry*'   # next/last run
    systemctl --failed                                      # an alert shows here
    journalctl -u gateway-check.service --since today       # what the ARP check said
    journalctl -u cert-expiry.service  --since today        # what the cert check said

A gateway MISMATCH (exit 1) or "cannot check" (exit 2) makes the service unit
show as **failed**, so `systemctl --failed` is the one-line "is anything wrong?".

## Run once by hand (no install)

    systemctl start gateway-check.service && journalctl -u gateway-check.service -n 20

## Remove

    sudo systemctl disable --now gateway-check.timer cert-expiry.timer
    sudo rm /etc/systemd/system/{gateway-check,cert-expiry}.{service,timer}
    sudo systemctl daemon-reload
