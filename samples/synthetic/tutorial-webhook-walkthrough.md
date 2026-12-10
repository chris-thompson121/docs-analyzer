---
title: Receive your first webhook event
synthetic: true
diataxis_type: tutorial
---

# Receive your first webhook event

This tutorial walks you through registering a webhook endpoint and receiving a live event when a widget changes color. You'll finish with one webhook registered and one event logged.

## Before you start

You need a public URL that can receive POST requests. This tutorial uses `https://example.com/webhook-test`, a stand-in for your own endpoint.

## Step 1: Register the webhook

```bash
curl -X POST https://api.acmewidgets.example/v1/webhooks \
  -H "Authorization: Bearer acme_test_12345" \
  -d '{"url": "https://example.com/webhook-test", "event": "widget.color_changed"}'
```

The response includes a webhook id:

```json
{"id": "whk_001", "url": "https://example.com/webhook-test", "event": "widget.color_changed"}
```

## Step 2: Trigger the event

Change a widget's color to fire the event:

```bash
curl -X PATCH https://api.acmewidgets.example/v1/widgets/wdg_001 \
  -H "Authorization: Bearer acme_test_12345" \
  -d '{"color": "red"}'
```

## Step 3: Check your endpoint logs

Within a few seconds, your endpoint receives a POST request with a body like:

```json
{"event": "widget.color_changed", "widget_id": "wdg_001", "old_color": "blue", "new_color": "red"}
```

You've now registered a webhook and received a live event.

## What's next

See the [webhook events reference](reference-webhook-events.md) for every event type Acme sends.
