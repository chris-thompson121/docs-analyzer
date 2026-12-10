---
title: Webhook events reference
synthetic: true
diataxis_type: reference
---

# Webhook events reference

## widget.created

Sent when a widget is created.

| Field | Type | Description |
|-------|------|-------------|
| `event` | string | Always `widget.created`. |
| `widget_id` | string | The id of the created widget. |

## widget.color_changed

Sent when a widget's color is updated.

| Field | Type | Description |
|-------|------|-------------|
| `event` | string | Always `widget.color_changed`. |
| `widget_id` | string | The id of the updated widget. |
| `old_color` | string | The color before the update. |
| `new_color` | string | The color after the update. |

## widget.deleted

Sent when a widget is deleted.

| Field | Type | Description |
|-------|------|-------------|
| `event` | string | Always `widget.deleted`. |
| `widget_id` | string | The id of the deleted widget. |

## Delivery

Each event is POSTed as JSON to the registered webhook URL once. A non-2xx response is retried up to 3 times with a 30-second delay between attempts.
