# Webhooks

Status: Current | Owner: Developer Platform | Last updated: 2025-06-25

## Signatures
Every webhook request carries an X-Tidewell-Signature header containing the HMAC-SHA256 of the raw request body, computed with the webhook secret. Receivers must verify the signature before processing the event.

## Delivery
Your endpoint must respond with a 2xx status within 10 seconds. The maximum payload size is 256 KB.

## Retries
Failed deliveries are retried up to 5 times with exponential backoff, at 1 minute, 5 minutes, 30 minutes, 2 hours and 12 hours after the first attempt. After the fifth failed retry the webhook is disabled and an email is sent to the organization admins.

## Events
Supported events are alert.triggered, alert.resolved, dashboard.updated and monitor.paused.
