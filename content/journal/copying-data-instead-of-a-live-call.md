---
title: Copying data instead of a live call
section: journal
date: 2026-11-04
tags: [building, study-hub]
visibility: public
---

First plan in Study Hub was to have the Board service call Items every time someone opened a shared board. Tested it with a second user and it broke right away, since Items only returns your own data.

The textbook fix was service-to-service auth and a new internal endpoint, which felt like too much plumbing for a small app. Just copied the title and URL onto the board at add-time and moved on. Thought about revisiting it after adding editing, then dropped it. Even if the fields update silently, the viewer still has no way of knowing anything changed.
