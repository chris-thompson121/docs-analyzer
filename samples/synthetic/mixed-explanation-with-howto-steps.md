---
title: Understanding retry behavior
synthetic: true
diataxis_type: explanation
mixed: true
mixed_sections:
  - heading: Configuring your own retry handler
    belongs_to_type: how-to
---

# Understanding retry behavior

Acme retries failed webhook deliveries automatically, but the reasoning behind the retry schedule is worth understanding before you build anything that depends on it.

## Why fixed delays instead of exponential backoff

Acme retries a failed delivery 3 times with a flat 30-second delay, rather than the exponential backoff common elsewhere. Webhook endpoints are usually small services that recover from a brief outage (a deploy, a cold start) within seconds, so a short fixed delay clears most transient failures faster than a backoff schedule that starts at one second and grows slowly. The trade-off is that a genuinely down endpoint gets the same three attempts in ninety seconds as a healthy one, rather than Acme spacing attempts out over a longer window.

## Why only 3 attempts

Retrying forever would let one misbehaving integration accumulate an unbounded backlog of undelivered events on Acme's side. Three attempts is enough to absorb a brief blip without indefinitely queuing events for an endpoint that may simply not be coming back.

## Configuring your own retry handler

If three fixed-delay attempts don't fit how your endpoint fails, you can layer your own handling on top:

1. Have your endpoint always return 200 immediately, logging the event body to a queue instead of processing it inline.
2. Process events from that queue on your own schedule and retry policy.
3. Monitor the queue depth so a stuck consumer doesn't go unnoticed.

This decouples your retry behavior from Acme's three-attempt window entirely.
