# Google Cloud Pub/Sub Setup

Complete the Google Cloud Logging Setup guide first. It creates the `cloud-logging-topic` topic, the `cloud-logging-sub` pull subscription, and assigns the log sink the Pub/Sub Publisher role. Keep these resources.

Cloud Run must already have the `siem-analyzer` service deployed. Perform the following steps in the same Google Cloud project.

## 1\. Get the Cloud Run URL

1. Navigate to **Cloud Run → Services**.  
2. Select `siem-analyzer`.  
3. Copy the service URL (`https://...run.app`).

## 2\. Configure the service account

1. Navigate to **IAM & Admin → Service Accounts → Create service account**.  
2. Name the account `siem-pubsub-invoker`. Click **Create and continue**, then **Done**. If it already exists, reuse it.  
3. Return to **Cloud Run → Services** and select the checkbox beside `siem-analyzer`.  
4. In the **Permissions** panel, click **Add principal**.  
5. Enter the email address of `siem-pubsub-invoker` and assign the **Cloud Run Invoker** role (`roles/run.invoker`). Save.

## 3\. Create the push subscription

Navigate to **Pub/Sub → Subscriptions → Create subscription** and use the following settings:

| Setting | Value |
| :---- | :---- |
| Subscription ID | `siem-logs-to-analyzer` |
| Pub/Sub topic | `cloud-logging-topic` |
| Delivery type | Push |
| Endpoint URL | Cloud Run service URL (add the handler path if not `/`) |
| Enable authentication | Enabled |
| Service account | `siem-pubsub-invoker` |
| Audience | Cloud Run service URL without an additional handler path |
| Enable payload unwrapping | Disabled |

Leave the remaining settings at their defaults and click **Create**. Keep the existing pull subscription for manual testing.

## 4\. Test the connection

Run the test warning command from the Cloud Logging Setup guide again. In **Cloud Run → siem-analyzer → Logs**, verify that a successful POST request was received. Pub/Sub now automatically delivers logs to Cloud Run for analysis.

&nbsp;