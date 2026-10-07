---
name: org-context
description: Use for any question or writing task involving the company's product, features, platform behaviour, customers, personas, competitors, messaging, proof points, glossary terms, or strategy. Invoke explicitly as org-context; auto-invocation is about 70% reliable, and a prompt hook nudges toward it when a prompt names a company topic.
---

# Org context

Read `Context/CLAUDE.md` and follow its routing. It is the only routing table; this skill does not repeat it, so the two cannot drift. Load at most three sections, never a whole file or subfolder.

## Product behaviour and the help center

If the question is about how the product behaves, check `pos.config.json` for `help_center_url`.

- If it is set, read `Context/help-center/help-center.md` for how articles are found (an index, the search, the sitemap, or a single FAQ page), find the relevant article, and fetch it (`curl -sL` the URL). Answer from the article, and cite it.
- If it is empty but `Context/help-center/articles/` holds exported articles, grep that folder for the topic and answer from the article found, citing its source URL and export date.
- If neither exists, answer from `Context/product/` alone and say the help center is not configured.

Never describe product behaviour from assumption, with or without a help center.

## When Context doesn't have the answer

Say so. Don't infer product behaviour, pricing, or a customer fact from general knowledge; a missing answer is a real answer. If pricing is not in Context, ask the owner, named in the root `CLAUDE.md`.

## When a task turns up a new, durable finding about the company

Propose adding it to the right subfolder through `Context/CLAUDE.md`'s index, rather than leaving it in the project that produced it. Ask before adding.

## What to hand back

The files and sections used, alongside the answer, so the next question can skip the search.
