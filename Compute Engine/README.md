# Compute Engine VM — Cloud SIEM

**Contributor:** Eli Assaf  
**Google Cloud project:** `cloud-siem-515216` (**Cloud SIEM**, not `SIEMProject`)  
**VM:** `siem-vm` (`siem-vm.c.cloud-siem-515216.internal`)  
**Operating system observed:** Ubuntu 26.04.1 LTS  
**Verification:** December 9, 2026

## Overview

The Compute Engine VM is the log-generating and log-collection stage of the group's cloud-based SIEM. Ubuntu records system events, including SSH authentication failures, using `systemd-journald`. The Google Cloud Ops Agent reads these journal entries using a receiver named `siem_journald` and forwards them to Google Cloud Logging. This was tested with a controlled failed SSH login using an invalid username on the VM itself.

**This folder documents only the VM component.** Cloud Logging sink routing, Pub/Sub, Cloud Run detection, and BigQuery alert storage are handled by other team members.

### Where it fits in the group architecture

```text
Compute Engine VM (Eli) -> systemd-journald -> Google Cloud Ops Agent
  -> Cloud Logging (Eli validates receipt; Dylan manages sink)
  -> Pub/Sub (Joan) -> Cloud Run analyzer (Michael) -> BigQuery alerts (Michael)
```

This VM-to-Cloud-Logging portion was verified. Successful delivery of an alert into BigQuery is a separate **group end-to-end test**, and is not claimed here.

## Folder contents

```text
Compute Engine/
├── README.md                               # This document
├── code/
│   ├── ops-agent-config.yaml              # Exact YAML verified on the VM
│   ├── 01-install-and-configure.sh         # Optional recreation script, not a record of an executed script
│   └── 02-test-local-ssh.sh                # Optional controlled local test script
├── queries/
│   ├── 01-test-log.lql                     # Find the warning test event
│   ├── 02-invalid-ssh.lql                  # Find the controlled invalid-user event
│   └── 03-all-journal.lql                  # Browse the journald receiver's log entries
└── screenshots/
    ├── README.md                          # Evidence list and placement guidance
    ├── 01-ops-agent-config-and-logging-status.webp
    ├── 02-ops-agent-metrics-and-main-status.webp
    ├── 03-test-message-cloud-logging.webp
    ├── 04-invalid-ssh-events-cloud-logging.webp
    ├── 05-failed-ssh-test-linux-journal.png
    └── 06-matching-failed-ssh-cloud-logging.webp
```

The VM did not require a custom Flask or Python application. The core VM "code" is the Ops Agent YAML configuration; the shell scripts and saved Logs Explorer queries are included to make the work reproducible. The shell scripts were prepared for this submission after the original manual setup; they are **not** presented as scripts that were executed during the original demonstration.

## Environment and permissions

- Compute Engine VM with Ubuntu Linux and an SSH server.
- Google Cloud Ops Agent, with Cloud Logging and Monitoring APIs enabled in the selected project.
- A VM service account able to write to Cloud Logging (`roles/logging.logWriter`). The Ops Agent's metrics component also uses `roles/monitoring.metricWriter`.
- Administrator privileges within the VM to install/configure/restart the agent.
- Access to Logs Explorer in project `cloud-siem-515216`.

The VM's system journal was observed under `/var/log/journal/<machine-id>/`. The receiver reads from `systemd-journald` itself; the machine ID is **not** entered as a file path in the agent's YAML.

## Original manual setup (for reproduction)

### 1. Create or start the VM

In Google Cloud Console, select project `cloud-siem-515216`, then **Compute Engine → VM instances**. Use the existing `siem-vm` or create a new Ubuntu VM if recreating from scratch. Connect using SSH. The original VM was configured through the console rather than a Terraform file.

### 2. Confirm journald and SSH are available

```bash
hostname
cat /etc/os-release
cat /etc/machine-id
sudo ls -la /var/log/journal/
sudo journalctl -u ssh -n 20 --no-pager
```

