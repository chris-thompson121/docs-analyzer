---
title: Handle rate limits
synthetic: true
diataxis_type: how-to
---

# Handle rate limits

This guide covers how to detect a rate-limited request and retry it correctly.

## Detect a rate limit response

A rate-limited request returns HTTP 429 with a `retry-after` header:

```json
{"error": "rate_limited", "retry_after_seconds": 12}
```

## Retry with backoff

Wait at least `retry_after_seconds` before retrying. For repeated rate limiting, increase the wait time on each attempt instead of retrying at a fixed interval.

## Reduce how often you hit the limit

Batch widget lookups into a single request with the `ids` parameter instead of issuing one request per widget:

```bash
curl "https://api.acmewidgets.example/v1/widgets?ids=wdg_001,wdg_002,wdg_003" \
  -H "Authorization: Bearer $ACME_API_KEY"
```

## Related

- [Error codes reference](reference-error-codes.md)
