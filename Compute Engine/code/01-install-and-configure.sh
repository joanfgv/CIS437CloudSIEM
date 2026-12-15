#!/usr/bin/env bash
# Reproduction script for the Compute Engine VM's Ops Agent configuration.
# This is a documented setup recipe; it was packaged after the original VM setup.
# Run manually INSIDE an authorized Ubuntu Compute Engine VM, only if recreating it.
# It installs the Google Cloud Ops Agent if needed and replaces the logging pipeline.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONFIG="$SCRIPT_DIR/ops-agent-config.yaml"

# Ubuntu 26.04 in our VM intermittently denied commands via sudo-rs;
# the legacy sudo.ws binary worked. Do not require sudo.ws on other images.
if sudo true 2>/dev/null; then
  SUDO=(sudo)
elif [[ -x /usr/bin/sudo.ws ]] && /usr/bin/sudo.ws true; then
  SUDO=(/usr/bin/sudo.ws)
else
  echo 'ERROR: No working administrator command; check VM SSH/IAM permissions.' >&2
  exit 1
fi

if ! dpkg-query -W -f='${Status}' google-cloud-ops-agent 2>/dev/null | grep -q 'install ok installed'; then
  echo 'Installing Google Cloud Ops Agent from Google official package repository...'
  curl -fsSLo /tmp/add-google-cloud-ops-agent-repo.sh \
    https://dl.google.com/cloudagents/add-google-cloud-ops-agent-repo.sh
  "${SUDO[@]}" bash /tmp/add-google-cloud-ops-agent-repo.sh --also-install
fi

# Preserve any existing custom config before replacing it.
"${SUDO[@]}" mkdir -p /etc/google-cloud-ops-agent
if "${SUDO[@]}" test -f /etc/google-cloud-ops-agent/config.yaml; then
  "${SUDO[@]}" cp /etc/google-cloud-ops-agent/config.yaml \
    "/etc/google-cloud-ops-agent/config.yaml.backup.$(date +%Y%m%d%H%M%S)"
fi
"${SUDO[@]}" cp "$CONFIG" /etc/google-cloud-ops-agent/config.yaml
"${SUDO[@]}" systemctl restart google-cloud-ops-agent
"${SUDO[@]}" systemctl status 'google-cloud-ops-agent*' --no-pager
printf '\nAgent configured. Run 02-test-local-ssh.sh, then verify Cloud Logging.\n'
