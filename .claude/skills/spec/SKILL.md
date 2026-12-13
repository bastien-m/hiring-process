---
name: spec
description: Turn an idea, need or bug into a Trello card in the "specs" list of the hiring-process board, by discussing it with the user. Use when the user wants to spec, plan, write or refine a ticket/card, describes a feature they want before any code exists, or says a spec is ready. Does not write code.
---

# Spec

Work out a need with the user and record it as a Trello card that someone can implement later without having seen the conversation.

The output is a card, never code: don't edit project files or start implementing, even if the change looks trivial. Implementation belongs to a separate dev task, which starts from the **ready** list.

## Board

Board: https://trello.com/b/vvHWx4Cb/hiring-process, accessed with the Trello MCP tools.

| List | Meaning | ID |
| --- | --- | --- |
| specs | being discussed | `ari:cloud:trello::list/workspace/6b0ff7baf5b357f93b1df210/6b1eda4025d62800f6bea96f` |
| ready | approved by the user, can be implemented | `ari:cloud:trello::list/workspace/6b0ff7baf5b357f93b1df210/6b1eda4025d62800f6bea970` |

This skill only writes to these two lists. If an ID is rejected, look the list up again by name with `trelloReadList`.

## Workflow

1. **Look at what exists.** Read the open cards on the board and the code the need touches. If a card already covers the need, propose refining it instead of creating another.
2. **Discuss.** Ask about what would change the spec: who needs it, why, expected behaviour, limits, what is out of scope. Ask a few questions at a time, and don't ask what the code or the board already answers. When there is a choice to make, recommend an option and say why.
3. **Split if needed.** One card is one change that can be delivered on its own. If the need is bigger, propose the split and agree on it before creating the cards.
4. **Create the card in specs** once the need and the approach are clear enough to write down. No separate approval is needed for this: specs is the drafting area. Give the user the card link and a short summary, and point out any open question.
5. **Refine.** Update the same card as the discussion goes on. Re-read it before each update, because the user may have edited it in Trello and `update` replaces the whole description.
6. **Move to ready only when the user says so.** See below.

## Card format

**Title**: `<type>: <quick description>`, short, in the imperative, lowercase after the prefix.

Types: `feat` (new behaviour), `fix` (bug), `chore` (tooling, dependencies, config), `refactor` (same behaviour, better structure), `docs`, `test`, `perf`, `ci`.

Example: `feat: let recruiters create a job offer`

**Description**, in Markdown:

```markdown
## Need

What is needed, for whom, and why. Describe the problem and the expected
behaviour, not the technical solution. Include what is out of scope when
it could be misunderstood. For a fix: current behaviour, expected
behaviour, and how to reproduce.

## How to achieve it

The approach in prose or short steps: parts of the app affected, data and
API changes, rules and edge cases to handle, decisions taken and why, and
how to check that it works.
```

Add a `## Open questions` section at the end only while some remain. Remove it once they are answered.

"How to achieve it" gives direction without doing the work: name the files, models, endpoints and libraries involved, but don't include code. Check names against the repo, and make clear which ones don't exist yet. For backend work, load the `backend-conventions` skill so that the approach fits the project's structure and naming.

Write cards in English unless the user asks for another language.

## Moving to ready

Never move a card to **ready** on your own initiative. Move it only when the user clearly says that this card is ready. Being happy with one answer, or with the wording, is not that.

When you think a card is ready, ask, naming the card. It is worth asking when the need is unambiguous, the approach is agreed, no open question remains, and someone could implement it from the card alone.

If the user says a card is ready while it still has open questions, name them and ask whether to move it anyway. Their answer decides.
