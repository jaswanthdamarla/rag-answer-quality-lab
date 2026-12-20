# API Authentication

Status: Current | Owner: Developer Platform | Last updated: 2025-06-11

## API keys
Production API keys start with the prefix tw_live_ and sandbox keys start with tw_test_. Keys should be rotated every 90 days. Keys that have not been used for 180 days are disabled automatically. Only organization admins can create keys.

## OAuth 2.0
Integrations should use the OAuth 2.0 client credentials flow. Access tokens expire after 1 hour. Refresh tokens are not issued, so clients request a new token when the old one expires.

## Scopes
Available scopes are read:metrics, write:metrics, manage:alerts and admin. Request the narrowest scope that works.

## Sending credentials
Send the token in the Authorization header as a Bearer token. Never put keys in query strings.
