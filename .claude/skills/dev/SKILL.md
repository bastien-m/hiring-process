---
name: dev
description: Implement a Trello card from the "ready" list of the hiring-process board, on its own git branch, then hand it over for review. Use when the user asks to develop, implement, build, start or pick up a card/ticket/task, by name, by id or link, or as "the last one", or asks for changes on a card already in progress. To write or refine a card, use the spec skill.
---

# Dev

Implement one Trello card on its own branch, check it, and hand it to the user for review.

## Board

Board: https://trello.com/b/vvHWx4Cb/hiring-process, accessed with the Trello MCP tools.

| List | Meaning | ID |
| --- | --- | --- |
| specs | still being discussed, not to be implemented | `ari:cloud:trello::list/workspace/6b0ff7baf5b357f93b1df210/6b1eda4025d62800f6bea96f` |
| ready | approved by the user, can be implemented | `ari:cloud:trello::list/workspace/6b0ff7baf5b357f93b1df210/6b1eda4025d62800f6bea970` |
| in progress | being implemented or under review | `ari:cloud:trello::list/workspace/6b0ff7baf5b357f93b1df210/6b1eda4025d62800f6bea971` |
| done | reviewed and accepted by the user | `ari:cloud:trello::list/workspace/6b0ff7baf5b357f93b1df210/6b1eda5fad5a3f1489ae565e` |

The only move this skill makes is **ready → in progress**. The user moves cards to **done** after reviewing the code: never do it, and don't use `mark_done` or archive the card either. If an ID is rejected, look the list up again by name with `trelloReadList`.

## 1. Find the card

- **By id**: a card link, or the short id found in it (`https://trello.com/c/<short id>`).
- **By name**: match against the open cards on the board. A partial name is fine if only one card fits. If several do, ask which one.
- **"The last one"**: the card that most recently arrived in **ready**, whether moved or created there. Use the list's activity (`trelloReadList`, `list_activity`) to find it, not the position in the list.

If the user names no card, show what is in **ready** and ask.

Then check which list it is in:

- **ready**: go ahead.
- **in progress**: resume on its existing branch.
- **specs**: it isn't approved. Say so and ask whether to finish the spec first. Don't move it to ready yourself.
- **done**: ask what the user wants changed.

Say which card you are taking before you start.

## 2. Understand it

Read the whole card, comments and checklists included, then the code it touches. "Need" defines what must be true at the end. "How to achieve it" is the agreed approach.

Ask before coding if the card has an open question, contradicts itself or the code, or leaves out something that changes the result. Settle smaller details yourself and mention them at handover.

## 3. Create the branch

Name it from the card title: `<type>/<name-in-kebab-case>`, keeping the type prefix and a short, recognisable name.

- `feat: let recruiters create a job offer` → `feat/create-job-offer`
- `fix: reject empty candidate email` → `fix/reject-empty-candidate-email`

Run `git status` first. If there are uncommitted changes, they are the user's: ask what to do with them, and never stash, discard or carry them over on your own. Start from an up-to-date `develop`, never from `main`, unless the user names another base or the card depends on a branch that isn't merged yet, in which case ask.

Once the branch exists, move the card to **in progress**.

## 4. Implement

### FastAPI: read the documentation first

Before writing or changing any code related to FastAPI (routes, dependencies, settings, lifespan, request and response models, database sessions, API tests...), read the documentation on each FastAPI feature the card needs. Do it even when you know the answer: your knowledge may be older than the installed version.

1. Load the `fastapi` skill, then read the files in its `references/` folder that cover those features. Its main page is only a summary.
2. Read the matching pages of the official documentation, for the installed version (`uv pip list` in `backend/`). The Markdown source is the easiest to read, and is tagged by version:
   - page: `https://raw.githubusercontent.com/fastapi/fastapi/<version>/docs/en/docs/<path>.md`
   - list of pages: `https://raw.githubusercontent.com/fastapi/fastapi/<version>/docs/en/mkdocs.yml`
   - the same page on the website: `https://fastapi.tiangolo.com/<path>/`

If the documentation contradicts the card, stop and discuss it. If it contradicts existing code, follow the documentation for the new code and report the difference. If a page can't be read, say so at handover instead of relying on memory silently.

### Write the code

- Stay within the card. Report unrelated problems instead of fixing them; they can become cards of their own.
- For backend code, load the `backend-conventions` skill and follow it. Elsewhere, follow the conventions of the existing code.
- Cover the behaviour described in "Need" with tests, including the edge cases listed. For a `fix`, write a test that fails without the fix.
- If the agreed approach turns out not to work, stop and discuss it rather than quietly building something else.

## 5. Check

From the project root, run `just check` (lint, format, types) and `just test`. `just fix` applies lint and format fixes. When the change has behaviour you can exercise, such as an endpoint, try it for real as well.

Fix what your change broke. If something fails for another reason, report it with the output. Don't weaken a check or a test to make it pass.

## 6. Hand over for review

Commit on the branch with messages in the same style as the card title (`feat: ...`). Stage only the files that belong to the card. Don't push, open a pull request or merge unless the user asks.

Then tell the user:

- the card (with its link) and the branch
- what now works, and which files matter most for the review
- the result of the checks
- anything that differs from the card, and the choices you made yourself
- the documentation pages you read, and what they changed or confirmed

Leave the card in **in progress**. When the user asks for changes, make them on the same branch, run the checks again and hand over again.
