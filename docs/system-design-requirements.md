# URL Shortener System Design Requirements

In system design interviews (especially for designing a URL shortener like TinyURL), functional and non-functional requirements are often categorized into **Green** (explicitly given), **Brown** (implied/standard assumptions you should clarify), and **Ambiguous** (underspecified areas where you must ask probing questions to define scope).

Here is how those requirements break down for a URL shortener:

This document is a cross-cutting interview/reference aid, not a replacement for repository scenario briefs. Repository-specific requirements and acceptance criteria are in [Greenfield](../requirements/greenfield.md), [Brownfield](../requirements/brownfield.md), and [Ambiguous](../requirements/ambiguous.md). Assignment priorities and implementation scope remain authoritative in [MASTER_PROMPT.md](../MASTER_PROMPT.md). For repository scenarios, "Green", "Brown", and "Ambiguous" should not be confused with Scenario A, Scenario B, and Scenario C.

## Green requirements (explicit/core)

- Create a short URL from a valid long URL.
- Redirect a short URL to its original long URL.
- Keep short URLs unique.
- Support high read volume for redirects.

## Brown requirements (implied/standard assumptions)

- Clarify whether redirects should use HTTP 301 or 302 and confirm the tradeoff.
- Assume availability and low latency are important unless the rubric specifies otherwise.
- Assume links should remain available according to a configured expiration or retention policy.
- Assume abuse prevention, rate limiting, observability, and basic operational reliability are expected.
- State scale assumptions explicitly (for example, daily shortened links, redirects per second, and read/write ratio) and validate them.

## Ambiguous requirements (must clarify to scope)

- Are custom aliases supported, and if so, who can reserve or claim them?
- Are links configurable with expiration, deletion, or activation status?
- What is the required scale, retention period, and availability target?
- Is analytics required, and what events or dimensions are collected?
- Is authentication or tenant/account ownership required?
- Are geographic redirects, link previews, QR codes, or bulk/API access in scope?
- What privacy, consent, retention, and access controls apply to analytics and click data?
- What are the abuse-prevention and collision-handling policies?

These categories help structure requirements gathering; the specific items should be confirmed against the assignment rubric or interview brief.

## Repository mapping

- **Explicit/core URL behavior:** [Greenfield requirements](../requirements/greenfield.md)
- **Caching and brownfield constraints:** [Brownfield requirements](../requirements/brownfield.md)
- **Privacy and unresolved analytics decisions:** [Ambiguous requirements](../requirements/ambiguous.md)
- **Implementation evidence and claim boundaries:** [Assignment coverage](assignment-coverage.md) and [Limitations](limitations.md)
