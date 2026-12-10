---
title: Webhooks endpoint reference
synthetic: true
diataxis_type: reference
mixed: true
mixed_sections:
  - heading: Getting started with your first webhook
    belongs_to_type: tutorial
---

# Webhooks endpoint reference

## POST /v1/webhooks

Registers a webhook.

**Body parameters**

| Name | Type | Required | Description |
|------|------|----------|-------------|
| `url` | string | Yes | The HTTPS URL to receive events. |
| `event` | string | Yes | One of `widget.created`, `widget.color_changed`, `widget.deleted`. |

**Response fields**

| Field | Type | Description |
|-------|------|-------------|
| `id` | string | Unique webhook id, prefixed `whk_`. |
| `url` | string | The registered URL. |
| `event` | string | The registered event type. |

## GET /v1/webhooks

Lists all registered webhooks for the account.

## DELETE /v1/webhooks/{id}

Removes a webhook. Returns 204 on success.

## Getting started with your first webhook

New to webhooks? Here's how to get one running in a few minutes:

1. Stand up any public HTTPS endpoint that can accept a POST request.
2. Call `POST /v1/webhooks` with that URL and the event `widget.created`.
3. Create a widget to trigger the event.
4. Check your endpoint's logs for the incoming request.

Once that works, come back here for the full parameter list.
