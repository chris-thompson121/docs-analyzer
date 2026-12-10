---
name: docs-quality
description: Use when writing or reviewing Markdown documentation pages (tutorials, how-to guides, reference, or explanations), to write the right Diataxis type for the reader's need and follow a consistent style guide. Derived from rules/diataxis.yaml and rules/style.yaml in the Docs Quality Analyzer project -- edit those files, not this one, to change the rules.
---

# Writing documentation with Diataxis

Diataxis splits documentation into four types, each answering a different reader need. Before writing a page, decide which one it is. A page that tries to be two types at once usually serves neither reader well.

## The four types

### Tutorial

**Reader's need:** A newcomer who wants to build something working for the first time, learning by doing rather than by being told.

**Should contain:**
- A single, concrete path from start to a working result, with no decisions left to the reader.
- Every step the reader needs to perform, in order, with the exact commands or code.
- Enough narration to keep the reader oriented, without explaining the why in depth.

**Should not contain:**
- Alternative approaches, options, or "you could also..." branches.
- Deep explanations of underlying concepts or design rationale.
- Troubleshooting for every possible failure; the happy path should stay uncluttered.

### How-to guide

**Reader's need:** Someone who already has basic competence and a specific real-world goal, looking for the steps to achieve it.

**Should contain:**
- Steps addressed to a goal stated up front.
- Enough flexibility for the reader's specific situation (brief options or prerequisites).
- Only the context needed to complete the task.

**Should not contain:**
- Step-by-step hand-holding aimed at a total beginner.
- Conceptual background that belongs on an explanation page.
- A fixed, narrow scenario when the task actually generalizes.

### Reference

**Reader's need:** Someone who already knows roughly what they want and needs accurate, structured facts to look up while working, not to be taught.

**Should contain:**
- Consistent, predictable structure (e.g. one entry per function, endpoint, or option).
- Complete, accurate technical detail: types, parameters, defaults, return values.
- Neutral, factual description.

**Should not contain:**
- Instructions for completing a task end to end.
- Opinions, persuasion, or narrative explanation of why something is designed that way.
- Omissions for the sake of simplicity -- reference should be complete.

### Explanation

**Reader's need:** Someone who wants to understand a topic more deeply -- the background, the reasoning, the trade-offs -- with no task in hand.

**Should contain:**
- Context: why something works the way it does, alternatives considered, history.
- Connections between concepts the reader may already know.
- Discussion that reads fine away from the keyboard.

**Should not contain:**
- Step-by-step instructions.
- An exhaustive parameter listing (that belongs in reference).
- Writing that assumes the reader is mid-task and needs an immediate answer.

## Before writing: pick one type

If a page genuinely needs to cover more than one need -- say, a tutorial reader will eventually want the full parameter reference -- write two pages and link between them, rather than one page that mixes types. A reader who is building their first widget doesn't want a complete parameter table interrupting the steps; a reader looking up a parameter doesn't want to read a tutorial's narration to find it.

## Style checklist

Apply these to every page, regardless of type:

- [ ] **active-voice** -- Prefer active voice ("Claude returns a response") over passive ("a response is returned by Claude").
- [ ] **present-tense** -- Describe current behavior in present tense ("the function returns"), not future or past tense.
- [ ] **second-person-reader** -- Address the reader as "you", not "the user" or "one".
- [ ] **descriptive-headings** -- Headings should describe their content specifically (e.g. "Configure authentication"), not vaguely (e.g. "Overview", "Details").
- [ ] **one-action-per-step** -- Each numbered step should ask the reader to do exactly one thing.
- [ ] **defined-acronyms** -- Define an acronym or abbreviation at its first use on the page, or link to where it's defined.
- [ ] **consistent-terminology** -- Use one term per concept throughout the page; don't alternate between synonyms for the same thing.
- [ ] **no-vague-link-text** -- Link text should describe the destination, not say "click here" or "this link".
- [ ] **no-unexplained-jargon** -- Introduce or link any term the target reader may not already know.
- [ ] **short-paragraphs** -- Keep paragraphs focused on one idea; break up paragraphs longer than about five sentences.
- [ ] **concrete-examples** -- Prefer a concrete example (real values, real commands) over an abstract description.
- [ ] **no-redundant-preamble** -- Avoid filler before the content, such as restating the heading in the first sentence.
- [ ] **imperative-for-instructions** -- Phrase instructions as direct commands ("Run the script"), not suggestions ("You could run the script").
- [ ] **consistent-code-formatting** -- Format inline code, file names, and commands consistently with backticks or fenced code blocks, not quotes or italics.
- [ ] **no-unsupported-claims** -- Avoid absolute claims ("always", "never", "the best way") unless they're actually always true.

## Quick self-check before publishing

1. Which of the four types is this page? If you can't answer in one word, split the page.
2. Does every section belong to that type? Move anything that doesn't to a linked page of the right type.
3. Run the style checklist above.
4. If this project's `docs-quality-analyzer` CLI is available, run `docs-quality-analyzer check <page>` for a second opinion before publishing.
