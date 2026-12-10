---
title: Build a widget dashboard widget
synthetic: true
diataxis_type: tutorial
mixed: true
mixed_sections:
  - heading: All widget fields
    belongs_to_type: reference
---

# Build a widget dashboard widget

This tutorial walks you through building a small page that lists your widgets.

## Step 1: Fetch your widgets

```bash
curl https://api.acmewidgets.example/v1/widgets \
  -H "Authorization: Bearer $ACME_API_KEY"
```

## Step 2: Render the list

Loop over the `widgets` array and print each widget's `name` and `color`.

## All widget fields

While you're looking at the response, here is the complete set of fields a widget object can have, with every type and default:

| Field | Type | Default | Notes |
|-------|------|---------|-------|
| `id` | string | n/a | Always prefixed `wdg_`. |
| `name` | string | n/a | Required at creation. |
| `color` | string | n/a | One of `red`, `blue`, `green`. |
| `status` | string | `active` | `active`, `inactive`, or removed (absent from the API). |
| `created_at` | string | n/a | ISO 8601 timestamp. |
| `updated_at` | string | n/a | ISO 8601 timestamp, updated on any change. |

## Step 3: Add a refresh button

Call the same `GET /v1/widgets` request again on a button click to refresh the list.

## What's next

You now have a basic dashboard. Add filtering using the [how-to guide on filtering the widget list](howto-filter-widget-list.md).
