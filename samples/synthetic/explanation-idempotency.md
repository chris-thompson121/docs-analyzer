---
title: Why widget creation isn't idempotent
synthetic: true
diataxis_type: explanation
---

# Why widget creation isn't idempotent

Calling `POST /v1/widgets` twice with the same body creates two widgets, not one. That surprises people coming from APIs with idempotency keys, so it's worth explaining the reasoning.

## What idempotency would buy you

An idempotency key lets a client safely retry a request that may or may not have succeeded -- a timeout on the way back from the server, for instance -- without risking a duplicate. The server recognizes the key and returns the original result instead of creating a second resource.

## Why Acme doesn't do this for widgets today

Widgets are cheap to create and cheap to delete, and in practice, almost no integration retries a widget-creation call blindly; most either check whether the widget already exists first, or treat an accidental duplicate as a minor cleanup task. Building and maintaining idempotency-key storage for a resource this disposable hasn't been worth the engineering cost relative to other priorities.

## Where this reasoning doesn't apply

Webhook registration is different: a duplicate webhook means duplicate event delivery to your endpoint, which is a more disruptive failure mode than a duplicate widget. That's part of why `POST /v1/webhooks` silently returns the existing webhook if one with the same URL and event already exists, rather than creating a second one.

## The takeaway

Don't assume every write endpoint in the API behaves the same way. Where it matters, check the relevant reference page rather than assuming idempotency either way.
