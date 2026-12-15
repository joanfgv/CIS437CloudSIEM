# Google Cloud Logging Setup

## 1. Overview

For this part of the project, I set up Google Cloud Logging to collect log entries, filter them based on severity, and forward selected logs to Pub/Sub.

The goal was to create a basic logging pipeline that could identify warning-level events and make them available for additional monitoring.

The main Google Cloud services used were:

- **Cloud Logging:** Collects and stores log entries. Logs can be viewed and searched through Log Explorer.
- **Log Router (Log Sink):** Determines which logs should be forwarded based on the filters that are configured.
- **Pub/Sub:** Receives the logs forwarded by the sink so they can be accessed or processed later.

The overall process looks like this:

`Log Source → Cloud Logging → Log Router → Pub/Sub`

## 2. Setting Up the Environment

### Step 1: Select the Google Cloud Project

First, I selected the Google Cloud project that I wanted to use for the logging setup.

To check which project was currently selected, I used:

```bash
gcloud config get-value project
```

If a different project needs to be selected, use:

```bash
gcloud config set project PROJECT_ID
```

### Step 2: Enable the Required APIs

Before creating the logging resources, I enabled the Cloud Logging and Pub/Sub APIs.

```bash
gcloud services enable logging.googleapis.com pubsub.googleapis.com
```

These APIs allow Google Cloud to manage log entries and send messages through Pub/Sub.

## 3. Setting Up Pub/Sub

### Step 3: Create a Pub/Sub Topic

I created a Pub/Sub topic to act as the destination for the logs that would be forwarded by Cloud Logging.

```bash
gcloud pubsub topics create cloud-logging-topic
```

This topic is where the log sink will send entries that match the configured filter.

### Step 4: Create a Subscription

Next, I created a subscription connected to the topic.

```bash
gcloud pubsub subscriptions create cloud-logging-sub --topic=cloud-logging-topic
```

The subscription makes it possible to retrieve and check the messages being sent to the topic.

## 4. Configuring Cloud Logging

### Step 5: Create a Log Sink

After setting up Pub/Sub, I created a log sink to control which log entries would be forwarded.

```bash
gcloud logging sinks create cloud-logging-sink \
pubsub.googleapis.com/projects/PROJECT_ID/topics/cloud-logging-topic \
--log-filter='severity >= WARNING'
```

The filter `severity >= WARNING` tells Google Cloud to forward warning-level logs and anything more severe.

This includes:

- WARNING
- ERROR
- CRITICAL
- ALERT
- EMERGENCY

Logs with lower severity levels, such as INFO and DEBUG, will not be forwarded by this sink.

### Step 6: Assign the Required IAM Permissions

The log sink needs permission to publish messages to the Pub/Sub topic. To do this, I first retrieved the sink's Writer Identity.

```bash
gcloud logging sinks describe cloud-logging-sink --format='value(writerIdentity)'
```

After retrieving the Writer Identity, I gave it the Pub/Sub Publisher role:

```bash
gcloud pubsub topics add-iam-policy-binding cloud-logging-topic \
--member="SERVICE_ACCOUNT" \
--role="roles/pubsub.publisher"
```

I replaced `SERVICE_ACCOUNT` with the Writer Identity returned by the previous command.

This permission allows Cloud Logging to send the selected log entries to Pub/Sub.

### Additional IAM Permission: Logs Writer

The Logs Writer role is used when a user or service account needs permission to write entries into Cloud Logging.

If needed, it can be assigned with:

```bash
gcloud projects add-iam-policy-binding PROJECT_ID \
--member="serviceAccount:SERVICE_ACCOUNT_EMAIL" \
--role="roles/logging.logWriter"
```

This is separate from the Pub/Sub Publisher role. Logs Writer allows log entries to be created, while Pub/Sub Publisher allows the sink to forward them to the topic.

## 5. Testing the Setup

### Step 7: Generate a Test Warning

To make sure Cloud Logging was receiving entries correctly, I generated a test warning using the Google Cloud CLI.

```bash
gcloud logging write test-warning 'This is a test warning for Cloud Logging.' --severity=WARNING
```

This command creates a log entry with WARNING severity. It gives me something specific to search for when checking whether the logging configuration is working.

### Step 8: Check the Logs and Severity Filter

I used the following command to look for warning-level and higher-severity entries:

```bash
gcloud logging read 'severity >= WARNING' --limit=20 --format="table(timestamp,severity,logName,textPayload)"
```

This displays matching logs along with their timestamps, severity levels, log names, and messages.

I could also check this through the Google Cloud Console by navigating to **Logging → Log Explorer** and entering:

```text
severity >= WARNING
```

Running this query displays the log entries that match the filter.

### Step 9: Check the Pub/Sub Permissions

To make sure the log sink had the correct permissions, I checked the IAM policy for the Pub/Sub topic.

```bash
gcloud pubsub topics get-iam-policy cloud-logging-topic
```

I verified that the sink's Writer Identity had the `roles/pubsub.publisher` role.

### Step 10: Verify That Logs Are Reaching Pub/Sub

Finally, I checked whether the test warning was successfully forwarded to Pub/Sub.

```bash
gcloud pubsub subscriptions pull cloud-logging-sub --auto-ack --limit=5
```

This retrieves messages from the subscription. If everything is configured correctly, the test warning should appear in the results.

The `--auto-ack` option acknowledges messages after they are retrieved.

## 6. Final Results

After completing the setup, I was able to establish a logging pipeline that collects log entries, filters them based on severity, and forwards matching entries to Pub/Sub.

The main things I verified were:

- Cloud Logging successfully received the test warning.
- The severity filter selected warning-level and higher-severity logs.
- The log sink had the correct permissions to publish messages.
- Pub/Sub was able to receive and retrieve the forwarded log entries.
- Log Explorer could be used to search for and inspect the collected logs.

## 7. Conclusion

This setup provided a basic way to collect and monitor logs using Google Cloud. By combining Cloud Logging, Log Router, and Pub/Sub, I was able to create a process that identifies important log entries and forwards them to another service for further use.

The implementation also provides a starting point for expanding logging capabilities in the future, such as adding more filters, monitoring additional events, or connecting the logs to other security monitoring tools.