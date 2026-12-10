---
title: Why the API rate-limits per key, not per IP
synthetic: true
diataxis_type: explanation
---

# Why the API rate-limits per key, not per IP

It's worth understanding why Acme ties rate limits to the API key rather than the caller's IP address, since it shapes how you should design around limits.

## The problem with per-IP limits

Many customers call the API from shared infrastructure -- a company's requests might all leave through the same NAT gateway, or a serverless platform might route many customers' traffic through the same small pool of IPs. Limiting by IP would let one customer's traffic starve another's, or let a single customer dodge limits by spreading requests across regions.

## Why per-key limits are a better fit

A key maps to exactly one customer's intent, regardless of where the request physically comes from. This also means a customer who runs calls from ten servers shares one limit across all ten -- which is usually what they'd want, since it's their one application's fair share of capacity, not ten times it.

## The consequence for key rotation

Because limits live on the key, generating a second key during rotation (see the [key rotation how-to](howto-rotate-api-keys.md)) briefly doubles your effective capacity -- both keys have their own limit. This is intentional headroom for the rotation window, not a loophole to rely on permanently.

## What this means for multi-tenant applications

If you're building a product on top of Acme and serving many end customers from one Acme account, all of those end customers currently share one rate limit. Acme doesn't yet offer per-end-customer sub-limits; if you need that isolation, you need separate Acme accounts per customer today.
