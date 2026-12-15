# BigQuery data infrastructure: SIEM alerts

BigQuery resources that `siem-analyzer` uses to store and query security alerts.

- [Resources](#resources)
- [Access control](#access-control)
- [Table schema](#table-schema)
- [Queries](#queries)
- [Maintenance and recovery](#maintenance-and-recovery)

## Resources

| Setting | Value |
|---|---|
| Project ID | `cloud-siem-515216` |
| Dataset | `SIEM` |
| Primary table | `alerts` |
| Fully qualified name | `cloud-siem-515216.SIEM.alerts` |
| Location | `US` (multi-region) |

> **Region note:** the dataset is in `US`, while the `siem-analyzer` service runs in `europe-west1`. Requests cross regions, and alert data is stored in the US. Confirm this meets your data residency requirements.

## Access control

Dataset-level access on `SIEM`:

| Role | Identity |
|---|---|
| Owner | `frankowm@mail.gvsu.edu` |
| Owner | Project Owners group |
| Writer | `siem-cloudrun-sa@cloud-siem-515216.iam.gserviceaccount.com` |
| Writer | Project Writers group |

To run queries, an identity also needs permission to create jobs (`roles/bigquery.jobUser` on the project). Dataset access alone does not include it.

`raw_entry` holds full log entries, which may contain credentials, tokens or personal data. Grant access only to those who need it.

To view the current access list:

```bash
bq show --format=prettyjson cloud-siem-515216:SIEM
```

## Table schema

| Field | Type | Description |
|---|---|---|
| `event_time` | `TIMESTAMP` | When the security event occurred |
| `ingest_time` | `TIMESTAMP` | When the record was added to BigQuery |
| `rule_name` | `STRING` | Detection rule that triggered |
| `severity` | `STRING` | Alert priority, such as `HIGH`, `MEDIUM` or `LOW` |
| `source_ip` | `STRING` | IP address involved |
| `username` | `STRING` | Associated user |
| `hostname` | `STRING` | Source host or server |
| `message` | `STRING` | Human-readable summary |
| `raw_entry` | `STRING` | Original log entry (JSON or text) |

## Queries

The table is not partitioned, so every query scans all rows of the columns it reads. Selecting fewer columns lowers cost. `LIMIT` and date filters do not.

### Recent alerts

```sql
SELECT event_time, severity, rule_name, source_ip, username, hostname, message
FROM `cloud-siem-515216.SIEM.alerts`
ORDER BY event_time DESC
LIMIT 10;
```

### Alerts by severity, last 24 hours

```sql
SELECT severity, COUNT(*) AS alert_count
FROM `cloud-siem-515216.SIEM.alerts`
WHERE event_time >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 24 HOUR)
GROUP BY severity
ORDER BY alert_count DESC;
```

### Estimate cost before running

A dry run reports the bytes a query would process without running it.

```bash
bq query --location=US --use_legacy_sql=false --dry_run \
  'SELECT severity FROM `cloud-siem-515216.SIEM.alerts`'
```

## Maintenance and recovery

### Expiration

Check whether a table or dataset expiration is set, so alerts are not deleted unexpectedly:

```bash
bq show --format=prettyjson cloud-siem-515216:SIEM.alerts
```

### Time travel

The window is 168 hours (7 days). To copy the table as it was one hour ago into a new table:

```sql
CREATE TABLE `cloud-siem-515216.SIEM.alerts_recovered` AS
SELECT *
FROM `cloud-siem-515216.SIEM.alerts`
FOR SYSTEM_TIME AS OF TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 1 HOUR);
```

### Partitioning (recommended as volume grows)

Partitioning on `event_time` lets date-filtered queries scan less data.

1. Stop all writes to `alerts`.
2. Create a partitioned copy:

   ```sql
   CREATE TABLE `cloud-siem-515216.SIEM.alerts_partitioned`
   PARTITION BY DATE(event_time)
   CLUSTER BY severity, rule_name
   AS SELECT * FROM `cloud-siem-515216.SIEM.alerts`;
   ```

3. Compare row counts between the two tables.
4. Swap the names, keeping the original as a backup:

   ```sql
   ALTER TABLE `cloud-siem-515216.SIEM.alerts` RENAME TO alerts_backup;
   ALTER TABLE `cloud-siem-515216.SIEM.alerts_partitioned` RENAME TO alerts;
   ```

5. Reapply any column descriptions, required fields, labels and table-level permissions.
6. Resume writes and verify that new alerts arrive.

If the service uses streaming inserts, the rename may fail until the streaming buffer has cleared.
