---
title: How widget state changes over time
synthetic: true
diataxis_type: explanation
---

# How widget state changes over time

A widget's `status` field looks like a simple flag, but it's really the surface of a small state machine, and understanding that machine explains some otherwise-surprising API behavior.

## Why status exists at all

Early versions of the API let widgets be deleted outright. Customers who deleted a widget by accident had no way to recover it, and support had no record of what it used to be. `status` was introduced so a widget could be marked `inactive` first -- a reversible step -- before anything is actually removed.

## The three states

A widget starts `active`. It can move to `inactive` (soft-deleted, recoverable) and from there to a permanently removed state that no longer appears in the API at all. There's no path back from removed to inactive, and no path from active directly to removed -- every widget passes through `inactive` first.

## Why this matters for integrations

If your integration polls `GET /v1/widgets` and expects a widget to simply vanish when deleted, you'll be surprised: it lingers as `inactive` for a time first. This is deliberate, not a bug. Any integration that reacts to deletions should check for `status: inactive`, not absence from the list.

## A trade-off worth knowing

This design trades a simpler mental model (a widget exists or it doesn't) for recoverability and auditability. Most customers never notice the extra state; the ones who do are usually the ones grateful it saved them from an accidental deletion.
