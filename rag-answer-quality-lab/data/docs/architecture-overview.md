# Platform Architecture Overview

Status: Current | Owner: Platform Engineering | Last updated: 2025-05-30

## Services
The Ingest Gateway is written in Go and receives metrics and logs from agents over HTTPS and gRPC. The Query Engine is written in Rust and serves dashboards and API queries. The Alert Manager is written in Java and evaluates alert rules every 30 seconds.

## Storage
Metadata such as users, dashboards and alert rules is stored in PostgreSQL 15. Time-series data is stored in ClickHouse. Apache Kafka carries data between the Ingest Gateway and the storage layer.

## Regions
Tidewell runs production in two regions: us-east-1 in Virginia and eu-west-1 in Ireland. Customers who choose EU residency are stored in eu-west-1 only.

## Agent
The Tidewell Agent is open source under the Apache 2.0 license. By default it sends data every 10 seconds.
