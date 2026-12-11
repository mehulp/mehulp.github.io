---
title: Trying out Matt Pocock’s skills in Claude Code
section: blog
date: 2026-12-11
tags: [ai, building]
visibility: public
---

For a while, I have been building my side projects in a simple, spec-driven way. I write down what I want, hand the brief to Claude Code, and start building. It works fine for small things, but on bigger projects the cracks show. Decisions get made on the fly, names drift, and the chat context gets bloated.

I only recently learned about "skills." Honestly, I am probably late to the party—plenty of people have been using them for a while. I am not an early adopter showing off something new; I just finally read up on them and decided to give them a try.

The idea is simple. A skill is a folder of written instructions that an AI agent loads only when needed. Inside is a SKILL.md file with a name, a one-line description, and the steps for a task. The agent always sees the one-line descriptions, so it knows what exists, but it only reads the full instructions when you call the skill or the task matches. That keeps the context clean.

While looking for examples, I found Matt Pocock’s open-source plugin, mattpocock-skills. It ships with 27 skills for planning, specs, tickets, testing, and pull requests. I tested it on a new project: a local PDF book reader.

Out of the 27 skills, I only used a handful, and most of the value happened on day one before any code was written.

Instead of pasting my brief and coding right away, I ran /grill-with-docs. Claude did not write a single line of code. It asked me 31 questions across three rounds, with a recommended answer for each. That forced me to settle things early—like how a book is tracked if a file moves, where reading state lives, and how the app window behaves. After an hour, I had a GLOSSARY.md with 19 agreed terms and five Architecture Decision Records (ADRs).

From there, the skills chained together. /to-spec turned our chat into a spec with 70 user stories and two testing boundaries. It paused to ask for an issue tracker, so I ran /setup-matt-pocock-skills, which set up my GitHub labels, docs layout, and a short rules block in CLAUDE.md. Then the spec went up as Issue #1.

Next, /to-tickets split Issue #1 into 11 small, vertical-slice tickets (#2–#12) with blocking links showing the build order. When coding started, I used the tdd skill to build test-first and the pr skill to write clean pull request descriptions.

For the first few PRs, I accidentally ran Claude Code’s built-in /code-review instead of Matt’s. When I finally used Matt’s code-review skill, I saw why it works so well.

Instead of one generic pass, it runs two fresh helper agents in parallel:

- **Standards:** Checks the repo’s own rules (CLAUDE.md, GLOSSARY.md, ADRs) and watches for 12 classic code smells from Martin Fowler’s Refactoring. Repo rules always win, and smells are only judgement calls.
- **Spec:** Reads the linked GitHub issue and flags what is missing, what was added without being asked, and what looks done but is wrong.

![Claude Code's agent map: the code-review skill running a Standards review and a Spec review of PR #31 side by side](images/code-review-agent-map.webp)

Keeping the two reports side by side matters. Code can follow every rule and still build the wrong thing, or match the spec while breaking project conventions. Separating them stops a clean pass on one side from hiding problems on the other. It also never edits code on its own—it just reports, and you decide what to fix.

Looking back, three things stood out. Decisions happened before code, and later code even cited our early ADRs. Naming never drifted because every skill read the same glossary. And the work actually fit in the agent's context—I built and merged ten tickets over two days across multiple resets, while staying in control at every step.

It was not perfect. After a few context resets, the PR format drifted because I forgot to reload the pr skill. I also only loaded tdd once. And some good habits, like breaking code on purpose to make sure a test fails, came from me, not a skill.

Even if I arrived late to skills, I am glad I tried them. Pairing spec-driven work with a few repeatable skills cut down the drift and let me spend more time actually shipping.
