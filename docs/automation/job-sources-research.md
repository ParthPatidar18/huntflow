# Job Sources: Collection Research & Design

**Prepared by:** Automation Engineer
**Scope:** Research and design only — no implementation code included.
**Sources covered:** Greenhouse, Lever, Ashby, Wellfound, Company career pages
**Date:** July 2026

---

## 1. Purpose

This document evaluates five categories of job-posting sources for a collection pipeline. For each source it covers:

- How data can be collected (API vs. scraping, endpoint shape)
- Authentication requirements
- Rate limits
- Scraping/collection difficulty
- Reliability and long-term maintenance risk

It closes with a single comparison table and a recommended source-tiering strategy.

---

## 2. Greenhouse

**Collection method:** Public **Job Board API** (JSON), no scraping required.

- List jobs: `GET https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs`
- Add `?content=true` to include full HTML job description, departments, and offices.
- Single job: `GET https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs/{job_id}`
- The `{board_token}` is the company's slug as it appears in `boards.greenhouse.io/{board_token}`. There is no discovery endpoint that lists all Greenhouse customers or tokens — each must be identified separately (e.g., from a company's careers page link, a token catalog, or crawling).
- A separate, richer **Harvest API** exists for Greenhouse customers themselves (candidates, applications, interviews) but is not relevant for external job collection and requires an API key.

**Authentication:** None required for GET/read endpoints — job board data is intentionally public. Only the *application submission* endpoint (`POST .../jobs/{id}`) requires Basic Auth with a Base64-encoded Job Board API key, which is irrelevant to a read-only collector.

**Rate limits:** No published hard rate limit on the public Job Board API GET endpoints; responses are cacheable and commonly described as effectively unthrottled for reasonable polling. Best practice is still to self-limit (e.g., 1 request/sec per token) and use `updated_at` to avoid unnecessary full re-pulls, since limits are undocumented and could change without notice.

**Scraping difficulty:** Low. Clean, stable JSON schema; no HTML parsing or JS rendering needed.

**Reliability:** High. Widely used, stable schema, large market share among tech companies, minimal historical breaking changes. Main long-term risk is board tokens changing if a company migrates ATS.

---

## 3. Lever

**Collection method:** Public **Postings API** (JSON), separate from Lever's authenticated Data API.

- List postings: `GET https://api.lever.co/v0/postings/{company}?mode=json`
- Supports query params for filtering at the source: `team`, `department`, `location`, `commitment`, `level`, `skip`, `limit`.
- `{company}` is the Lever site slug. As with Greenhouse, there is no enumeration endpoint — slugs must be sourced externally.
- A distinct **Data API** (`api.lever.co/v1`) exposes candidates/opportunities/pipeline data but requires OAuth2 or an API key and is not needed for job collection.

**Authentication:** None for the public Postings API (read-only, designed for building external job boards).

**Rate limits:** The Postings API itself has no separately published read-limit, but Lever's platform-wide API guidance (documented for the authenticated Data API) is a steady-state ~10 requests/sec per key with bursts to ~20 req/sec via token-bucket, and a much stricter 2 req/sec on POST/application-submission endpoints. Treating the public postings endpoint with the same conservative ~1–2 req/sec self-imposed limit per company is a safe default. Expect `429` with a `Retry-After` header if exceeded; implement exponential backoff.

**Scraping difficulty:** Low, comparable to Greenhouse. Two caveats: (1) some Lever customers disable the public postings endpoint or route through vanity/custom domains, meaning the documented pattern doesn't always resolve; (2) job descriptions are returned as HTML strings requiring sanitization.

**Reliability:** Medium-High. API itself is stable, but adoption is less universal than Greenhouse and a meaningful subset of companies opt out of the public feed or obscure their slug, increasing coverage gaps versus outright breakage.

---

## 4. Ashby

**Collection method:** Public **Job Postings API** (JSON), purpose-built for external career-page/job-board use.

