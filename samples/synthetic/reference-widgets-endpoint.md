---
title: Widgets endpoint reference
synthetic: true
diataxis_type: reference
---

# Widgets endpoint reference

## GET /v1/widgets

Returns a list of widgets.

**Query parameters**

| Name | Type | Required | Description |
|------|------|----------|-------------|
| `color` | string | No | Filter to widgets with this exact color. |
| `status` | string | No | Filter to widgets with this exact status. One of `active`, `inactive`. |
| `ids` | string | No | Comma-separated list of widget ids to look up directly. |
| `limit` | integer | No | Maximum results to return. Default 20, maximum 100. |

**Response fields**

| Field | Type | Description |
|-------|------|-------------|
| `widgets` | array | List of widget objects. |

## POST /v1/widgets

Creates a widget.

**Body parameters**

| Name | Type | Required | Description |
|------|------|----------|-------------|
| `name` | string | Yes | Display name for the widget. |
| `color` | string | Yes | One of `red`, `blue`, `green`. |

**Response fields**

| Field | Type | Description |
|-------|------|-------------|
| `id` | string | Unique widget id, prefixed `wdg_`. |
| `name` | string | The name supplied at creation. |
| `color` | string | The color supplied at creation. |
| `status` | string | `active` on creation. |

## GET /v1/widgets/{id}

Returns a single widget by id.

**Response fields:** same as a single entry in the `widgets` array above.

## PATCH /v1/widgets/{id}

Updates a widget's color.

**Body parameters**

| Name | Type | Required | Description |
|------|------|----------|-------------|
| `color` | string | Yes | One of `red`, `blue`, `green`. |

**Response fields:** the updated widget object.
