# Cloud SIEM

### By Joan Felber, Dylan Brown, Eli Assaf, and Michael Frankowski

# Project Description

The Cloud SIEM is used to detect, collect, analyze, and consolidate potentially malicious data on a collection of workstations. The systems function on the cloud, and the data is also stored there. This allows for easy scaling, cheap investment in infrastructure, and managed security.

# Services Used

## Compute Engine

Allows us to create a VM that can be used to demonstrate the SIEM’s features. It runs in tandem with the Google Cloud Ops Agent, which acts as the first automated piece in the SIEM. It reads journal logs and sends anomalies to cloud logging. 

## Cloud Logging

This allows logs within certain parameters to be centralized and sent to Pub/Sub. Cloud Logging stores the received logs in its log explorer. The log sink is what creates routing rules for the service. It has defined rules that select entries to forward and forward them to the specified destination. These entries are then sent tot he Pub/Sub topic where subscribers can receive them.

## Pub/Sub

The Pub/Sub topic takes asynchronous alerts from many machines at once, and push them to another device. This allows the SIEM to easily collect incidents from many machines without worrying about missing anything. The cloud logging sink functions as a publisher and the Cloud Run service account functions as an invoker so that Cloud Run can receive information from the topic.

## BigQuery 

BigQuery allows us to search through big datasets of logs really efficiently, and makes it easier to process a lot of logs that are coming in. It has a SIEM dataset and an alert table that gets populated when CloudRun takes in an event. The table contains event time, rule name, severity, source IP, username, hostname, and the original log message. Severity is determined by the cloud logging sink, which filters alerts by warnings from cloud logs. Once new events are fed into cloud run they are placed in the SIEM dataset.

## Cloud Run

This service functions as our primary Log Analysis. It is a lightweight service that makes parsing raw logs to a correct and readable schema easy. Able to make automatic alerts as well with Cloud Run. When a new log enters the Pub/Sub topic, the subscription pushes it to Cloud Run, where Cloud Run then analyzes the event log and places them into BigQuery. It has a dedicated service account, with Bigquery Data Editor access, so Cloud Run is able to write alerts without the proper credentials.

# Setup and Deployment

Setup and deployment documents are all contained in folders respective to the services name. These are accessible in the Git Repository.

