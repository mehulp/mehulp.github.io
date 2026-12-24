---
title: Study Hub
section: projects
date: 2026-11-20
tags: [python, fastapi, react, microservices, study-hub]
visibility: public
home: 1
status: Live App
live_url: https://study-hub.mehul-patankar.workers.dev/
repo_url: https://github.com/mehulp/study-hub
summary: A study plan, not a pile of bookmarks. What to read next, in order, with interview practice built in.
---

*A study plan, not a pile of bookmarks. What to read next, in order, with interview practice built in.*

## How It Started

While preparing for technical and system design interviews, I was collecting articles, videos, tutorials and other learning resources.

Over time, these were scattered across browser bookmarks, notes and different applications. I often found myself searching for something I had already saved.

I wanted a simple way to organise these resources, group them by topic, and come back to them when needed.

Study Hub grew out of an earlier bookmark management project I had been experimenting with. As I started using it for my own interview preparation, the idea of turning it into a dedicated learning tool made more sense.

It also gave me a good opportunity to get back into hands-on development and revisit some of the architectural concepts I'd been working with as an Engineering Manager.

Using it for my own preparation, I realised that a well-organised library still wasn't enough. What I actually needed was a plan: what to read next, in what order, and when to practise saying it out loud. So I reorganised the application around Learning Plans.

## What It Does

Study Hub helps me plan what to study and work through it in order.

I can:

- Start a ready-made track in one click, such as System Design Foundations or Behavioural and Leadership Interviews, with hand-picked resources and reading times.
- Build my own Learning Plans, with a status, priority and target date for each resource.
- See on the home page what to read next in each plan, and how far I've got.
- Practise a plan's topic in [InterviewPal](interviewpal.md) and see the results back on the plan.
- Save articles, videos and other links with notes and tags, and search and filter them.
- Share a plan with a study partner, who can copy it into their own plans and follow it with their own progress.
- Delete my account and everything in it whenever I want.

The idea is fairly simple: spend less time deciding what to study and more time actually studying it.

## How It's Built

I used **ChatGPT and Claude Code** throughout development.

**ChatGPT** helped me think through the requirements, architecture, technical decisions and trade-offs. **Claude Code** helped with implementation, testing, debugging and making changes to the code.

My focus was on understanding what we were building, reviewing the decisions, testing the application and learning from the process, rather than writing every line of code myself.

I used **Python and FastAPI** for the backend, **React and TypeScript** for the frontend, and **PostgreSQL** for data storage.

The backend is divided into five services:

- **Gateway:** A single entry point for API requests.
- **Auth:** Login, authentication and tokens.
- **Items:** Learning resources, tags, Learning Plans, ready-made tracks and practice results.
- **Board:** Shared boards and plans, and who can access them.
- **Connectors:** Receives resources sent in from other tools, using a personal token.

Each service has its own responsibilities and database schema.

The application runs on Railway for the backend and Cloudflare Workers for the frontend.

For a personal learning application, a simpler architecture would certainly have worked. I deliberately chose multiple services because I wanted to work through service boundaries, authentication, communication and deployment in practice.

## Interesting Decisions and Challenges

**Deciding what should be a separate service**

One of the things I wanted to understand better was where to draw service boundaries.

For example, Learning Plans could have been a separate service, but they are closely related to the resources a user already owns. Keeping them together made more sense.

Sharing resources was different. It needed its own permissions and rules, so I kept that responsibility in the Board service.

**Handling authentication and permissions**

I wanted to explore the difference between identifying a user and deciding what that user is allowed to do.

The Gateway checks authentication, but the backend services also verify tokens independently. The Board service handles permissions such as who can manage a board and who can only view it.

This helped me work through authentication and role-based access control beyond just reading about them.

**Sharing resources without tightly coupling services**

When someone shares a resource, the Board service stores a copy of the information needed to display it.

This avoids repeatedly calling the Items service whenever another user opens the board. The trade-off is that changes to the original resource may not automatically appear in the shared copy.

A shared plan follows the same rule.

It was a useful example of how even a small application can involve decisions around data ownership and consistency.

**Connecting two applications without an API**

InterviewPal has no server and no accounts, and I wanted to keep it that way. So the two applications talk only through links.

A plan opens InterviewPal with the matching practice pack. When I finish, a "Back to study plan" link carries a short report back: how many questions I answered and how I rated them, never the answers themselves. The results only travel when I click the link.

## What I Learned

The biggest learning wasn't any particular framework or technology.

It was working through the small decisions that come up while building an application: where a piece of functionality belongs, how services communicate, what happens when something fails, and whether the additional complexity is really justified.

I also got practical experience with building APIs, managing database changes, writing tests and deploying an application.

I've maintained an architecture and decision log alongside the code. Looking back at why I made a particular choice has been just as useful as writing the code itself.

## Where It Stands

Study Hub is deployed and open to anyone with a free account. Learning Plans, ready-made tracks, sharing and the connection with [InterviewPal](interviewpal.md) are all working, so reading and practising are now part of the same flow.

I'm continuing to improve it as part of my learning.

There's still room for improvement, but the application already serves the purpose for which I started building it.

**Links**

- <a href="https://study-hub.mehul-patankar.workers.dev/" target="_blank" rel="noopener">Try Study Hub</a>
- <a href="https://study-hub.mehul-patankar.workers.dev/demo.mp4" target="_blank" rel="noopener">Watch the 75-second walkthrough</a>
- <a href="https://github.com/mehulp/study-hub" target="_blank" rel="noopener">View the code on GitHub</a>
