# Screenshot evidence guide — Compute Engine VM

All six images are the original screenshots captured during the December 9, 2026 validation, renamed for clarity. No logs or statuses have been modified.

## Core proof (recommended for the final report)

1. **01-ops-agent-config-and-logging-status.webp:** Shows `/etc/google-cloud-ops-agent/config.yaml` with the `systemd_journald` receiver, the successful agent restart, and the logging component's running status.
2. **05-failed-ssh-test-linux-journal.png:** Shows a controlled local SSH login failure (`invalid_siem_user@127.0.0.1`) and its matching journal entry (`Invalid user ... from 127.0.0.1`).
3. **06-matching-failed-ssh-cloud-logging.webp:** Shows the corresponding failed-login event in Google Cloud Logs Explorer; the structured `jsonPayload.MESSAGE` is visible.

## Supporting proof (optional)

4. **02-ops-agent-metrics-and-main-status.webp:** Main agent and metrics agent status; main agent being `active (exited)` is normal here, while the metrics component shows `active (running)`.
5. **03-test-message-cloud-logging.webp:** The warning-level `SIEM_OPS_AGENT_TEST` event appears in Logs Explorer.
6. **04-invalid-ssh-events-cloud-logging.webp:** Lists multiple invalid-SSH-user events, including the controlled local test and other attempts from external IP addresses.

**Slide usage:** VM setup slide → `01`. SSH demo slide → side-by-side `05` and `06`. Other images are backups for the final README/report.

**Security note:** Some screenshots contain public source IPs from unsolicited authentication attempts. They are evidence of failed attempts, *not* evidence that an attacker successfully logged in. Check network exposure before leaving the VM running outside supervised tests.
