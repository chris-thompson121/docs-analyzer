---
title: Deduplicate webhook deliveries
synthetic: true
diataxis_type: how-to
mixed: true
mixed_sections:
  - heading: Why distributed systems can't guarantee exactly-once delivery
    belongs_to_type: explanation
---

# Deduplicate webhook deliveries

This guide shows how to safely handle a webhook event that might be delivered more than once.

## Store delivered event ids

Keep a short-lived record (an hour is enough) of event ids you've already processed, keyed by the `event_id` field on each webhook payload.

## Check before processing

Before acting on an event, check whether its `event_id` is already in your record. If it is, acknowledge the request with a 200 and skip processing. If it isn't, process it and then store the id.

## Why distributed systems can't guarantee exactly-once delivery

This is worth understanding at a deeper level. Any system that delivers a message over a network and waits for acknowledgment faces an unavoidable ambiguity: if the acknowledgment is lost after the message was actually processed, the sender cannot distinguish "it never arrived" from "it arrived but the receipt was lost," and the only safe choice under that ambiguity is to resend. This is a foundational result in distributed systems theory, not a quirk of Acme's implementation specifically -- it's the reason "at-least-once delivery, deduplicated by the receiver" is the standard pattern across almost every webhook system in the industry, from payment processors to cloud infrastructure providers.

## Related

- [Webhook events reference](reference-webhook-events.md)
