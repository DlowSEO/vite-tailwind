---
title: SEO Agent Pro vs Claude SEO: which one should you run?
description: An honest comparison of SEO Agent Pro and Claude SEO, the two main SEO plugins for Claude Code. What each one does well, what they cost, and which to pick if you hand reports to clients.
date: 2026-12-14
author: Dan Lowry
---

**Short answer:** if you audit your own sites and want the widest range of checks for nothing, run Claude SEO. If you hand audits to clients or a boss and need a report that goes out without being rewritten, SEO Agent Pro is built for that job and Claude SEO is not.

Both run inside [Claude Code](https://claude.com/product/claude-code). Both crawl a site on your own machine and write the findings to files you keep. Neither is a SaaS dashboard. Past that they are aiming at different people, and the honest comparison is more useful than a scoreboard.

## The two tools in one line each

[Claude SEO](https://github.com/AgriciDaniel/claude-seo) is a free, MIT-licensed plugin by Agrici Daniel. At the time of writing its README lists 30 commands, 30 sub-skills and 20 specialist agents, with up to 18 of them auditing a site at once.

SEO Agent is mine. [Lite](/download/) is free and [Pro](/pricing/) is {{pro_price}}. It has [eight commands](/commands/) and eight specialist agents, and its output is a scored, [client-ready report](/white-label/) carrying your own branding.

## Side by side

| | Claude SEO | SEO Agent Pro |
|---|---|---|
| Cost | Free, MIT licensed | {{pro_both}} |
| Commands | 30 | 8 |
| Specialist agents | 20 | 8 |
| Runs on your machine | Yes | Yes |
| Report formats | Markdown, PDF, HTML, Excel | Markdown, PDF, JSON |
| Reports branded as your agency | No | Yes, logo, colours and tone of voice |
| Published scoring method | Methodology docs in the repo | [Public, with the research behind it](/scoring/) |
| Support | GitHub issues and a community | Email, from me |
| Updates | Reinstall or pull the repo | Reach subscribers automatically |

## What Claude SEO does well

Breadth, and it is not close. Thirty commands cover drift monitoring with SQLite snapshots, hreflang generation, programmatic SEO planning, Lighthouse runs across many pages, AI share-of-voice tracking through third-party APIs, and a good deal more. If you want a command for a thing, there is a reasonable chance it exists.

It is also properly maintained open source. The repository has thousands of stars, a CI badge, a large test suite and real documentation. You can read every line, fork it, and change what you do not like. For an in-house SEO auditing their own estate, that combination is hard to argue with, and free is free.

If that describes you, install it and stop reading:

```bash
/plugin marketplace add AgriciDaniel/claude-seo
/plugin install claude-seo@agricidaniel-claude-seo
```

## Where SEO Agent Pro is different

I built SEO Agent around one job: the audit you send to someone who is paying you.

That sounds like a small distinction. In practice it changes everything about what the tool produces.

### The report is the product

Most SEO tooling, free or paid, finishes at the findings. You get a list of problems, scored and sorted, and then you spend two hours turning it into something a client will read. That rewriting step is the actual work, and it is the step SEO Agent removes.

A Pro audit comes out as a document with an executive summary a non-specialist can follow, findings written as recommendations rather than warnings, the specific URLs and values behind every claim, and a priority order you can defend in a meeting. It is written to be sent, not to be processed.

### White-label, properly

[Run `/seo brand` once](/white-label/) and every PDF afterwards carries your business name, your logo, your colours, your contact details and your tone of voice. Not a logo dropped in a corner of someone else's template. The whole document reads as yours, because for an agency or a freelancer, a report that looks like it came from a tool undercuts the fee attached to it.

This is the clearest line between the two products. Claude SEO exports a polished PDF. It does not export a PDF that looks like it came from your agency.

### Eight commands, on purpose

Thirty commands is a feature when you want coverage and a cost when you want to get through a client audit on a Tuesday afternoon. I cut SEO Agent to eight because eight is what I actually reach for: [audit](/commands/audit/), [analyse](/commands/analyse/), [content](/commands/content/), [local](/commands/local/), [geo](/commands/geo/), [backlinks](/commands/backlinks/), [strategy](/commands/strategy/) and [google](/commands/google/).

Fewer commands also means each one is tuned rather than merely present. `/seo audit` crawls up to 500 pages, fans out to eight specialists and returns one scored report, in one step.

### Scoring you can put in front of a client

The [health score and the GEO score](/scoring/) are documented in public: the categories, the weights, and the published research they are built on, including the Princeton GEO paper, Zyppy's citation ranking analysis and Ahrefs' work on content freshness. When a client asks why their AI search readiness is 54, there is an answer, and you can show them where it comes from.

### It works with what you already pay for

SEO Agent reads [Screaming Frog, Ahrefs, Semrush and Sitebulb exports](/integrations/), and pulls live data from Search Console, GA4, CrUX, Moz and Bing Webmaster Tools. It is not trying to replace your crawler. It sits on top of it and writes the report.

## What it costs

Claude SEO costs nothing beyond the Claude Code plan you are already paying for.

SEO Agent Pro is {{pro_both}}, and Lite is free if you want to see the output before paying anything. Both run on your Claude Code plan in exactly the same way, so the question is not really {{pro_monthly}} against free. It is {{pro_monthly}} against the hour or two you spend rewriting audit output into something sendable, every time you do an audit.

If you do one audit a year, that maths does not work and you should use the free tool. If you bill for audits, it tends to pay for itself on the first one.

## Which one is for you

**Pick Claude SEO if** you audit your own sites, you want the widest set of commands, you like reading and changing the code, or you are not sending the output to anyone who is paying for it.

**Pick SEO Agent Pro if** you deliver audits to clients or to a boss, you want reports that carry your own branding without any design work, you would rather learn eight commands than thirty, or you want someone to email when something breaks.

**Or run both.** They install side by side, they do not conflict, and [SEO Agent Lite](/download/) is free. Point both at the same site, read both outputs, and keep whichever one you would be happy to attach to an email. That is the only comparison that settles it.

*Facts about Claude SEO in this post were taken from its public repository on 14 December 2026. Features on both sides change quickly, so check the current documentation before you decide.*
