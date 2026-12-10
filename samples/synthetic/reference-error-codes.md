---
title: Error codes reference
synthetic: true
diataxis_type: reference
---

# Error codes reference

Every error response has an `error` field naming the error code and an HTTP status.

| Code | HTTP status | Meaning |
|------|-------------|---------|
| `invalid_request` | 400 | A required field is missing or malformed. |
| `unauthorized` | 401 | The API key is missing, invalid, or revoked. |
| `forbidden` | 403 | The API key doesn't have permission for this operation. |
| `not_found` | 404 | The requested widget or webhook id doesn't exist. |
| `rate_limited` | 429 | Too many requests in the current window. See `retry_after_seconds`. |
| `internal_error` | 500 | An unexpected server error. Safe to retry. |

## Error response shape

```json
{"error": "not_found", "message": "No widget with id wdg_999."}
```

A `rate_limited` error additionally includes `retry_after_seconds`:

```json
{"error": "rate_limited", "message": "Too many requests.", "retry_after_seconds": 12}
```