On the observed VM, the journal directory was present and the SSH service was logging activity.

### 3. Install the Ops Agent

The original installation used Google's official script:

```bash
sudo apt-get update
curl -sSO https://dl.google.com/cloudagents/add-google-cloud-ops-agent-repo.sh
sudo bash add-google-cloud-ops-agent-repo.sh --also-install
```

An optional repeatable installation/setup script is provided in `code/01-install-and-configure.sh`; it should only be executed intentionally on a VM that needs this configuration.

### 4. Configure journald collection

The installed agent reads its configuration from `/etc/google-cloud-ops-agent/config.yaml`. Its **verified** contents are stored separately in [`code/ops-agent-config.yaml`](code/ops-agent-config.yaml):

```yaml
logging:
  receivers:
    siem_journald:
      type: systemd_journald

  service:
    pipelines:
      default_pipeline:
        receivers: [siem_journald]
```

Save this configuration on the VM and restart:

```bash
sudo systemctl restart google-cloud-ops-agent
sudo systemctl status 'google-cloud-ops-agent*' --no-pager
```

The successful test showed the logging component running and the metrics component running. `google-cloud-ops-agent.service` may show `active (exited)` because it is a service launcher; this was normal in the captured status output.

> **Administrator-access issue encountered:** On Ubuntu 26.04.1, the user `assafe` intermittently received `sudo: I'm sorry assafe. I'm afraid I can't do that`. The alternate `/usr/bin/sudo.ws` command successfully ran privileged checks, such as `/usr/bin/sudo.ws whoami` and `journalctl`. If `sudo` fails, verify permissions and, where available, try `/usr/bin/sudo.ws` instead. This does not change or justify weakening IAM permissions.

## Validation performed on December 9, 2026

### A. Warning-level journal test

The following was run on the VM:

```bash
echo "SIEM_OPS_AGENT_TEST" | systemd-cat -t siem-test -p warning
/usr/bin/sudo.ws journalctl -t siem-test -n 10 --no-pager
```

The journal contained the test string. The same test string subsequently appeared in Logs Explorer for `siem-vm`, with `WARNING` severity. Evidence: [`screenshots/03-test-message-cloud-logging.webp`](screenshots/03-test-message-cloud-logging.webp).

### B. Failed SSH authentication test

This **local loopback-only** test used a nonexistent Linux account:

```bash
ssh -o BatchMode=yes -o ConnectTimeout=5 \
  -o StrictHostKeyChecking=accept-new \
  -o UserKnownHostsFile=/dev/null \
  invalid_siem_user@127.0.0.1
```

The SSH command printed `Permission denied (publickey)`. The local journal check was:

```bash
/usr/bin/sudo.ws journalctl -u ssh --since '10 minutes ago' --no-pager
```

A local journal entry showed:

```text
Invalid user invalid_siem_user from 127.0.0.1 port 37638
```

The same event was later found in Cloud Logging for the `siem-vm` resource, with `INFO` severity and a structured `jsonPayload.MESSAGE`. Evidence: [`screenshots/05-failed-ssh-test-linux-journal.png`](screenshots/05-failed-ssh-test-linux-journal.png) and [`screenshots/06-matching-failed-ssh-cloud-logging.webp`](screenshots/06-matching-failed-ssh-cloud-logging.webp).

### C. Logs Explorer searches

