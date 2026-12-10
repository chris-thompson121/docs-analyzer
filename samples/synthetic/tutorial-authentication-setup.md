---
title: Set up authentication
synthetic: true
diataxis_type: tutorial
---

# Set up authentication

This tutorial gets you from zero to a working, authenticated request against the Acme Widget API.

## Before you start

Sign up for a free Acme developer account at acmewidgets.example/signup. You don't need anything else.

## Step 1: Generate an API key

In the dashboard, click **API Keys**, then click **Generate key**. Copy the key shown -- it starts with `acme_live_`.

## Step 2: Store the key

Save the key as an environment variable:

```bash
export ACME_API_KEY=acme_live_your_key_here
```

## Step 3: Make an authenticated request

```bash
curl https://api.acmewidgets.example/v1/widgets \
  -H "Authorization: Bearer $ACME_API_KEY"
```

A successful response returns an empty list, since you haven't created any widgets yet:

```json
{"widgets": []}
```

## What's next

Now that you're authenticated, follow [Create your first widget](tutorial-first-widget.md).