- `GET https://api.ashbyhq.com/posting-api/job-board/{jobBoardName}?includeCompensation=true`
- `{jobBoardName}` is taken from the company's Ashby-hosted board URL (`jobs.ashbyhq.com/{jobBoardName}`).
- Ashby also exposes a broader authenticated API (`jobPosting.list`, `jobPosting.info`, etc.) intended for Ashby customers building fully custom careers pages; this requires an API key with `jobsRead` permission and is unnecessary for simple external collection, though it offers finer control (e.g., `listedOnly=true` to exclude unlisted postings, or fetching individual postings with full application-form schema).

**Authentication:** None for the public posting-api/job-board endpoint. The customer-facing `jobPosting.*` endpoints require an API key and are not applicable to third-party collection.

**Rate limits:** Not publicly documented for the posting-api/job-board endpoint; third-party wrapper services built on it enforce their own conservative per-minute caps, suggesting Ashby's underlying limits are moderate rather than generous. Self-limit similarly to Greenhouse/Lever (~1 req/sec per company) as a conservative default.

**Scraping difficulty:** Low. Clean JSON; notably includes structured compensation data via `includeCompensation=true`, which is uncommon among ATS public feeds and valuable if salary data matters.

**Reliability:** Medium-High. Ashby is a newer, fast-growing ATS with strong API design discipline, but has a smaller customer base than Greenhouse/Lever, so aggregate coverage of the job market is lower even though the mechanism itself is dependable.

---

## 5. Wellfound (formerly AngelList Talent)

**Collection method:** No public job API. Wellfound is a **consumer job board**, not an ATS, and does not offer an external postings endpoint. Data collection requires **browser-based scraping** of `wellfound.com` search/listing pages, which are rendered via a GraphQL-backed Next.js app.

- Job data is embedded in the page's `__NEXT_DATA__` / Apollo client-side cache rather than in clean server HTML, so a scraper generally needs to either render the page (headless browser) or reverse-engineer and call the underlying `/graphql` endpoint directly with observed query signatures.
- Listing pages paginate roughly 50 jobs per page; comprehensive collection across role/location filters can span hundreds of pages.

**Authentication:** None required to view public listings, but this is irrelevant because the barrier is anti-bot defense, not auth.

**Rate limits:** Not published (no official API), but in practice access is gated by **Cloudflare and DataDome** anti-bot protection on search, company-profile, and job-detail pages — these actively fingerprint TLS/canvas/WebGL and block naive HTTP clients well before any conventional "requests per minute" ceiling is reached.

**Scraping difficulty:** High.
- Requires a stealth/anti-detect headless browser (e.g., anti-fingerprint Firefox/Chromium builds) and rotating datacenter → residential proxy escalation to sustain access.
- The GraphQL endpoint can be called directly if reverse-engineered, reducing overhead versus full browser rendering, but query shapes and auth tokens embedded in the page are subject to change without notice, breaking the integration silently.
- No official ToS-sanctioned collection path exists; this must be treated as unsupported scraping with associated legal/ToS risk that should be reviewed before implementation.

**Reliability:** Low. Anti-bot posture actively adversarial and evolving; third-party scrapers report needing continuous maintenance and proxy cost scaling. Expect frequent breakage and treat as a best-effort, lower-priority source rather than a dependable pipeline input.

---

## 6. Company Career Pages (direct)

**Collection method:** Varies per company — no single pattern. Falls into three practical buckets:

1. **ATS-embedded pages** — many "custom" career pages are just a themed wrapper around Greenhouse/Lever/Ashby/Workday/etc. In these cases, inspecting the page's network requests or embed script usually reveals the underlying ATS API, and that ATS's method (Sections 2–4) should be used instead of scraping the wrapper HTML.
2. **Fully custom pages** — company-built career sites with bespoke HTML/JS and no identifiable third-party ATS API. Require per-company HTML scraping or headless-browser rendering (for JS-rendered listings) with a hand-built parser/selector map per site.
3. **Structured data feeds** — a subset of company sites publish `JobPosting` JSON-LD (schema.org) inside page `<script type="application/ld+json">` tags for SEO purposes (Google for Jobs). Where present, this is by far the cleanest non-ATS extraction path and should be checked first before writing a custom scraper.

