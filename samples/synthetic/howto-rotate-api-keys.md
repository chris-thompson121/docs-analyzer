---
title: Rotate an API key without downtime
synthetic: true
diataxis_type: how-to
---

# Rotate an API key without downtime

This guide shows how to replace an API key in production without any requests failing.

## Before you start

You need an existing key to rotate and permission to generate new keys in the dashboard.

## Generate a second key

Generate a new key in the dashboard. Give it a label like `rotation-2026-01`, so you can find it later. Both the old and new keys are valid at this point.

## Update your application

Deploy your application with the new key. Keep the old key configured as a fallback in case the deploy needs to roll back.

## Revoke the old key

Once you've confirmed the new key is handling traffic (check the dashboard's **Usage** tab for the new key's label), revoke the old key from the **API Keys** page.

## Related

- [Handle rate limits](howto-handle-rate-limits.md)
- [Authentication setup](tutorial-authentication-setup.md)