Open [Logs Explorer for this project](https://console.cloud.google.com/logs/query?project=cloud-siem-515216), use a date/time range covering the verification event, and run one of the included `.lql` queries:

**Warning test:**

```text
resource.type="gce_instance"
SEARCH("SIEM_OPS_AGENT_TEST")
```

**Controlled SSH failure:**

```text
resource.type="gce_instance"
SEARCH("invalid_siem_user")
```

**All entries from the configured journal receiver:**

```text
resource.type="gce_instance"
log_id("siem_journald")
```

The saved query examples are included individually under `queries/`. The screenshot results date from **December 9, 2026**, so set an appropriate **absolute time range** if verifying older evidence later. Running the query with "Last 1 hour" on another date won't find the historical tests.

## Results and scope of completion

| Check | Observed result |
|---|---|
| VM created and SSH accessible | Successful |
| `systemd-journald` contains system and SSH logs | Successful |
| Google Cloud Ops Agent installed | Successful |
| `systemd_journald` receiver configured | Verified in YAML |
| Ops Agent services restarted | Successful; logging/metrics components running |
| Test journal entry visible in Cloud Logging | Successful; `WARNING` |
| Controlled invalid-user SSH login logged locally | Successful |
| Same invalid-user event visible in Cloud Logging | Successful; `INFO` |
| Delivery through Pub/Sub/Cloud Run to BigQuery | Outside this VM component; verify during group demonstration |

## Handoff to the rest of the group

The VM-to-Cloud-Logging portion of the SIEM was verified. The controlled failure is identifiable by `Invalid user invalid_siem_user from 127.0.0.1`, and its message arrived as `jsonPayload.MESSAGE` with `INFO` severity. This matters because the original Cloud Logging sink described in the group's progress report used `severity >= WARNING` and therefore could **exclude** the failed SSH entries. The sink owner should check/update that filter as needed before the end-to-end demo. This README does not modify another team member's service.

The VM's logs also included unsolicited invalid SSH login attempts from external IP addresses. These indicate internet-facing SSH activity, not successful compromise. Confirm with the team whether the VM is intentionally exposed as a honeypot; otherwise restrict administration (for example, via Google Cloud IAP or an appropriately scoped firewall rule). Avoid distributing credentials or SSH private keys in the submission.

## Troubleshooting

| Problem | Check |
|---|---|
| `sudo` denies commands | Test `/usr/bin/sudo.ws whoami` on the observed Ubuntu 26.04 VM; verify authorized admin/group access |
| Ops Agent won't restart | Validate `config.yaml` indentation and check `systemctl status 'google-cloud-ops-agent*'` |
| No SSH entry locally | Check `journalctl -u ssh` and that the SSH service is running |
| Journal event absent from Cloud Logging | Verify Ops Agent services, assigned VM service account permissions, and Logs Explorer time range |
| Cloud Logging has the event but downstream alert missing | Coordinate with the log sink / Pub/Sub / Cloud Run owners; the original sink filtered `WARNING`+ |

## Evidence for final slides and report

Use **01** for the configuration slide; use **05** and **06** side-by-side for the failed SSH demonstration. The rest can be used as backup or attached evidence. See [`screenshots/README.md`](screenshots/README.md) for precise captions.

## Documentation, contribution, and sources

**Contribution:** Configured and verified the Compute Engine VM, Google Cloud Ops Agent journal receiver, and automated delivery of controlled SSH authentication failures into Cloud Logging. The other services in the group architecture have separate owners.

**AI/tool assistance disclosure:** AI was used to assist with troubleshooting explanations, preparing reproducible scripts, and drafting documentation. Actual configuration and test results were validated on the VM and in the provided console screenshots.

Official Google Cloud documentation:

- [Installing the Ops Agent](https://docs.cloud.google.com/stackdriver/docs/solutions/agents/ops-agent/installation)
- [Configuring the Ops Agent (`systemd_journald` receiver)](https://docs.cloud.google.com/stackdriver/docs/solutions/agents/ops-agent/configuration)
- [Logging query language](https://docs.cloud.google.com/logging/docs/view/logging-query-language)
- [Ops Agent troubleshooting](https://docs.cloud.google.com/stackdriver/docs/solutions/agents/ops-agent/troubleshoot-run-ingest)

This subfolder should be combined with the **team's** final architecture diagram, shared README, Cloud Run/Pub/Sub/BigQuery code, and group end-to-end demonstration evidence for the complete final submission.
