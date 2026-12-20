# Deployment Process

Status: Current | Owner: Platform Engineering | Last updated: 2025-08-14

## Deployment windows
Production deployments are allowed Tuesday through Thursday between 09:00 and 16:00 UTC. There are no deployments on Fridays, weekends, or public holidays in Ireland and the United States.

## Release freeze
An annual holiday freeze runs from December 20 to January 2. Only SEV1 hotfixes may be deployed during the freeze, and they need approval from the Engineering Director.

## Canary
Every release is deployed first to a canary serving 5% of traffic for 30 minutes. An automatic rollback is triggered if the error rate exceeds 1% or if p99 latency rises by more than 20%.

## Rollback
Run `tw-deploy rollback <service>` to return a service to its previous version.

## Feature flags
New features ship behind flags managed in Flagstone and are enabled gradually after the release.
