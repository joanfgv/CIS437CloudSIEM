# siem-analyzer

Build, deploy and operate the `siem-analyzer` Cloud Run service.

- [Configuration](#configuration)
- [Prerequisites](#prerequisites)
- [Deploy](#deploy)
- [Verify](#verify)
- [Logs](#logs)
- [Rollback](#rollback)
- [Troubleshooting](#troubleshooting)

## Configuration

| Setting | Value |
|---|---|
| Project ID | `cloud-siem-515216` |
| Region | `europe-west1` |
| Service account | `siem-cloudrun-sa@cloud-siem-515216.iam.gserviceaccount.com` |
| Container port | `8080` |
| CPU / memory | 1 CPU / 512 MiB |
| Instances | min 0, max 3 |
| Concurrency | 80 requests per instance |
| Request timeout | 300 s |
| Ingress | All traffic |

| Environment variable | Value | Purpose |
|---|---|---|
| `BQ_TABLE` | `cloud-siem-515216.SIEM.alerts` | BigQuery alerts table |

> **Ingress is not authentication.** "All traffic" means the URL is reachable from the internet. IAM decides who may call it. This service handles security data, so require authentication unless a caller cannot provide it (see [Access control](#access-control)).

## Prerequisites

### 1. Authenticate

```bash
gcloud auth login
gcloud config set project cloud-siem-515216
```

### 2. Enable APIs (first time only)

```bash
gcloud services enable \
  run.googleapis.com \
  cloudbuild.googleapis.com \
  artifactregistry.googleapis.com \
  bigquery.googleapis.com
```

### 3. Check permissions

The person deploying typically needs:

- `roles/run.sourceDeveloper` on the project (for source deploys)
- `roles/iam.serviceAccountUser` on the runtime service account

The runtime service account needs BigQuery access. The roles below assume the service both reads and writes alerts. If it only reads, use `roles/bigquery.dataViewer` instead of `dataEditor`.

```bash
SA=siem-cloudrun-sa@cloud-siem-515216.iam.gserviceaccount.com

gcloud projects add-iam-policy-binding cloud-siem-515216 \
  --member="serviceAccount:$SA" \
  --role=roles/bigquery.jobUser

bq add-iam-policy-binding \
  --member="serviceAccount:$SA" \
  --role=roles/bigquery.dataEditor \
  cloud-siem-515216:SIEM.alerts
```

## Deploy

Choose **one** option.

> `--set-env-vars` replaces **all** existing environment variables. If you added others outside this README, include them too.

### Option A: from local source

Use this to ship code changes. Run it from the repository root.

```bash
gcloud run deploy siem-analyzer \
  --source . \
  --region europe-west1 \
  --service-account siem-cloudrun-sa@cloud-siem-515216.iam.gserviceaccount.com \
  --port 8080 \
  --cpu 1 \
  --memory 512Mi \
  --set-env-vars BQ_TABLE=cloud-siem-515216.SIEM.alerts \
  --min-instances 0 \
  --max-instances 3 \
  --concurrency 80 \
  --timeout 300s \
  --ingress all
```

### Option B: from the pinned image

Use this to redeploy a specific existing build without rebuilding. The digest does not change when you edit code, so update it here when you want to pin a newer build.

```bash
gcloud run deploy siem-analyzer \
  --image europe-west1-docker.pkg.dev/cloud-siem-515216/cloud-run-source-deploy/siem-analyzer@sha256:f548ebfd02366d284c1f56dda27259ef7efc3deef27c1107976b6943a1ad5a5f \
  --region europe-west1 \
  --service-account siem-cloudrun-sa@cloud-siem-515216.iam.gserviceaccount.com \
  --port 8080 \
  --cpu 1 \
  --memory 512Mi \
  --set-env-vars BQ_TABLE=cloud-siem-515216.SIEM.alerts \
  --min-instances 0 \
  --max-instances 3 \
  --concurrency 80 \
  --timeout 300s \
  --ingress all
```

### Access control

To require authentication (recommended):

```bash
gcloud run services update siem-analyzer \
  --region europe-west1 \
  --invoker-iam-check

gcloud run services remove-iam-policy-binding siem-analyzer \
  --region europe-west1 \
  --member=allUsers \
  --role=roles/run.invoker
```

The second command returns an error if there is no public binding, which is fine. Before changing access on a live service, check that existing callers can send an identity token. Grant each one `roles/run.invoker`.

## Verify

```bash
# Service URL
URL=$(gcloud run services describe siem-analyzer \
  --region europe-west1 --format='value(status.url)')

# Authenticated test request
curl -i -H "Authorization: Bearer $(gcloud auth print-identity-token)" "$URL/"
```

A `404` can be normal if the app has no route at `/`. Test a real endpoint in that case.

## Logs

```bash
# Latest 50 entries
gcloud run services logs read siem-analyzer --region europe-west1 --limit 50

# Live stream
gcloud beta run services logs tail siem-analyzer --region europe-west1
```

## Rollback

```bash
# Find a known-good revision
gcloud run revisions list --service siem-analyzer --region europe-west1

# Send all traffic to it (replace REVISION_NAME)
gcloud run services update-traffic siem-analyzer \
  --region europe-west1 \
  --to-revisions REVISION_NAME=100
```

Traffic stays pinned to that revision, even after new deploys. Once the fix is deployed, restore normal routing:

```bash
gcloud run services update-traffic siem-analyzer \
  --region europe-west1 --to-latest
```

## Troubleshooting

| Symptom | Things to check |
|---|---|
| Container fails to start | The app must listen on `0.0.0.0:8080`. Read the logs. |
| `401` or `403` when calling the URL | The caller needs `roles/run.invoker` and a valid identity token. |
| BigQuery "Access Denied" | Check the runtime service account roles above. |
| Out-of-memory restarts | Raise `--memory` or lower `--concurrency`. |
| `429` or slow responses under load | The service may be at its limit of 3 instances. |
| Slow first request | Expected cold start with min instances at 0. |
