# API Rate Limits

Status: Current | Owner: Developer Platform | Last updated: 2025-06-11

## Limits per plan
Rate limits apply per API key per minute. The Free plan allows 60 requests per minute, the Pro plan allows 600 requests per minute, and the Enterprise plan allows 6,000 requests per minute. A key may burst up to 2 times its limit for up to 10 seconds.

## Exceeding the limit
Requests over the limit receive an HTTP 429 response with a Retry-After header. Clients should wait for the number of seconds in the header before retrying. The X-RateLimit-Remaining header shows how many requests are left in the current window.

## Payload limits
The metrics submit endpoint accepts at most 1,000 data points per request and a payload of at most 5 MB.

## Query range
A single query may not span more than the plan's metrics retention period.
