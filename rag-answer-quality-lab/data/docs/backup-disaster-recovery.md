# Backup and Disaster Recovery Policy

Status: Current | Owner: Site Reliability Engineering | Last updated: 2025-06-02

## Backups
PostgreSQL gets a nightly full backup at 02:00 UTC plus continuous WAL archiving. ClickHouse gets daily snapshots. All backups are encrypted and retained for 35 days.

## Recovery objectives
Tier 1 services, which are the Ingest Gateway and the Query Engine, have a recovery point objective (RPO) of 15 minutes and a recovery time objective (RTO) of 4 hours. Tier 2 services, which are the Alert Manager and reporting, have an RPO of 4 hours and an RTO of 24 hours.

## Restore drills
A full restore drill is performed every quarter and the results are logged by the SRE team.

## Disaster recovery regions
The disaster recovery region for us-east-1 is us-west-2 in Oregon. The disaster recovery region for eu-west-1 is eu-central-1 in Frankfurt, so EU customer data never leaves the European Union.
