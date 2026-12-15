#!/usr/bin/env bash
# Reproduce only the user's controlled, local SSH test.
# Does NOT attempt access to any remote system or change firewall rules.
# Verify Cloud Logging separately with the queries in ../queries/.
set -euo pipefail

if sudo true 2>/dev/null; then
  SUDO=(sudo)
elif [[ -x /usr/bin/sudo.ws ]] && /usr/bin/sudo.ws true; then
  SUDO=(/usr/bin/sudo.ws)
else
  echo 'ERROR: No working administrator command (sudo or sudo.ws).' >&2
  exit 1
fi

printf '\n[1/3] Writing a warning-level test entry to the systemd journal...\n'
printf 'SIEM_OPS_AGENT_TEST\n' | systemd-cat -t siem-test -p warning
"${SUDO[@]}" journalctl -t siem-test -n 10 --no-pager

printf '\n[2/3] Attempting a login as a nonexistent user over loopback...\n'
printf 'Expected outcome: Permission denied (publickey) or another SSH auth failure.\n'
if ssh -o BatchMode=yes -o ConnectTimeout=5 \
  -o StrictHostKeyChecking=accept-new \
  -o UserKnownHostsFile=/dev/null \
  invalid_siem_user@127.0.0.1; then
  echo 'WARNING: SSH unexpectedly returned success; inspect VM accounts/configuration.' >&2
else
  echo 'SSH command exited nonzero; inspect journal below to confirm it was an auth failure.'
fi

printf '\n[3/3] Recent SSH journal entries (look for invalid_siem_user):\n'
"${SUDO[@]}" journalctl -u ssh --since '10 minutes ago' --no-pager
printf '\nNext: use Google Cloud Logs Explorer queries in ../queries/ to verify export.\n'
