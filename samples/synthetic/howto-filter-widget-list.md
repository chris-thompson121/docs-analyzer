---
title: Filter the widget list
synthetic: true
diataxis_type: how-to
---

# Filter the widget list

Use query parameters to retrieve only the widgets that match a color or status, instead of paging through the full list.

## Filter by color

```bash
curl "https://api.acmewidgets.example/v1/widgets?color=blue" \
  -H "Authorization: Bearer $ACME_API_KEY"
```

## Filter by status

```bash
curl "https://api.acmewidgets.example/v1/widgets?status=active" \
  -H "Authorization: Bearer $ACME_API_KEY"
```

## Combine filters

Color and status filters can be combined in a single request:

```bash
curl "https://api.acmewidgets.example/v1/widgets?color=blue&status=active" \
  -H "Authorization: Bearer $ACME_API_KEY"
```

Combining filters narrows the result set with AND logic -- a widget must match every filter supplied, not just one.

## Related

- [Widgets endpoint reference](reference-widgets-endpoint.md)
