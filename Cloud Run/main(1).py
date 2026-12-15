"""
SSH login alerting service (a small Cloud SIEM detector).

Data flow:
    Cloud Logging -> Pub/Sub (push subscription) -> this Flask app -> BigQuery

Pub/Sub POSTs each log entry to "/". The app checks the log text against the
detection rules below and writes one alert row to BigQuery for the first rule
that matches.

HTTP status codes control Pub/Sub redelivery:
    2xx  = message is acknowledged and will not be sent again
    500  = message is not acknowledged, so Pub/Sub retries it
"""

import base64
import json
import logging
import os
import re
from datetime import datetime, timezone

from flask import Flask, request
from google.cloud import bigquery

# Flask application that receives the Pub/Sub push requests.
app = Flask(__name__)

# Show INFO-level messages and above in the service logs.
logging.basicConfig(level=logging.INFO)

# Destination table for alerts, read from an environment variable.
# The app fails at startup if it is missing.
# Set on the Cloud Run service: cloud-siem-515216.SIEM.alerts
BQ_TABLE = os.environ["BQ_TABLE"]

# One BigQuery client, created at startup and reused for every request.
bq = bigquery.Client()

# ---- Detection rules -------------------------------------------------------
# Each rule: (rule name, alert severity, regex). Named groups "user" and "ip"
# are pulled into the alert row when present.
# Order matters: only the first matching rule creates an alert.
RULES = [
    (
        # A wrong password, for either a real or a nonexistent account.
        "ssh_failed_password",
        "MEDIUM",
        re.compile(
            # "(?:invalid user )?" optionally skips that phrase so that the
            # "user" group captures only the username.
            r"Failed password for (?:invalid user )?(?P<user>\S+) "
            r"from (?P<ip>\S+) port"
        ),
    ),
    (
        # A login attempt for an account that does not exist on the host.
        # \S* (zero or more) also allows an empty username.
        "ssh_invalid_user",
        "MEDIUM",
        re.compile(r"Invalid user (?P<user>\S*) from (?P<ip>\S+)"),
    ),
]


def get_message(entry):
    """Pull the log text out of a Cloud Logging LogEntry."""
    # Plain-text logs store the line in "textPayload".
    if entry.get("textPayload"):
        return entry["textPayload"]
    # Structured logs (such as journald) store it inside "jsonPayload".
    payload = entry.get("jsonPayload") or {}
    return payload.get("MESSAGE") or payload.get("message") or ""


def get_hostname(entry):
    """Return the best available name for the machine that produced the log."""
    payload = entry.get("jsonPayload") or {}
    labels = (entry.get("resource") or {}).get("labels") or {}
    # Try each source in order of preference; use "" if none is present.
    return (
        payload.get("_HOSTNAME")
        or labels.get("instance_name")
        or labels.get("instance_id")
        or ""
    )


def get_instance_id(entry):
    """Return the VM instance ID from the resource labels, or ""."""
    labels = (entry.get("resource") or {}).get("labels") or {}
    return labels.get("instance_id") or ""


@app.route("/", methods=["POST"])
def handle_push():
    """Process one Pub/Sub push message and write an alert if a rule matches."""
    # silent=True returns None instead of raising an error on invalid JSON.
    envelope = request.get_json(silent=True)
    if not envelope or "message" not in envelope:
        # Malformed request: retrying will never fix it, so ack it.
        logging.warning("Bad Pub/Sub envelope, dropping")
        return ("", 204)

    msg = envelope["message"]
    message_id = msg.get("messageId")

    try:
        # The log entry arrives as base64-encoded JSON in the "data" field.
        entry = json.loads(base64.b64decode(msg["data"]).decode("utf-8"))
    except Exception:
        # Undecodable data would fail on every retry, so drop it.
        logging.warning("Could not decode message %s, dropping", message_id)
        return ("", 204)

    text = get_message(entry)

    # Check the log line against each rule in turn.
    for rule_name, severity, pattern in RULES:
        m = pattern.search(text)
        if not m:
            continue  # this rule did not match, try the next one

        # Build the alert. Keys must match the BigQuery table's columns.
        row = {
            "event_time": entry.get("timestamp"),  # when the event happened
            "ingest_time": datetime.now(timezone.utc).isoformat(),  # processed
            "rule_name": rule_name,
            "severity": severity,
            "source_ip": m.groupdict().get("ip"),
            "username": m.groupdict().get("user"),
            "hostname": get_hostname(entry),
            "instance_id": get_instance_id(entry),
            "log_name": entry.get("logName"),
            "insert_id": entry.get("insertId"),
            "message": text,
            "raw_entry": json.dumps(entry),  # full entry, kept for forensics
        }

        # row_ids = Pub/Sub messageId, so duplicate deliveries are
        # de-duplicated (best effort) by BigQuery.
        errors = bq.insert_rows_json(BQ_TABLE, [row], row_ids=[message_id])
        if errors:
            logging.error("BigQuery insert failed: %s", errors)
            return ("BigQuery write failed", 500)  # Pub/Sub will retry

        logging.info("Alert written: %s from %s", rule_name, row["source_ip"])
        return ("", 204)  # first matching rule wins

    return ("", 204)  # no rule matched: ack so Pub/Sub doesn't retry


# Simple health check endpoint.
@app.route("/healthz")
def health():
    return "ok", 200
