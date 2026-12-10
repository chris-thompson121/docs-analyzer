---
title: Create your first widget
synthetic: true
diataxis_type: tutorial
---

# Create your first widget

In this tutorial, you'll create your first widget using the Acme Widget API and see it appear in your dashboard. By the end, you'll have one working widget and a feel for the basic request shape.

## Before you start

You need an Acme account and the sample API key `acme_test_12345`. No other setup is required.

## Step 1: Create the widget

Run the following command:

```bash
curl -X POST https://api.acmewidgets.example/v1/widgets \
  -H "Authorization: Bearer acme_test_12345" \
  -H "Content-Type: application/json" \
  -d '{"name": "My First Widget", "color": "blue"}'
```

You'll get back a response like this:

```json
{"id": "wdg_001", "name": "My First Widget", "color": "blue", "status": "active"}
```

## Step 2: Confirm it was created

Run:

```bash
curl https://api.acmewidgets.example/v1/widgets/wdg_001 \
  -H "Authorization: Bearer acme_test_12345"
```

You should see the same widget object returned.

## Step 3: View it in the dashboard

Open the Acme dashboard and click **Widgets**. "My First Widget" appears at the top of the list with a green "active" badge.

## What's next

You've created and confirmed a widget. From here, try the [how-to guide on filtering the widget list](howto-filter-widget-list.md) to find widgets by color.
