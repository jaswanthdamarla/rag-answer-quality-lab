# Incident Response Runbook

Status: Current | Owner: Site Reliability Engineering | Last updated: 2025-07-08

## Severity levels
SEV1 is a complete outage or data loss affecting many customers, with a response required within 5 minutes at any hour. SEV2 is a major feature degraded for many customers, with a response required within 15 minutes. SEV3 is a minor feature degraded or a single-customer problem, with a response required within 4 hours during business hours. SEV4 is a cosmetic issue or a request and is handled in the normal backlog.

## Roles
The on-call engineer who acknowledges the page becomes the Incident Commander until they hand over. For a SEV1 the Incident Commander must page the Engineering Director on duty within 10 minutes. A separate Communications Lead updates customers.

## Customer communication
For SEV1 and SEV2 incidents the status page must be updated within 15 minutes of declaring the incident, and then every 30 minutes until the incident is resolved.

## Postmortems
A blameless postmortem is required for every SEV1 and SEV2 incident. The postmortem must be published within 5 business days of resolution, and action items are tracked on the Reliability board.
