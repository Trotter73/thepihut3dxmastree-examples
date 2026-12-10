#!/bin/sh
# Install Pi Hut red 3D Xmas tree as a systemd service that starts at boot.
# Run it from the folder you cloned, as the user that should run it (not with sudo): ./install-service.sh
set -eu

here=$(cd "$(dirname "$0")" && pwd)
user=$(id -un)
service=xmastree.service

if [ "$user" = root ]; then
    echo "Run this as your normal user (it uses sudo itself), not as root." >&2
    exit 1
fi
if ! command -v systemctl >/dev/null 2>&1; then
    echo "systemd was not found: this needs a systemd based system such as Raspberry Pi OS." >&2
    exit 1
fi

# Two services driving the same LEDs fight over the pins: stop if one already exists under another name.
for other in /etc/systemd/system/*.service; do
    [ "$(basename "$other")" = "$service" ] && continue
    if grep -qs "$here/main.py" "$other"; then
        name=$(basename "$other")
        echo "$name already runs $here/main.py. Disable it first, then run this again:" >&2
        echo "    sudo systemctl disable --now $name" >&2
        exit 1
    fi
done

sed -e "s|^User=.*|User=$user|" \
    -e "s|/home/pi/thepihut3dxmastree-examples|$here|g" \
    "$here/$service" | sudo tee "/etc/systemd/system/$service" >/dev/null

sudo systemctl daemon-reload
sudo systemctl enable --now "$service"

echo "Installed and started $service for user $user from $here"
echo "Check it with:  systemctl status $service      Logs:  journalctl -u $service -f"
