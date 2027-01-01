# Phase 4 | Conversational discovery

The current interface excludes FMA. This document describes the earlier
chat interface and the retained local POST /chat API. Ask for rainy day jazz, then try
"make it calmer". Use the numbers on the latest five cards.

| Message | Action |
| --- | --- |
| Why #2? | Show the second track's catalog genre and tags |
| More like #2 | Search for its genre and tags, using artist if both are missing |
| Show more | Continue the current search while skipping recent matches |

Use New chat or reload the tab to forget the conversation. Switching to
Search preserves it. The tab keeps up to 20 exchanges. Each request sends
only the new message and compact context with the last search phrase,
up to 100 recent source IDs and the size of the latest page. The server
does not save chat transcripts.

## How the agent works

1. **Planning** uses the same local Qwen runtime as explanations. A JSON
   schema restricts the model to a search or refinement and a short phrase.
   Exact numbered commands and pagination bypass generation.
2. **Retrieval** uses hybrid search on the train catalog. A new search
   can reset seen IDs. Refinements filter out recent results.
3. **Grounding** means the backend fills in the title, artist and catalog
   facts from retrieved records. It rechecks references against live matches.
   The model never supplies track records. The displayed search phrase
   lets you check how the model interpreted your request.
4. **Fallback** uses the previous phrase and current message if planning
   fails. This can miss a change of topic. The catalog and text encoder
   must still be available.

## API

Send JSON to `POST /chat` with a required `message` (1 to 240 characters)
and optional `context`. Echo the response context unchanged on the next
turn. The response includes reply, source, context and results. A reply
without new results leaves the prior cards in view. The source describes
the planning path (model, catalog or fallback). Chat allows 12 requests
per minute per peer per worker. A 429 includes Retry-After.

Use the [local setup](../README.md) including the explanation runtime for
model planning. No additional model download is needed after that setup.

## Limits

The agent uses short context. It can drop preferences, misunderstand a
reference or repeat an older result. Genre and tag evidence does not prove
that a track sounds right. The existing synthetic search benchmark does
not measure conversational quality. Human evaluation remains pending.