**Authentication:** Essentially always none — these are public marketing pages. The complexity is structural (parsing), not access-control.

**Rate limits:** No formal limits; governed by each site's own infrastructure and any generic bot-mitigation (Cloudflare, Akamai, etc.) it happens to run, which varies enormously by company size and security posture.

**Scraping difficulty:** High and heterogeneous — effectively **one integration per company**.
- No shared schema; field names, pagination style (numbered pages, infinite scroll, "load more" buttons), and rendering method (static HTML vs. client-side JS) differ per site.
- Selectors break silently whenever a company redesigns its site, with no changelog or versioning to detect the break proactively — this is the single biggest ongoing maintenance cost of this source category.
- robots.txt and ToS review is needed on a per-site basis before scraping.

**Reliability:** Low-Medium, and the *distribution* matters more than the average: JSON-LD-equipped sites are highly reliable and cheap to maintain; fully custom sites without structured data are fragile and require ongoing per-site upkeep. In practice, a large share of "custom" career pages will resolve back into Section 2–4 ATS APIs on inspection, shrinking the truly-custom long tail.

---

## 7. Comparison Table

| Source | Collection Method | Auth Required | Rate Limits | Scraping Difficulty | Reliability | Coverage / Notes |
|---|---|---|---|---|---|---|
| **Greenhouse** | Public JSON API (`boards-api.greenhouse.io`) | None (GET) | Undocumented, effectively unthrottled; self-limit recommended | **Low** | **High** | Slug/token must be sourced externally; large market share |
| **Lever** | Public JSON API (`api.lever.co/v0/postings`) | None (GET) | ~10 req/s platform norm; self-limit ~1–2 req/s recommended; 429 + backoff | **Low** | **Medium–High** | Some customers disable public feed or use vanity domains |
| **Ashby** | Public JSON API (`api.ashbyhq.com/posting-api/job-board`) | None (GET) | Undocumented; self-limit ~1 req/s recommended | **Low** | **Medium–High** | Smaller customer base; strong schema incl. compensation |
| **Wellfound** | No public API; browser scraping of GraphQL-backed pages | None (but Cloudflare + DataDome anti-bot gating) | No published limit; anti-bot blocks precede any rate ceiling | **High** | **Low** | Requires stealth browser + proxy rotation; ToS risk; frequent breakage |
| **Company career pages** | Heterogeneous: ATS-embedded, custom HTML/JS, or JSON-LD | None (public pages) | None formal; varies by site's own bot mitigation | **High** (per-site) | **Low–Medium** | Check for embedded ATS or JSON-LD first; else 1 integration per company |

---

## 8. Recommended Collection Strategy

1. **Tier 1 (primary, automatable at scale):** Greenhouse, Lever, Ashby public APIs. Build one generic connector per platform, discover company tokens/slugs via a maintained catalog or crawl, and poll on `updated_at`/`id` deltas to minimize load.
2. **Tier 2 (secondary, per-site effort):** Company career pages — first attempt to resolve each to an underlying ATS (Tier 1) or to JSON-LD `JobPosting` markup before building any bespoke scraper. Budget ongoing maintenance for the residual custom-HTML long tail.
3. **Tier 3 (opportunistic, higher cost/risk):** Wellfound — treat as a lower-priority, best-effort source given adversarial anti-bot posture, likely proxy costs, and ToS considerations that should be reviewed with legal before implementation. Suitable for periodic batch pulls rather than continuous polling.

This document is research/design only; no scraper or API client code is included here by design.
