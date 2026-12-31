#!/usr/bin/env python3
"""Vettlo static site generator.

Builds two outputs from the same page definitions:
  dist/site/     -> deploy-ready (Cloudflare Pages / Netlify), clean URLs, full <head> SEO
  dist/preview/  -> artifact preview: relative links to .../index.html, root page without skeleton
"""
import html as _html
import json
import html, os, re, shutil
from pathlib import Path

ROOT = Path(__file__).parent
import hashlib as _hl
PORTAL_V = _hl.md5((ROOT / "src" / "portal-client.js").read_bytes()).hexdigest()[:8]
DIST = ROOT / "dist"
DOMAIN = "https://vettlo.com"
UPDATED = "2026-10-02"
# Pre-launch: keep the whole site out of search results until placeholders are filled.
PRELAUNCH_NOINDEX = False
# Pages built but kept out of the index (and the sitemap) until they carry enough unique content, e.g. tool reviews without plan-level depth.
NOINDEX = {"/write-for-us/"}  # contributor page: no published guest posts yet
NO_SITEMAP = {"/404/", "/vendors/login/", "/vendors/app/", "/vendors/admin/"}
INDEXNOW_KEY = "c3fbbb23bcc5213c7fb866222a0f102b"
UPDATED_H = "Oct 2, 2026"

# Real page refreshes (prices re-checked, content updated) are recorded in data/updates.json:
#   {"/tools/best-crm-software/": {"updated": "2026-10-27", "checked": "2026-10-27", "note": "..."}}
# Pages show "Updated <date>" from here, falling back to their publish date.
import json as _json, datetime as _dt
UPDATES = _json.loads((Path(__file__).parent / "data" / "updates.json").read_text())


def hdate(iso):
    d = _dt.date.fromisoformat(iso)
    return f"{d.strftime('%b')} {d.day}, {d.year}"


def page_dates(url, published, checked_iso):
    u = UPDATES.get(url, {})
    updated = max(u.get("updated", published), published)
    checked = max(u.get("checked", checked_iso), checked_iso)
    return updated, checked


def byline(url, published, checked_iso):
    updated, checked = page_dates(url, published, checked_iso)
    return (f'<div class="byline"><div class="avatar team-mark">{LOGO}</div><div class="who"><b>By <a href="/team/">Vettlo Editorial Team</a></b>'
            f'<span>Updated <time datetime="{updated}">{hdate(updated)}</time> · Prices verified {hdate(checked)}</span>'
            + (f'<span class="chg">Latest change: {_html.escape(UPDATES[url]["note"], quote=False)}</span>' if UPDATES.get(url, {}).get("note") else "")
            + '</div></div>')
YEAR = 2026

# Geist is self-hosted (see @font-face in src/site.css); preloading the Latin file lets text render in it on first paint.
FONTS = '<link rel="preload" href="/assets/fonts/geist-latin.woff2" as="font" type="font/woff2" crossorigin>'

LOGO = ('<svg viewBox="0 0 32 32" aria-hidden="true"><rect width="32" height="32" rx="8" fill="var(--brand)"/>'
        '<path d="M8.5 10.5l6.2 12.2c.5 1 1.9 1 2.4 0L24.5 8" fill="none" stroke="var(--brand-ink)" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"/></svg>')

CHECK = '<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M4 10.5l4 4 8-9" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>'

STAMP = ('<svg class="stamp stamp-anim" viewBox="0 0 120 120" aria-hidden="true">'
         '<defs><path id="sc" d="M60 60 m-44 0 a44 44 0 1 1 88 0 a44 44 0 1 1 -88 0"/></defs>'
         '<circle cx="60" cy="60" r="56" fill="var(--stamp-soft)" stroke="var(--stamp)" stroke-width="3"/>'
         '<circle cx="60" cy="60" r="34" fill="none" stroke="var(--stamp)" stroke-width="1.5"/>'
         '<text font-family="JetBrains Mono, monospace" font-size="10.5" letter-spacing="3" fill="var(--stamp)" font-weight="700">'
         '<textPath href="#sc">SCORED IN THE OPEN · SCORED IN THE OPEN ·</textPath></text>'
         '<path d="M45 61l10 10 21-23" fill="none" stroke="var(--stamp)" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/></svg>')

DRAFT = ('<div class="draftbar"><div class="wrap"><strong>Draft preview.</strong> Dashed fields '
         '<span class="fill">like this</span> must be filled with verified information before launch.</div></div>')

NAV = [("/best-tools/", "Categories"), ("/guides/", "Guides"), ("/about/", "About")]


def header(cur):
    links = "".join(
        f'<a href="{h}"{" aria-current=\"page\"" if cur == h else ""}>{t}</a>' for h, t in NAV)
    return f"""<a href="#main" class="eyebrow" style="position:absolute;left:-999px">Skip to content</a>
<header class="site-head"><div class="wrap">
<a class="brand" href="/">{LOGO}<b>vettlo</b></a>
<nav class="nav" aria-label="Main">{links}<a class="btn small" href="/contact/">Suggest a tool</a></nav>
</div></header>"""


FOOTER = f"""<footer class="site-foot"><div class="wrap">
<div class="cols">
<div><a class="brand" href="/">{LOGO}<b>vettlo</b></a>
<p>Reviews of the software businesses run on.</p></div>
<div><h4>Tools</h4><ul><li><a href="/reviews/">All reviews</a></li><li><a href="/best-tools/">All categories</a></li><li><a href="/guides/">Guides</a></li><li><a href="/software-price-index/">Price index</a></li><li><a href="/contact/">Suggest a tool</a></li></ul></div>
<div><h4>Trust</h4><ul><li><a href="/methodology/">How we vet</a></li><li><a href="/how-we-make-money/">How we make money</a></li></ul></div>
<div><h4>Company</h4><ul><li><a href="/about/">About Vettlo</a></li><li><a href="/vendors/">For vendors</a></li><li><a href="/badges/">Badges for vendors</a></li><li><a href="/write-for-us/">Write for us</a></li><li><a href="/contact/">Contact</a></li><li><a href="https://www.linkedin.com/company/vettlo/" rel="me noopener" target="_blank">LinkedIn</a></li><li><a href="https://www.youtube.com/@vettlocom" rel="me noopener" target="_blank">YouTube</a></li></ul></div>
</div>
<div class="legal"><span>© {YEAR} Vettlo. All rights reserved.</span><span><a href="/privacy/">Privacy</a> · <a href="/terms/">Terms</a> · <a href="/refunds/">Refunds</a></span></div>
</div></footer>"""

NL_SCRIPT = """<script>
document.querySelectorAll('form[data-nl]').forEach(function(f){
  f.addEventListener('submit', function(e){ e.preventDefault();
    var m = f.parentElement.querySelector('.nl-note');
    if (m) m.textContent = "Thanks. The briefing hasn't launched yet, so we didn't save your email. Check back soon.";
  });
});
</script>"""


def newsletter():
    return """<section class="section" id="newsletter"><div class="wrap"><div class="newsletter">
<div><span class="eyebrow">The Vettlo Briefing</span><h2>One email a week for people who buy software for their team.</h2>
<p>New reviews, price changes we spotted, and what other teams are switching to.</p></div>
<div><form class="nl-form" data-nl><label for="nl-email" style="position:absolute;left:-999px">Work email</label>
<input id="nl-email" type="email" required placeholder="you@company.com" autocomplete="email"><button class="btn" type="submit">Subscribe</button></form>
<p class="nl-note">Free. Unsubscribe anytime.</p></div>
</div></div></section>"""


# ------------------------------------------------------------------ pages
PAGES = {}


def fit_title(*options, limit=62):
    """First option that fits Google's title width (about 60 characters); the last one is the fallback."""
    for t in options:
        if len(t) <= limit:
            return t
    return options[-1]


# Security headers. Keep the CSP sources in sync with what pages load: Google's favicon service for logos,
# Cloudflare Web Analytics. Inline scripts and styles are used on some pages, hence 'unsafe-inline'.
CSP = "; ".join([
    "default-src 'self'",
    "script-src 'self' 'unsafe-inline' https://static.cloudflareinsights.com",
    "style-src 'self' 'unsafe-inline'",
    "font-src 'self'",
    "img-src 'self' data: https://www.google.com https://*.gstatic.com",
    "connect-src 'self' https://cloudflareinsights.com",
    "frame-ancestors 'none'", "base-uri 'self'", "form-action 'self'", "object-src 'none'", "upgrade-insecure-requests",
])
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "X-Frame-Options": "DENY",
    "Strict-Transport-Security": "max-age=31536000",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=(), payment=(), usb=(), interest-cohort=()",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Content-Security-Policy": CSP,
}


def page(path, title, desc, body, cur=None, jsonld=None, ptype="website"):
    if len(title) > 62 and title.endswith(" | Vettlo"):  # Google shows the site name anyway; keep the words that matter
        title = title[: -len(" | Vettlo")]
    if len(desc) > 158:  # keep meta descriptions inside Google's snippet width
        cut = desc[:155].rsplit(" ", 1)[0].rstrip(",;:")
        desc = cut + "…"
    PAGES[path] = dict(title=title, desc=desc, body=body, cur=cur, jsonld=jsonld or [], ptype=ptype)


def _bf(text):
    t = text.strip().rstrip(".")
    return t[0].lower() + t[1:] if t[:4] in ("Best", "best") else t


def answer_box(lead, items):
    """Answer-first summary at the top of a review: one quotable sentence plus a short pick list."""
    lis = "".join(f"<li><b>{n}</b> ({v}/100): {_bf(x)}.</li>" for n, v, x in items)
    return f'<section class="answer" id="answer" aria-label="Short answer"><h2>Short answer</h2><p>{lead}</p><ul>{lis}</ul></section>'


ORG = {"@context": "https://schema.org", "@type": "Organization", "name": "Vettlo", "url": DOMAIN,
       "logo": DOMAIN + "/assets/logo.svg", "description": "Reviews of business software, scored on published criteria.",
       "contactPoint": {"@type": "ContactPoint", "contactType": "editorial", "url": DOMAIN + "/contact/", "availableLanguage": "English"},
       "sameAs": ["https://www.linkedin.com/company/vettlo/", "https://www.youtube.com/@vettlocom"]}

DEPTS = [
    ("Sales", "Pipeline, prospecting and calling", [
        ("best-crm-software", "CRM Software", "Pipelines, contacts and deal tracking", True),
        ("best-sales-engagement-software", "Sales Engagement Platforms", "Sequenced outreach across email, calls and LinkedIn", True),
        ("best-conversation-intelligence-software", "Conversation Intelligence", "Call recording, coaching and deal insights", True),
        ("best-b2b-data-providers", "B2B Contact Data Providers", "Emails, mobile numbers and enrichment", True),
        ("best-sales-dialers", "Sales Dialers", "Power, parallel and predictive dialing", True),
        ("best-sales-commission-software", "Sales Commission Software", "Comp plans, payouts and statements", False),
        ("best-cpq-software", "CPQ Software", "Configure, price and quote", False),
        ("best-sales-enablement-software", "Sales Enablement Software", "Content, playbooks and rep training", False),
        ("best-proposal-software", "Proposal Software", "Proposals, quotes and e-signature", False),
        ("best-sales-forecasting-software", "Sales Forecasting Software", "Pipeline rollups and forecast calls", False)]),
    ("Marketing", "Email, automation and search", [
        ("best-email-marketing-software", "Email Marketing Software", "Newsletters, campaigns and automations", True),
        ("best-marketing-automation-software", "Marketing Automation", "Lead nurturing, scoring and journeys", True),
        ("best-seo-tools", "SEO Tools", "Rank tracking, audits and keyword research", True),
        ("best-social-media-management-tools", "Social Media Management", "Scheduling, inbox and analytics", True),
        ("best-landing-page-builders", "Landing Page Builders", "Pages, forms and A/B tests", False),
        ("best-webinar-software", "Webinar Software", "Live and on-demand events", True),
        ("best-sms-marketing-software", "SMS Marketing Software", "Text campaigns and automations", False),
        ("best-ab-testing-tools", "A/B Testing Tools", "Experiments on sites and apps", False),
        ("best-affiliate-marketing-software", "Affiliate Marketing Software", "Partner tracking and payouts", False)]),
    ("Projects & operations", "Planning, tracking and docs", [
        ("best-project-management-software", "Project Management Software", "Tasks, timelines and team workload", True),
        ("best-time-tracking-software", "Time Tracking Software", "Timesheets, billable hours and reports", True),
        ("best-knowledge-base-software", "Knowledge Base Software", "Internal wikis and documentation", True),
        ("best-resource-management-software", "Resource Management Software", "Capacity, scheduling and utilization", False),
        ("best-workflow-automation-software", "Workflow Automation Software", "No-code automations between apps", True),
        ("best-okr-software", "OKR Software", "Goals, check-ins and alignment", False),
        ("best-online-form-builders", "Online Form Builders", "Forms, surveys and data capture", False),
        ("best-appointment-scheduling-software", "Appointment Scheduling Software", "Booking pages and calendars", False)]),
    ("Customer support", "Tickets, chat and feedback", [
        ("best-help-desk-software", "Help Desk Software", "Ticketing, SLAs and shared inboxes", True),
        ("best-live-chat-software", "Live Chat Software", "Website chat, bots and routing", True),
        ("best-ai-customer-service-agents", "AI Customer Service Agents", "AI that resolves tickets on its own", True),
        ("best-call-center-software", "Call Center Software", "Inbound queues, IVR and routing", False),
        ("best-customer-success-software", "Customer Success Software", "Health scores, renewals and playbooks", False),
        ("best-customer-feedback-software", "Customer Feedback Software", "NPS, CSAT and surveys", False)]),
    ("HR & people", "Hiring, payroll and people data", [
        ("best-hris-software", "HRIS Software", "Employee records, time off and onboarding", True),
        ("best-payroll-software", "Payroll Software", "Pay runs, taxes and benefits", True),
        ("best-applicant-tracking-systems", "Applicant Tracking Systems", "Job posts, pipelines and interviews", True),
        ("best-performance-management-software", "Performance Management Software", "Reviews, goals and feedback", False),
        ("best-employee-engagement-software", "Employee Engagement Software", "Pulse surveys and recognition", False),
        ("best-time-and-attendance-software", "Time and Attendance Software", "Clock-ins, shifts and overtime", False),
        ("best-learning-management-systems", "Learning Management Systems", "Courses, training and compliance", True),
        ("best-employer-of-record-services", "Employer of Record Services", "Hiring and paying staff abroad", False)]),
    ("Finance", "Books, spend and payables", [
        ("best-accounting-software", "Accounting Software", "Bookkeeping, invoicing and reporting", True),
        ("best-expense-management-software", "Expense Management", "Cards, receipts and reimbursements", True),
        ("best-accounts-payable-software", "Accounts Payable Automation", "Bill capture, approvals and payments", False),
        ("best-accounts-receivable-software", "Accounts Receivable Software", "Invoicing, collections and cash application", False),
        ("best-subscription-billing-software", "Subscription Billing Software", "Recurring billing and revenue", True),
        ("best-fpa-software", "FP&A Software", "Budgeting, planning and forecasting", False),
        ("best-procurement-software", "Procurement Software", "Purchase requests, approvals and vendors", False),
        ("best-sales-tax-software", "Sales Tax Software", "Tax calculation, filing and compliance", False)]),
    ("IT & security", "Devices, access and incidents", [
        ("best-password-managers-for-business", "Password Managers", "Shared vaults, SSO and access policies", True),
        ("best-mdm-software", "MDM Software", "Device enrollment, policies and remote wipe", True),
        ("best-incident-management-software", "Incident Management", "On-call, alerting and postmortems", True),
        ("best-itsm-software", "ITSM Software", "Service desk, assets and change", True),
        ("best-bot-management-software", "Bot Management", "Bot, scraper and AI crawler protection", True),
        ("best-identity-and-access-management-software", "Identity and Access Management", "SSO, MFA and provisioning", False),
        ("best-endpoint-protection-software", "Endpoint Protection", "Antivirus, EDR and device security", False),
        ("best-business-vpn", "Business VPNs", "Secure remote network access", False),
        ("best-backup-software", "Backup Software", "Cloud, SaaS and device backups", False),
        ("best-remote-access-software", "Remote Access Software", "Remote support and desktop access", False),
        ("best-siem-tools", "SIEM Tools", "Log analysis and threat detection", False)]),
    ("Engineering & DevOps", "Build, ship and monitor software", [
        ("best-issue-tracking-software", "Issue Tracking Software", "Bugs, sprints and backlogs", True),
        ("best-ci-cd-tools", "CI/CD Tools", "Build, test and deploy pipelines", True),
        ("best-application-performance-monitoring-tools", "APM Tools", "Traces, metrics and alerts", False),
        ("best-log-management-tools", "Log Management Tools", "Search, retention and alerting", False),
        ("best-api-management-tools", "API Management Tools", "Gateways, keys and analytics", False),
        ("best-software-testing-tools", "Software Testing Tools", "Automated and manual testing", False),
        ("best-code-review-tools", "Code Review Tools", "Pull requests and code quality", False),
        ("best-feature-flag-tools", "Feature Flag Tools", "Rollouts, toggles and experiments", False)]),
    ("Data & analytics", "Reporting, pipelines and insight", [
        ("best-business-intelligence-tools", "Business Intelligence Tools", "Dashboards and self-serve reporting", True),
        ("best-product-analytics-tools", "Product Analytics Tools", "Funnels, retention and events", True),
        ("best-web-analytics-tools", "Web Analytics Tools", "Traffic, conversions and attribution", False),
        ("best-etl-tools", "ETL Tools", "Data pipelines and syncs", False),
        ("best-data-warehouse-software", "Data Warehouses", "Storage and SQL at scale", False),
        ("best-customer-data-platforms", "Customer Data Platforms", "Unified customer profiles", False)]),
    ("Collaboration", "Meetings, chat and documents", [
        ("best-video-conferencing-software", "Video Conferencing Software", "Meetings, recordings and webinars", True),
        ("best-team-chat-apps", "Team Chat Apps", "Channels, DMs and huddles", True),
        ("best-online-whiteboards", "Online Whiteboards", "Brainstorms, diagrams and workshops", False),
        ("best-document-management-software", "Document Management Software", "Storage, versions and permissions", False),
        ("best-e-signature-software", "E-Signature Software", "Send, sign and track agreements", True),
        ("best-file-sharing-software", "File Sharing Software", "Secure sharing and sync", False)]),
    ("Legal & compliance", "Contracts, risk and privacy", [
        ("best-contract-management-software", "Contract Management Software", "Drafting, approvals and renewals", True),
        ("best-compliance-management-software", "Compliance Management Software", "SOC 2, ISO 27001 and audits", False),
        ("best-privacy-management-software", "Privacy Management Software", "Consent, DSARs and data mapping", False),
        ("best-policy-management-software", "Policy Management Software", "Policies, attestations and versions", False)]),
]
CATS = [c for _, _, cs in DEPTS for c in cs]
DEPT_SLUG = {"Sales": "sales-software", "Marketing": "marketing-software", "Projects & operations": "project-operations-software",
             "Customer support": "customer-support-software", "HR & people": "hr-software", "Finance": "finance-software",
             "IT & security": "it-security-software", "Engineering & DevOps": "engineering-software",
             "Data & analytics": "data-analytics-software", "Collaboration": "collaboration-software",
             "Legal & compliance": "legal-compliance-software"}
DEPT_OF = {c[0]: (d, DEPT_SLUG[d]) for d, _, cs in DEPTS for c in cs}


def dept_live(name):
    return any(c[3] for d, _, cs in DEPTS if d == name for c in cs)


def dept_crumb(cat_slug):
    d, hub = DEPT_OF[cat_slug]
    return f'<a href="/{hub}/">{d}</a>' if dept_live(d) else '<a href="/best-tools/">Categories</a>'


def dept_crumb_ld(cat_slug):
    d, hub = DEPT_OF[cat_slug]
    return (f"/{hub}/", d) if dept_live(d) else ("/best-tools/", "Categories")


def stack_grid(limit=None):
    """Category tiles grouped by department (full) or a department overview (limit set, used on home)."""
    if limit:
        tiles = []
        for name, sub, cs in DEPTS:
            live = sum(1 for c in cs if c[3])
            ordered = [c for c in cs if c[3]] + [c for c in cs if not c[3]]
            items = "".join((f'<li><a href="/tools/{sl}/">{n}</a></li>' if lv else f'<li class="soon">{n}</li>') for sl, n, _, lv in ordered[:6])
            if len(ordered) > 6:
                items += f'<li class="more"><a href="/best-tools/">+{len(ordered) - 6} more</a></li>'
            state = f'<span class="status is-live">{live} reviewed</span>' if live else '<span class="status is-bench">In research</span>'
            tiles.append(f'<div class="tile dept">{state}<span class="t">' + (f'<a href="/{DEPT_SLUG[name]}/">{name}</a>' if live else name) + f'</span><span class="s">{sub}</span><ul>{items}</ul></div>')
        tiles.append('<a class="tile-cta" href="/contact/"><span class="t">Missing a category?</span><span class="s">Tell us what your team is buying and we\'ll add it to the research queue.</span></a>')
        return '<div class="stack-grid">' + "".join(tiles) + "</div>"
    out = []
    for name, sub, cs in DEPTS:
        tiles = []
        for slug, n, sb, live in cs:
            if live:
                tiles.append(f'<a href="/tools/{slug}/"><span class="status is-live">Reviewed</span><span class="t">{n}</span><span class="s">{sb}</span></a>')
            else:
                tiles.append(f'<div class="tile"><span class="status is-bench">In research</span><span class="t">{n}</span><span class="s">{sb}</span></div>')
        out.append((f'<h2 class="dept-h"><a href="/{DEPT_SLUG[name]}/">{name}</a></h2>' if any(c[3] for c in cs) else f'<h2 class="dept-h">{name}</h2>') + f'<div class="stack-grid">{"".join(tiles)}</div>')
    return "".join(out)


# ---------- HOME
page("/", "Vettlo: Business Software Reviews and Comparisons",
     "Reviews of business software, from CRM and accounting to payroll, help desk and security, scored on published criteria with verified prices.",
     f"""
<section class="hero hero-home"><div class="wrap">
<div>
<h1>Find the right software for your team.</h1>
<p class="lede">Shortlists, reviews and head-to-head comparisons of the software companies run on. Every score uses published criteria and every price is checked on the vendor's own page.</p>
<!--HOMESEARCH-->
</div>
<!--SCOREBOARD-->
</div></section>

<section class="section picks-band"><div class="wrap">
<div class="section-head"><div><h2>Top-rated in popular categories</h2>
<p>The three highest-scoring tools in the categories readers compare most, with entry prices checked at the source.</p></div>
<a class="btn ghost small" href="/best-tools/">All categories</a></div>
<!--HOMETOP-->
</div></section>

<section class="section band"><div class="wrap">
<div class="section-head"><div><h2>Popular comparisons</h2>
<p>Two tools side by side: real costs at your team size, plan limits and which one fits which kind of team.</p></div>
<a class="btn ghost small" href="/reviews/#comparison">All comparisons</a></div>
<!--HOMECOMPARE-->
</div></section>

<!--HOMETRUST-->
<!--HOMEGUIDES-->

{newsletter()}
""", cur="/", jsonld=[ORG, {"@context": "https://schema.org", "@type": "WebSite", "name": "Vettlo", "url": DOMAIN}])

# ---------- TOOLS HUB
page("/best-tools/", "Best Business Software by Category (2026) | Vettlo",
     "Every software category Vettlo reviews, grouped by the team that buys it: sales, marketing, projects, support, HR, finance, IT, engineering and data.",
     f"""<!--CATSPAGE-->
{newsletter()}""", cur="/best-tools/")



# ---------- CRM REVIEW (flagship template)
CRM_CARD_LINKS = {
    "hubspot": [("/compare/hubspot-vs-pipedrive/", "HubSpot vs Pipedrive"), ("/compare/salesforce-vs-hubspot/", "Salesforce vs HubSpot"), ("/tools/best-hubspot-alternatives/", "HubSpot alternatives")],
    "pipedrive": [("/compare/hubspot-vs-pipedrive/", "HubSpot vs Pipedrive"), ("/tools/best-pipedrive-alternatives/", "Pipedrive alternatives")],
    "salesforce": [("/compare/salesforce-vs-hubspot/", "Salesforce vs HubSpot")],
}
TOOLS = [
    dict(id="hubspot", name="HubSpot Sales Hub", bf="Best for teams that want marketing and sales on one database",
         what="HubSpot's CRM pairs a free contact and deal database with paid Sales Hub tiers that add sequences, forecasting and custom reporting.",
         who="Inbound-led teams of roughly 5 to 100 reps who already use, or plan to use, HubSpot for marketing.",
         why="It removes the hand-off gap between marketing and sales: lifecycle stages, attribution and deal records live in the same objects, so RevOps does not maintain a sync.",
         pros=["Shared database with marketing removes most sync work", "Free CRM tier makes a low-risk start", "Large integration marketplace"],
         cons=["Costs rise steeply between tiers and with seat count", "Advanced reporting and custom objects sit in upper tiers"],
         notavoid="Teams with complex territory rules or heavy CPQ needs may outgrow the mid tiers."),
    dict(id="pipedrive", name="Pipedrive", bf="Best for small, pipeline-first sales teams",
         what="Pipedrive is a deal-centric CRM built around a visual pipeline, activity reminders and simple automation.",
         who="Founder-led and SMB sales teams that want reps working the pipeline within a day, without an admin.",
         why="The pipeline view and activity prompts push reps toward the next step on every deal, which is where small teams lose the most revenue.",
         pros=["Fast to set up and easy for reps to adopt", "Clear visual pipeline with activity prompts", "Marketplace covers common add-ons"],
         cons=["Reporting is lighter than enterprise CRMs", "Marketing features are add-ons rather than core"],
         notavoid="Not a fit if you need deep account hierarchies or complex permissions."),
    dict(id="salesforce", name="Salesforce Sales Cloud", bf="Best for enterprises with complex sales processes",
         what="Sales Cloud is the most customizable CRM on this list, with a deep ecosystem of apps, consultants and admins.",
         who="Mid-market and enterprise organizations with multiple sales motions, territories and a dedicated admin team.",
         why="When the process is complex, configurability matters more than out-of-the-box simplicity, and nothing on this list matches its depth.",
         pros=["Highly configurable objects, rules and permissions", "Largest app and partner ecosystem", "Scales to very large orgs"],
         cons=["Needs admin resources to configure and maintain", "Total cost goes well beyond the license"],
         notavoid="Overkill for teams under about 20 reps without an admin."),
    dict(id="zoho", name="Zoho CRM", bf="Best for budget-conscious teams that want depth",
         what="Zoho CRM offers workflow automation, territory management and analytics at lower price points, inside the wider Zoho suite.",
         who="SMB and mid-market teams that need more customization than entry-level CRMs but have a tight budget.",
         why="It covers features usually reserved for upper tiers elsewhere, which makes it a strong value pick if your team can handle a denser interface.",
         pros=["Broad feature set for the price", "Fits well with other Zoho apps", "Customizable modules and workflows"],
         cons=["Interface feels dense to new users", "Third-party integrations are thinner than HubSpot or Salesforce"],
         notavoid="Teams that prize a minimal interface may struggle with adoption."),
    dict(id="close", name="Close", bf="Best for high-volume inside sales and calling",
         what="Close is a CRM with built-in calling, SMS and email sequences, built for inside sales teams that live on the phone.",
         who="Inside sales and SDR-heavy teams that make a high volume of calls and want communication inside the CRM.",
         why="Calling, recording and sequencing sit inside the CRM itself, so reps do not toggle between a dialer and a database.",
         pros=["Native calling and SMS inside the CRM", "Built-in email sequences", "Quick for reps to work through call lists"],
         cons=["Less suited to field sales or complex account management", "Smaller app ecosystem"],
         notavoid="Enterprise teams with long, multi-threaded deals may find it limiting."),
    dict(id="attio", name="Attio", bf="Best for startups that want a flexible data model",
         what="Attio is a newer CRM with a flexible, spreadsheet-like data model that syncs email and calendar data to build records automatically.",
         who="Startups and product-led teams that want to model their own objects without hiring an admin.",
         why="Its flexible objects let a small team shape the CRM around a non-standard motion, such as partnerships or product-led sales.",
         pros=["Flexible objects and views without an admin", "Automatic enrichment from email and calendar", "Modern, fast interface"],
         cons=["Younger product with a smaller ecosystem", "Fewer mature sales-specific features than incumbents"],
         notavoid="Teams that need established forecasting and CPQ should look at incumbents first."),
    dict(id="freshsales", name="Freshsales", bf="Best for teams that want built-in AI scoring on a budget",
         what="Freshsales, from Freshworks, combines contact management, deal pipelines, built-in phone and AI-assisted lead scoring.",
         who="SMB teams that want calling, email and lead scoring in one product without stitching tools together.",
         why="It bundles phone, email and lead scoring that competitors often sell separately, which keeps the stack small.",
         pros=["Built-in phone and email", "AI-assisted lead and deal scoring", "Pairs with Freshdesk for support teams"],
         cons=["Customization is narrower than Salesforce or Zoho", "Reporting depth varies by tier"],
         notavoid="Not ideal if your process needs heavy custom objects."),
    dict(id="folk", name="folk", bf="Best for relationship-led teams and founders",
         what="folk is a lightweight CRM for managing relationships and outreach, with contact enrichment and simple pipelines.",
         who="Founders, agencies and partnership teams that manage relationships more than high-volume pipelines.",
         why="It keeps the overhead near zero, which matters for teams where nobody's full-time job is CRM hygiene.",
         pros=["Very low setup and maintenance overhead", "Easy contact import and enrichment", "Simple outreach from the CRM"],
         cons=["Not built for large sales teams", "Limited forecasting and reporting"],
         notavoid="Teams above about 10 quota-carrying reps will likely outgrow it."),
]

PRICING = {
    "hubspot":    dict(price="$7/seat/mo", note="Starter, billed annually ($20 monthly)", trial="Free plan (up to 2 users)", short="Free plan for 2 users"),
    "pipedrive":  dict(price="$14/seat/mo", note="Lite, billed annually", trial="14-day free trial", short="14-day trial"),
    "salesforce": dict(price="$25/user/mo", note="Starter Suite, monthly or annual", trial="Free Suite + free trial", short="Free Suite + trial"),
    "zoho":       dict(price="$14/user/mo", note="Standard, billed annually ($20 monthly)", trial="Free for 3 users; 15-day trial", short="Free for 3 users"),
    "close":      dict(price="$35/user/mo", note="Essentials, billed annually ($9 Solo plan for 1 user)", trial="14-day free trial", short="14-day trial"),
    "attio":      dict(price="$40/mo", note="Plus, per workspace with 1 user, billed annually ($50 monthly); extra users $35 each ($44 monthly)", trial="Free plan (3 seats); 14-day Pro trial", short="Free plan for 3 seats"),
    "freshsales": dict(price="$9/user/mo", note="Growth, billed annually", trial="14-day free trial", short="14-day trial"),
    "folk":       dict(price="$24/user/mo", note="Standard, billed annually ($30 monthly)", trial="14-day free trial", short="14-day trial"),
}
PRICES_CHECKED = "Nov 28, 2026"

G2 = {
    "hubspot":    ("4.4", "14,467", "https://www.g2.com/products/hubspot-sales-hub/reviews"),
    "pipedrive":  ("4.3", "5,133",  "https://www.g2.com/products/pipedrive/reviews"),
    "salesforce": ("4.4", "27,731", "https://www.g2.com/products/agentforce-sales-formerly-salesforce-sales-cloud/reviews"),
    "zoho":       ("4.1", "2,966",  "https://www.g2.com/products/zoho-crm/reviews"),
    "close":      ("4.7", "2,172",  "https://www.g2.com/products/close/reviews"),
    "attio":      ("4.3", "599",    "https://www.g2.com/products/attio/reviews"),
    "freshsales": ("4.5", "1,243",  "https://www.g2.com/products/freshsales/reviews"),
    "folk":       ("4.5", "347",    "https://www.g2.com/products/folk-folk/reviews"),
}


URLS = {'hubspot': 'https://www.hubspot.com/products/sales', 'pipedrive': 'https://www.pipedrive.com/', 'salesforce': 'https://www.salesforce.com/sales/', 'zoho': 'https://www.zoho.com/crm/', 'close': 'https://www.close.com/', 'attio': 'https://attio.com/', 'freshsales': 'https://www.freshworks.com/crm/sales/', 'folk': 'https://www.folk.app/'}

CRITERIA = [("Pipeline & deal management", 25), ("Automation & workflows", 20), ("Reporting & forecasting", 20),
            ("Integrations & data quality", 15), ("Usability & rep adoption", 10), ("Price & value", 10)]

SCORES = {  # 0-5 per criterion, same order as CRITERIA. Oct 2, 2026.
    "salesforce": [5, 5, 5, 5, 3, 2.5],
    "hubspot":    [4.5, 4.5, 4.5, 5, 4.5, 3],
    "pipedrive":  [4.5, 3.5, 3.5, 4, 5, 4.5],
    "zoho":       [4, 4, 4, 3.5, 3, 5],
    "freshsales": [4, 3.5, 3.5, 3.5, 4, 4.5],
    "close":      [4, 4, 3.5, 3, 4.5, 3.5],
    "attio":      [4, 3.5, 3, 3.5, 4.5, 4],
    "folk":       [3, 2.5, 2, 3, 5, 4],
}
THRESHOLD = 70


def score(tid):
    return round(sum(w * r for (_, w), r in zip(CRITERIA, SCORES[tid])) / 5)


CONSIDERED = list(TOOLS)
EXCLUDED = [t for t in TOOLS if score(t["id"]) < THRESHOLD]
TOOLS = sorted([t for t in TOOLS if score(t["id"]) >= THRESHOLD], key=lambda t: -score(t["id"]))

FAQS = [
    ("What is the best CRM for a small sales team?", "For teams under about 10 reps, ease of adoption usually matters more than feature depth. Pipedrive and HubSpot's entry tiers are the most common starting points; Attio suits founder-led teams that want a flexible setup, and folk is a lighter option for relationship-led work. See our guide to the best CRM for small businesses. Start a trial with your real pipeline before deciding."),
    ("How much does CRM software cost?", "Most CRMs price per seat per month, with free or entry tiers for small teams and steep jumps for automation, forecasting and custom objects. Budget for implementation, data migration and integrations too, which can exceed license cost at enterprise scale."),
    ("Should sales and marketing share one CRM?", "Sharing one database removes sync work and makes attribution easier. It matters most for inbound-led motions. Outbound-heavy teams with separate marketing tools can run well with a sales-first CRM and a clean integration."),
    ("How long does a CRM migration take?", "Small teams can move in days. Mid-market migrations with custom fields, historical activity and integrations commonly take several weeks. Plan field mapping and deduplication before the cutover."),
    ("How does Vettlo choose which CRMs to include?", "We start from a long list of CRMs used by sales teams, score each against the six weighted criteria on this page, and include tools that clear our threshold. Vendors cannot pay for a score. Partner compensation may affect which products we include and where they appear."),
]


def breakdown(tid):
    return "".join(f'<div class="crit"><span class="nm">{n} <span class="muted small">({w}%)</span></span><span class="w">{r:g}/5</span><span class="bar"><i style="width:{r*20}%"></i></span></div>'
                   for (n, w), r in zip(CRITERIA, SCORES[tid]))


def also_considered():
    if not EXCLUDED:
        return ""
    items = "".join(f'<li><b>{t["name"]}</b> scored {score(t["id"])}/100. {t["what"]} It\'s a good fit for {t["who"][0].lower() + t["who"][1:]} It fell short of our {THRESHOLD}-point bar mainly on reporting and forecasting, which matter for most sales teams.</li>' for t in EXCLUDED)
    return f'<section id="also"><h2>Also considered</h2><ul class="prose">{items}</ul></section>'


def crm_page():
    short = "".join(f'<li><span class="rank">{i}</span><span><a class="nm" href="#{t["id"]}">{t["name"]}</a><br><span class="bf">{t["bf"]}</span></span><span class="sc">{score(t["id"])}<small>/100</small></span><a class="btn ghost small" href="#{t["id"]}">Review</a></li>'
                    for i, t in enumerate(TOOLS, 1))
    rows = "".join(f'<tr><td class="num">{i}</td><td><a href="#{t["id"]}"><b>{t["name"]}</b></a></td><td>{t["bf"].replace("Best for ", "")[:1].upper() + t["bf"].replace("Best for ", "")[1:]}</td>'
                   f'<td>{PRICING[t["id"]]["short"]}</td><td class="num">From {PRICING[t["id"]]["price"]}</td><td class="num">{G2[t["id"]][0]}/5</td><td class="num"><b>{score(t["id"])}</b>/100</td></tr>'
                   for i, t in enumerate(TOOLS, 1))
    cards = []
    for i, t in enumerate(TOOLS, 1):
        pros = "".join(f"<li>{p}</li>" for p in t["pros"])
        cons = "".join(f"<li>{c}</li>" for c in t["cons"])
        cards.append(f"""<article class="tool" id="{t['id']}">
<div class="tool-head"><span class="num">{i}</span><div><h3>{t['name']}</h3><div class="bestfor">{t['bf']}</div></div>
<a class="btn small" href="{URLS[t['id']]}" target="_blank" rel="sponsored nofollow noopener">Visit website ↗</a></div>
<div class="spec"><div><span class="label">Starting price</span><b>From {PRICING[t['id']]['price']}</b><span class="small muted">{PRICING[t['id']]['note']}</span></div><div><span class="label">Free trial / plan</span><b>{PRICING[t['id']]['trial']}</b></div><div><span class="label">Vettlo score</span><b>{score(t['id'])}/100</b></div><div><span class="label">G2 user rating</span><b>{G2[t['id']][0]}/5</b><a class="small" href="{G2[t['id']][2]}" target="_blank" rel="noopener">{G2[t['id']][1]} reviews</a></div></div>
<div class="tool-body">
<p>{t['what']}</p>
<div><h4>Who it's best for</h4><p>{t['who']}</p></div>
<div><h4>Why it made the shortlist</h4><p>{t['why']}</p></div>
<div class="pc"><div class="pros"><h4>Strengths</h4><ul>{pros}</ul></div><div class="cons"><h4>Watch-outs</h4><ul>{cons}</ul></div></div>
<p class="small muted"><b>Skip it if:</b> {t['notavoid']}</p>{('<p class="small">' + ' · '.join(f'<a href="{h}">{x} →</a>' for h, x in CRM_CARD_LINKS[t['id']]) + '</p>') if t['id'] in CRM_CARD_LINKS else ''}
<details class="breakdown"><summary>Score breakdown</summary><div class="criteria">{breakdown(t['id'])}</div></details>
</div>
</article>""")
    crit = "".join(f'<div class="crit"><span class="nm">{n}</span><span class="w">{w}%</span><span class="bar"><i style="width:{w*4}%"></i></span></div>' for n, w in CRITERIA)
    faq = "".join(f'<details class="faq"><summary>{q}</summary><p>{a}</p></details>' for q, a in FAQS)
    toc = "".join(f'<a href="#{a}">{b}</a>' for a, b in [("shortlist", "Shortlist"), ("compare", "Comparison table"), ("reviews", "Reviews"), ("what-is", "What it is"), ("criteria", "How we scored"), ("choose", "How to choose"), ("pricing", "Pricing"), ("faq", "FAQ")])

    body = f"""<div class="wrap">
<nav class="crumbs" aria-label="Breadcrumb"><a href="/">Home</a> / {dept_crumb("best-crm-software")} / CRM Software</nav>
<header class="article-head">
<span class="eyebrow">Shortlist · CRM software</span>
<h1>{len(TOOLS)} Best CRM Software for Sales Teams in {YEAR}</h1>
{byline("/tools/best-crm-software/", UPDATED, UPDATED)}
<p class="disclose">We may earn money when you click links on this page. Partner compensation may affect which products we include and where they appear. See <a href="/how-we-make-money/">how we make money</a> and our <a href="/methodology/">review methodology</a>.</p>
</header>
<div class="layout">
<div class="main-col">

{answer_box(f"<b>{TOOLS[0]['name']}</b> is our top pick among the {len(TOOLS)} CRMs we ranked, scoring {score(TOOLS[0]['id'])}/100. For smaller teams that want a free plan, HubSpot Sales Hub and Pipedrive are the strongest picks.", [(t["name"], score(t["id"]), t["bf"]) for t in TOOLS[:5]])}
<section class="prose"><p>A CRM is the system your reps will open more than any other tool, so a bad pick shows up as missing activity data, unreliable forecasts and reps keeping deals in spreadsheets. We built this shortlist for sales and RevOps leaders choosing a CRM for a team of 5 to 500 reps.</p>
<p>Each tool below was scored against six weighted criteria, listed in <a href="#criteria">How we scored</a>. For each one we say who it's for and, just as important, who should skip it.</p></section>

<section id="shortlist"><h2>The shortlist</h2><ol class="shortlist">{short}</ol></section>

<aside class="trust" aria-label="Why trust this review">
<span class="label">Why trust this review</span>
<div class="facts"><div><b>{len(CONSIDERED)} CRMs</b><span class="small muted">scored</span></div><div><b>6</b><span class="small muted">weighted criteria</span></div><div><b>{len(TOOLS)}</b><span class="small muted">ranked</span></div><div><b>90 days</b><span class="small muted">re-check cycle</span></div></div>
<p class="small muted">Prices and plans checked against each vendor's pricing page on {hdate(page_dates('/tools/best-crm-software/', UPDATED, UPDATED)[1])}. Vendors cannot pay for a score.</p>
</aside>

<section id="compare"><h2>CRM comparison at a glance</h2>
<div class="table-wrap"><table><thead><tr><th>#</th><th>Tool</th><th>Best for</th><th>Free plan / trial</th><th>Starting price</th><th>G2 rating</th><th>Score</th></tr></thead><tbody>{rows}</tbody></table></div></section>


<section id="reviews"><h2>The reviews</h2>{"".join(cards)}</section>

{also_considered()}

<!--EXPLAIN:best-crm-software:what-->
<section id="criteria"><h2>How we scored CRM software</h2>
<p class="prose">Each tool gets a 0 to 5 rating on every criterion. We weight the ratings below, convert the total to a percentage, and only include tools that score 70 or higher out of 100. Open any tool's <b>Score breakdown</b> to see its six ratings. Full process on our <a href="/methodology/">methodology page</a>.</p>
<div class="criteria">{crit}</div></section>

<section id="choose" class="prose"><h2>How to choose a CRM</h2>
<ul>
<li><b>Map your motion first.</b> Inbound, outbound, partner-led and product-led sales need different objects and automation. Write down the stages a deal passes through before you open a trial.</li>
<li><b>Count every seat that will touch it.</b> Managers, SDRs, CS and finance often need access. Per-seat pricing changes fast when you include them.</li>
<li><b>Test your three hardest workflows.</b> Lead routing, multi-contact deals and forecast roll-ups expose limits quickly. Run them with your own data during the trial.</li>
<li><b>Check the data exit.</b> Confirm you can export activity history and custom fields, not only contacts.</li>
<li><b>Price the whole first year.</b> Add implementation, migration, integrations and admin time to the license.</li>
</ul></section>

<section id="pricing"><h2>What CRM software costs</h2>
<div class="table-wrap"><table><thead><tr><th>Plan type</th><th>Typical price</th><th>What you usually get</th><th>Best for</th></tr></thead><tbody>
<tr><td>Free</td><td class="num">$0</td><td>Contacts, deals, basic pipeline, limited users or features</td><td>Founders and very small teams</td></tr>
<tr><td>Entry</td><td class="num">$7–25 /seat/mo</td><td>Pipelines, email sync, basic automation</td><td>SMB teams under 10 reps</td></tr>
<tr><td>Growth</td><td class="num">$35–100 /seat/mo</td><td>Sequences, forecasting, custom reports</td><td>Scaling teams with RevOps</td></tr>
<tr><td>Enterprise</td><td class="num">$59–195+ /seat/mo</td><td>Custom objects, territories, advanced permissions</td><td>Complex, multi-team orgs</td></tr>
</tbody></table></div>
<p class="small muted">Ratings in the table and cards are G2 averages as of {PRICES_CHECKED}. Ranges are list prices for the CRMs on this page, billed annually, in USD, as published on each vendor's pricing page on {PRICES_CHECKED}. Monthly billing usually costs 20–40% more. Some vendors add one-time onboarding fees on upper tiers; HubSpot, for example, charges $1,500 for Sales Hub Professional onboarding.</p></section>

<section id="faq"><h2>CRM software FAQ</h2><div>{faq}</div></section>

<section class="author-box"><div class="avatar team-mark">{LOGO}</div><div><b>Vettlo Editorial Team</b><p class="small muted">This review was researched and written by the Vettlo editorial team using the process on our <a href="/methodology/">methodology page</a>.</p><p class="small"><a href="/team/">About the editorial team</a></p></div></section>
</div>
<nav class="toc" aria-label="On this page"><span class="label">On this page</span>{toc}</nav>
</div></div>
{newsletter()}"""

    ld = [
        {"@context": "https://schema.org", "@type": "Article", "headline": f"{len(TOOLS)} Best CRM Software for Sales Teams in {YEAR}",
         "datePublished": "2026-10-02", "dateModified": page_dates("/tools/best-crm-software/", UPDATED, UPDATED)[0], "author": {"@type": "Organization", "name": "Vettlo Editorial Team", "url": DOMAIN + "/team/"},
         "publisher": {"@type": "Organization", "name": "Vettlo", "url": DOMAIN},
         "mainEntityOfPage": DOMAIN + "/tools/best-crm-software/"},
        {"@context": "https://schema.org", "@type": "ItemList", "name": "Best CRM software",
         "itemListElement": [{"@type": "ListItem", "position": i, "name": t["name"], "url": f"{DOMAIN}/tools/best-crm-software/#{t['id']}"} for i, t in enumerate(TOOLS, 1)]},
        {"@context": "https://schema.org", "@type": "FAQPage",
         "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQS]},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": DOMAIN + "/"},
            {"@type": "ListItem", "position": 2, "name": "Sales", "item": DOMAIN + "/sales-software/"},
            {"@type": "ListItem", "position": 3, "name": "CRM Software", "item": DOMAIN + "/tools/best-crm-software/"}]},
    ]
    page("/tools/best-crm-software/", f"{len(TOOLS)} Best CRM Software for Sales Teams ({YEAR}) | Vettlo",
         "We compared CRMs for sales teams of 5 to 500 reps on six weighted criteria. See who each CRM is for, who should skip it, and what it costs.",
         body, cur="/best-tools/", jsonld=ld, ptype="article")


crm_page()

# ---------- ALTERNATIVES PAGES
TOOL_BY_ID = {t["id"]: t for t in CONSIDERED}
SHORT = {"hubspot": "HubSpot", "pipedrive": "Pipedrive", "salesforce": "Salesforce", "zoho": "Zoho CRM",
         "close": "Close", "attio": "Attio", "freshsales": "Freshsales", "folk": "folk"}
ENTRY_PRICE = {"hubspot": 7, "pipedrive": 14, "salesforce": 25, "zoho": 14, "close": 35, "attio": 35, "freshsales": 9}
# Entry plans priced per workspace with 1 user included, plus a price per extra user (annual, monthly). Attio pricing page, Nov 28, 2026.
WORKSPACE = {"attio": dict(base=40, extra=35, base_mo=50, extra_mo=44)}


def cost10(tid, monthly=False):
    """Year-one list cost for 10 users on the entry plan."""
    w = WORKSPACE.get(tid)
    if w:
        return (w["base_mo"] + 9 * w["extra_mo"]) * 12 if monthly else (w["base"] + 9 * w["extra"]) * 12
    return ENTRY_PRICE[tid] * 120


def alt_page(target, slug, lede, reasons, picks, faqs, related):
    tname = SHORT[target]
    tfull = TOOL_BY_ID[target]["name"]
    url = f"/tools/{slug}/"
    n = len(picks)
    short = "".join(f'<li><span class="rank">{i}</span><span><a class="nm" href="#{tid}">{TOOL_BY_ID[tid]["name"]}</a><br><span class="bf">{fit}</span></span><span class="sc">{score(tid)}<small>/100</small></span><a class="btn ghost small" href="#{tid}">Details</a></li>'
                    for i, (tid, fit, _, _) in enumerate(picks, 1))
    rows = "".join(f'<tr><td><a href="#{tid}"><b>{TOOL_BY_ID[tid]["name"]}</b></a></td><td>{fit}</td><td class="num">From {PRICING[tid]["price"]}</td><td>{PRICING[tid]["short"]}</td><td class="num">${cost10(tid):,}</td><td class="num"><b>{score(tid)}</b>/100</td></tr>'
                   for tid, fit, _, _ in picks)
    rows = (f'<tr class="ref"><td><b>{tfull}</b> <span class="small muted">(for reference)</span></td><td>{TOOL_BY_ID[target]["bf"].replace("Best for ", "").capitalize()}</td><td class="num">From {PRICING[target]["price"]}</td><td>{PRICING[target]["short"]}</td><td class="num">${cost10(target):,}</td><td class="num"><b>{score(target)}</b>/100</td></tr>' + rows)
    cards = []
    for i, (tid, fit, gain, lose) in enumerate(picks, 1):
        t = TOOL_BY_ID[tid]
        cards.append(f"""<article class="tool" id="{tid}">
<div class="tool-head"><span class="num">{i}</span><div><h3>{t['name']}</h3><div class="bestfor">{fit}</div></div>
<a class="btn small" href="{URLS[tid]}" target="_blank" rel="sponsored nofollow noopener">Visit website ↗</a></div>
<div class="spec"><div><span class="label">Starting price</span><b>From {PRICING[tid]['price']}</b><span class="small muted">{PRICING[tid]['note']}</span></div><div><span class="label">Free trial / plan</span><b>{PRICING[tid]['trial']}</b></div><div><span class="label">Vettlo score</span><b>{score(tid)}/100</b></div><div><span class="label">G2 user rating</span><b>{G2[tid][0]}/5</b><a class="small" href="{G2[tid][2]}" target="_blank" rel="noopener">{G2[tid][1]} reviews</a></div></div>
<div class="tool-body">
<p>{t['what']}</p>
<div class="pc"><div class="pros"><h4>What you gain over {tname}</h4><ul>{''.join(f'<li>{g}</li>' for g in gain)}</ul></div><div class="cons"><h4>What you give up</h4><ul>{''.join(f'<li>{l}</li>' for l in lose)}</ul></div></div>
<p class="small muted"><b>Skip it if:</b> {t['notavoid']}</p>
</div></article>""")
    reason_html = "".join(f"<li><b>{a}</b> {b}</li>" for a, b in reasons)
    faq_html = "".join(f'<details class="faq"><summary>{q}</summary><p>{a}</p></details>' for q, a in faqs)
    rel_html = "".join(f'<li><a href="{h}">{x}</a></li>' for h, x in related)
    title = f"{n} Best {tname} Alternatives for Sales Teams ({YEAR}) | Vettlo"
    h1 = f"{n} Best {tname} Alternatives for Sales Teams in {YEAR}"
    body = f"""<div class="wrap">
<nav class="crumbs" aria-label="Breadcrumb"><a href="/">Home</a> / {dept_crumb("best-crm-software")} / <a href="/tools/best-crm-software/">CRM Software</a> / {tname} alternatives</nav>
<header class="article-head">
<span class="eyebrow">Alternatives · CRM software</span>
<h1>{h1}</h1>
{byline(url, ALT_DATE, "2026-10-02")}
<p class="disclose">We may earn money when you click links on this page. Partner compensation may affect which products we include and where they appear. See <a href="/how-we-make-money/">how we make money</a>.</p>
</header>
<div class="layout"><div class="main-col">
{answer_box(f"The best {tname} alternative for most teams is <b>{TOOL_BY_ID[picks[0][0]]['name']}</b>: {_bf(picks[0][1])}.", [(TOOL_BY_ID[t]["name"], score(t), f) for t, f, _, _ in picks[:5]])}
<section class="prose"><p>{lede}</p></section>
<section class="prose" id="why"><h2>Why teams look for {tname} alternatives</h2><ul>{reason_html}</ul></section>
<section id="shortlist"><h2>The shortlist</h2><ol class="shortlist">{short}</ol></section>
<section id="compare"><h2>{tname} alternatives compared</h2>
<div class="table-wrap"><table><thead><tr><th>Tool</th><th>Why pick it</th><th>Starting price</th><th>Free plan / trial</th><th>10 seats, year one*</th><th>Vettlo score</th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="small muted">*Entry plan list price × 10 seats × 12 months, billed annually, from each vendor's pricing page on {PRICES_CHECKED}. Attio: $40 workspace + 9 × $35. Entry plans differ in features; see each tool below. Scores use the same six weighted criteria as our <a href="/tools/best-crm-software/">CRM rankings</a>.</p></section>
<section id="reviews"><h2>The alternatives</h2>{''.join(cards)}</section>
<section class="prose" id="how"><h2>How we picked these alternatives</h2><p>Every tool here is from our <a href="/tools/best-crm-software/">CRM shortlist</a> and cleared our 70-point bar. We ordered them by how well each one solves the most common reasons teams leave {tname}, not only by overall score. See our <a href="/methodology/">methodology</a>.</p></section>
<section id="faq"><h2>{tname} alternatives FAQ</h2><div>{faq_html}</div></section>
<section class="prose"><h2>Related</h2><ul>{rel_html}</ul></section>
<section class="author-box"><div class="avatar team-mark">{LOGO}</div><div><b>Vettlo Editorial Team</b><p class="small muted">Researched and written by the Vettlo editorial team using our <a href="/methodology/">methodology</a>.</p></div></section>
</div>
<nav class="toc" aria-label="On this page"><span class="label">On this page</span><a href="#why">Why switch</a><a href="#shortlist">Shortlist</a><a href="#compare">Comparison table</a><a href="#reviews">The alternatives</a><a href="#faq">FAQ</a></nav>
</div></div>
{newsletter()}"""
    ld = [
        {"@context": "https://schema.org", "@type": "Article", "headline": h1, "datePublished": ALT_DATE, "dateModified": page_dates(url, ALT_DATE, ALT_DATE)[0],
         "author": {"@type": "Organization", "name": "Vettlo Editorial Team", "url": DOMAIN + "/team/"},
         "publisher": {"@type": "Organization", "name": "Vettlo", "url": DOMAIN}, "mainEntityOfPage": DOMAIN + url},
        {"@context": "https://schema.org", "@type": "ItemList", "name": f"Best {tname} alternatives",
         "itemListElement": [{"@type": "ListItem", "position": i, "name": TOOL_BY_ID[tid]["name"], "url": f"{DOMAIN}{url}#{tid}"} for i, (tid, _, _, _) in enumerate(picks, 1)]},
        {"@context": "https://schema.org", "@type": "FAQPage",
         "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs]},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": DOMAIN + "/"},
            {"@type": "ListItem", "position": 2, "name": "Sales", "item": DOMAIN + "/sales-software/"},
            {"@type": "ListItem", "position": 3, "name": "CRM Software", "item": DOMAIN + "/tools/best-crm-software/"},
            {"@type": "ListItem", "position": 4, "name": f"{tname} alternatives", "item": DOMAIN + url}]},
    ]
    desc = f"The best {tname} alternatives for sales teams, compared on price, free plans, features and fit. What you gain and give up with each, plus year-one cost for 10 seats."
    page(url, title, desc, body, cur="/best-tools/", jsonld=ld, ptype="article")


ALT_DATE = "2026-10-14"
ALT_DATE_H = "Oct 14, 2026"

alt_page("pipedrive", "best-pipedrive-alternatives",
         "Pipedrive is one of the easiest CRMs for a small, pipeline-first sales team to adopt. Teams usually start looking elsewhere when they need marketing and sales on one database, deeper reporting across several teams, or calling built into the CRM. These are the alternatives we'd shortlist for each of those reasons.",
         [("You need marketing and sales on one database.", "Pipedrive's marketing features are add-ons rather than core, so inbound-led teams often end up syncing two systems."),
          ("Reporting needs outgrow the pipeline view.", "Pipedrive lists custom-data reports from its Premium plan, and multi-team forecasting is lighter than enterprise CRMs."),
          ("Your process gets complex.", "Deep account hierarchies, territories and granular permissions are where Pipedrive is weakest."),
          ("You want calling inside the CRM.", "Pipedrive's pricing page doesn't list built-in calling, so phone-heavy teams often add a separate dialer.")],
         [("hubspot", "Best if you want marketing and sales on one database",
           ["Marketing, lifecycle stages and attribution in the same records", "Free plan for up to 2 users", "Deeper custom reporting on Professional"],
           ["Sequences and forecasting are listed from Professional ($90/seat/mo + $1,500 onboarding), against Pipedrive Growth at $39", "More setup than Pipedrive"]),
          ("zoho", "Best for more depth on a similar budget",
           ["Territory management, workflow automation and analytics at entry-level prices", "Free edition for up to 3 users", "Fits the wider Zoho suite"],
           ["A denser interface that takes reps longer to learn", "Thinner third-party integrations than HubSpot or Salesforce"]),
          ("freshsales", "Best for built-in phone and lead scoring on a budget",
           ["Built-in phone and email", "AI-assisted lead and deal scoring", "Lowest entry price on this list at $9/user/mo"],
           ["Narrower customization than Salesforce or Zoho", "Reporting depth varies by tier"]),
          ("close", "Best for phone-heavy inside sales teams",
           ["Calling, SMS and email sequences inside the CRM", "Fast to work through call lists"],
           ["Workflows and the power dialer are listed from Close's Growth plan ($99/user/mo)", "Less suited to field sales or complex account management"]),
          ("salesforce", "Best when your process outgrows Pipedrive",
           ["The deepest customization of objects, rules and permissions", "The largest app and partner ecosystem", "Scales to very large organizations"],
           ["Needs admin resources to configure and maintain", "Total cost goes well beyond the license"]),
          ("attio", "Best for startups that want a flexible data model",
           ["Model your own objects, such as partners or investors, without an admin", "Records built automatically from email and calendar", "Free plan for up to 3 seats"],
           ["Younger product with a smaller ecosystem", "Fewer mature forecasting features than incumbents"])],
         [("What is the best free alternative to Pipedrive?", "Pipedrive has no free plan. HubSpot's free plan covers up to 2 users, Zoho CRM's free edition covers up to 3 users, and Attio's free plan covers up to 3 seats."),
          ("What is cheaper than Pipedrive?", "On entry list prices billed annually, Freshsales Growth ($9/user/mo) and HubSpot Sales Hub Starter ($7/seat/mo) start below Pipedrive Lite ($14). Zoho CRM Standard matches it at $14. Compare plan features too: entry plans differ in what they include."),
          ("Is HubSpot better than Pipedrive?", "HubSpot is better if your marketing runs on HubSpot or you need deep custom reporting. Pipedrive is better value if you need sequences, automation and forecast reports without HubSpot Professional pricing. See our full HubSpot vs Pipedrive comparison."),
          ("Which Pipedrive alternative is best for enterprise teams?", "Salesforce Sales Cloud, which scores highest in our CRM rankings for pipeline management, automation and reporting, though it needs admin resources and costs more in total.")],
         [("/compare/hubspot-vs-pipedrive/", "HubSpot vs Pipedrive"), ("/tools/best-hubspot-alternatives/", "Best HubSpot alternatives"), ("/tools/best-crm-software/", "Best CRM software for sales teams")])

alt_page("hubspot", "best-hubspot-alternatives",
         "HubSpot Sales Hub is a strong CRM, especially when marketing already runs on HubSpot. Teams usually look elsewhere when they need sales automation without the jump to Professional pricing, want something simpler for reps, or need a phone-first or enterprise-grade tool. These are the alternatives we'd shortlist.",
         [("The jump to Professional.", "HubSpot lists email sequences and forecasting on Sales Hub Professional at $90 per seat per month plus a $1,500 one-time onboarding fee, against $7 for Starter."),
          ("Costs that grow with seats.", "Per-seat pricing across tiers adds up quickly as a sales team grows."),
          ("More CRM than the team needs.", "Small pipeline-first teams sometimes find HubSpot's breadth slows reps down."),
          ("Very complex processes.", "Large organizations with territories and multi-team rules may need deeper customization.")],
         [("pipedrive", "Best for sales automation without Professional pricing",
           ["Sequences, workflow automation and forecast reports listed on the $39 Growth plan", "Fast for reps to adopt, no admin needed", "No onboarding fee listed"],
           ["No free plan (14-day trial instead)", "Marketing is an add-on, not a shared database"]),
          ("zoho", "Best for depth on a tight budget",
           ["Workflow automation, territories and analytics at lower prices", "Free edition for up to 3 users"],
           ["A denser interface", "Thinner third-party integrations"]),
          ("freshsales", "Best for an all-in-one sales CRM at a low price",
           ["Built-in phone, email and AI-assisted lead scoring", "Entry price of $9/user/mo billed annually", "14-day free trial"],
           ["Narrower customization", "Reporting depth varies by tier"]),
          ("salesforce", "Best for enterprises with complex processes",
           ["Deepest customization and largest ecosystem", "Scales to very large organizations"],
           ["Needs admin resources", "Total cost goes well beyond the license"]),
          ("close", "Best for phone-heavy inside sales teams",
           ["Calling, SMS and sequences built in", "Quick to work through call lists"],
           ["Workflows and the power dialer are listed from the $99 Growth plan", "Less suited to field sales"]),
          ("attio", "Best for startups that want a flexible data model",
           ["Flexible objects and views without an admin", "Free plan for up to 3 seats"],
           ["Younger product with a smaller ecosystem", "Fewer mature forecasting features"])],
         [("What is the best alternative to HubSpot Sales Hub?", "For most small and mid-sized sales teams, Pipedrive: it lists sequences, automation and forecast reports on its $39 Growth plan, while HubSpot lists sequences and forecasting from Professional at $90 per seat plus onboarding. Enterprises with complex processes should look at Salesforce."),
          ("Is there a free alternative to HubSpot?", "HubSpot itself has a free plan for up to 2 users. Zoho CRM's free edition covers up to 3 users and Attio's free plan covers up to 3 seats."),
          ("What is cheaper than HubSpot Sales Hub Professional?", "Pipedrive Growth ($39/seat/mo), Freshsales Pro ($39/user/mo) and Zoho CRM Professional are all listed well below HubSpot Professional's $90 per seat, and none lists an onboarding fee. Check that each plan covers the workflows you need."),
          ("Should I leave HubSpot if my marketing runs on it?", "Usually not. The shared database between marketing and sales is HubSpot's biggest advantage. Leaving means maintaining a sync between two systems.")],
         [("/compare/salesforce-vs-hubspot/", "Salesforce vs HubSpot"), ("/compare/hubspot-vs-pipedrive/", "HubSpot vs Pipedrive"), ("/tools/best-pipedrive-alternatives/", "Best Pipedrive alternatives"), ("/tools/best-crm-software/", "Best CRM software for sales teams")])

# ---------- BEST CRM FOR SMALL BUSINESS
SB_WEIGHTS = [20, 15, 10, 5, 25, 25]  # same order as CRITERIA
SB_DATE = "2026-10-14"
SB_DATE_H = "Oct 14, 2026"
ENTRY_PRICE["folk"] = 24


def sb_score(tid):
    return int(sum(w * r for w, r in zip(SB_WEIGHTS, SCORES[tid])) / 5 + 0.5)


SB_FIT = {
    "pipedrive": ("Best overall for small sales teams", "Reps can work the pipeline within a day, and sequences, automation and forecast reports arrive on the $39 Growth plan."),
    "hubspot": ("Best free CRM to start with", "The free plan covers up to 2 users, and you can grow into marketing and sales on one database later."),
    "zoho": ("Best for depth on a small budget", "Workflow automation, territories and analytics at entry-level prices, plus a free edition for up to 3 users."),
    "freshsales": ("Best low-cost all-in-one", "Phone, email and AI-assisted lead scoring in one product from $9 per user per month on annual billing."),
    "attio": ("Best for startups with a non-standard process", "Model partners, investors or a product-led funnel without an admin, with a free plan for up to 3 seats."),
    "close": ("Best for small phone-based sales teams", "Calling, SMS and email sequences inside the CRM; a $9 Solo plan covers a single user."),
    "salesforce": ("Best if you expect to scale fast", "Starter Suite from $25 per user per month gives you a path into the deepest CRM platform without migrating later."),
    "folk": ("Best for founders and relationship-led work", "Very little setup or upkeep, easy contact enrichment and simple outreach for teams where nobody owns the CRM full time."),
}
SB_ORDER = sorted([t for t in SB_FIT if sb_score(t) >= THRESHOLD], key=lambda t: (-sb_score(t), ENTRY_PRICE[t]))

SB_FAQS = [
    ("What is the best CRM for a small business?", f"For most small sales teams, Pipedrive: it scores highest in our small-business ranking ({sb_score('pipedrive')}/100) because reps adopt it quickly and it lists sequences, automation and forecast reports on its $39 Growth plan. If you need a free start, HubSpot's free plan covers up to 2 users."),
    ("What is the best free CRM for a small business?", "HubSpot's free plan covers up to 2 users, Zoho CRM's free edition covers up to 3 users, and Attio's free plan covers up to 3 seats. Pipedrive, Freshsales, Close and folk offer free trials instead of free plans."),
    ("How much should a small business spend on a CRM?", "Entry plans on our list run from $7 to $35 per user per month on annual billing, so a 5-person team pays roughly $420 to $2,160 in year one. Plans with sales automation usually cost $35 to $100 per user per month."),
    ("Does a small business need a CRM?", "Once more than one person is following up with leads or customers, a shared CRM stops deals from slipping through spreadsheets and inboxes. Many teams start on a free plan and move to paid when they need automation."),
    ("Is Salesforce good for small businesses?", "Salesforce Starter Suite is priced for small teams, and it suits companies that expect to grow quickly. Most small teams without an admin will find Pipedrive, HubSpot or Zoho faster to set up."),
]

SB_REVIEW = {t: f"/tools/{t if t != 'zoho' else 'zoho-crm'}-review/" for t in ("pipedrive", "zoho", "close", "attio", "freshsales")}
SB_REVIEW.update({"hubspot": "/tools/hubspot-sales-hub-review/", "salesforce": "/tools/salesforce-sales-cloud-review/"})
SB_REVIEW_TXT = {t: f"{TOOL_BY_ID[t]['name']} review" for t in SB_REVIEW}


def _sb_cost(t, users):
    """Year-one list cost of the entry plan, billed annually (Attio prices per workspace with 1 user, extra users cheaper)."""
    if t == "attio":
        return f"${(40 + 35 * (users - 1)) * 12:,}"
    return f"${ENTRY_PRICE[t] * users * 12:,}"


def sb_page():
    order = SB_ORDER
    short = "".join(f'<li><span class="rank">{i}</span><span><a class="nm" href="#{t}">{TOOL_BY_ID[t]["name"]}</a><br><span class="bf">{SB_FIT[t][0]}</span></span><span class="sc">{sb_score(t)}<small>/100</small></span><a class="btn ghost small" href="#{t}">Details</a></li>' for i, t in enumerate(order, 1))
    rows = "".join(f'<tr><td class="num">{i}</td><td><a href="#{t}"><b>{TOOL_BY_ID[t]["name"]}</b></a></td><td>{SB_FIT[t][0].replace("Best ", "")[:1].upper() + SB_FIT[t][0].replace("Best ", "")[1:]}</td><td class="num">From {PRICING[t]["price"]}</td><td>{PRICING[t]["short"]}</td><td class="num">{_sb_cost(t, 5)}</td><td class="num"><b>{sb_score(t)}</b>/100</td></tr>' for i, t in enumerate(order, 1))
    cards = []
    for i, t in enumerate(order, 1):
        tool = TOOL_BY_ID[t]
        pros = "".join(f"<li>{p}</li>" for p in tool["pros"])
        cons = "".join(f"<li>{c}</li>" for c in tool["cons"])
        cards.append(f"""<article class="tool" id="{t}">
<div class="tool-head"><span class="num">{i}</span><div><h3>{tool['name']}</h3><div class="bestfor">{SB_FIT[t][0]}</div></div>
<a class="btn small" href="{URLS[t]}" target="_blank" rel="sponsored nofollow noopener">Visit website ↗</a></div>
<div class="spec"><div><span class="label">Starting price</span><b>From {PRICING[t]['price']}</b><span class="small muted">{PRICING[t]['note']}</span></div><div><span class="label">Free trial / plan</span><b>{PRICING[t]['trial']}</b></div><div><span class="label">Small-business score</span><b>{sb_score(t)}/100</b></div><div><span class="label">G2 user rating</span><b>{G2[t][0]}/5</b><a class="small" href="{G2[t][2]}" target="_blank" rel="noopener">{G2[t][1]} reviews</a></div></div>
<div class="tool-body">
<p><b>Why it suits small businesses:</b> {SB_FIT[t][1]}</p>
<div class="table-wrap"><table><thead><tr><th>Entry plan, billed annually</th><th>Solo (1 user)</th><th>3 users</th><th>10 users</th></tr></thead><tbody><tr><td>Year-one list cost</td><td class="num">{_sb_cost(t, 1)}</td><td class="num">{_sb_cost(t, 3)}</td><td class="num">{_sb_cost(t, 10)}</td></tr></tbody></table></div>
<p class="small muted"><b>Free option:</b> {PRICING[t]['trial']}. Full scores, strengths and watch-outs are in our <a href="{SB_REVIEW.get(t, '/tools/best-crm-software/#' + t)}">{SB_REVIEW_TXT.get(t, 'main CRM ranking')}</a>.</p>
</div></article>""")
    wrows = "".join(f'<tr><td>{n}</td><td class="num">{w}%</td><td class="num">{sw}%</td></tr>' for (n, w), sw in zip(CRITERIA, SB_WEIGHTS))
    faq = "".join(f'<details class="faq"><summary>{q}</summary><p>{a}</p></details>' for q, a in SB_FAQS)
    n = len(order)
    h1 = f"{n} Best CRM Software for Small Businesses in {YEAR}"
    body = f"""<div class="wrap">
<nav class="crumbs" aria-label="Breadcrumb"><a href="/">Home</a> / {dept_crumb("best-crm-software")} / <a href="/tools/best-crm-software/">CRM Software</a> / Small business</nav>
<header class="article-head">
<span class="eyebrow">Shortlist · CRM for small business</span>
<h1>{h1}</h1>
{byline("/tools/best-crm-for-small-business/", SB_DATE, "2026-10-02")}
<p class="disclose">We may earn money when you click links on this page. Partner compensation may affect which products we include and where they appear. See <a href="/how-we-make-money/">how we make money</a>.</p>
</header>
<div class="layout"><div class="main-col">
{answer_box(f"<b>{TOOL_BY_ID[order[0]]['name']}</b> is the best CRM for most small businesses in our ranking, scoring {sb_score(order[0])}/100 on criteria weighted toward ease of use and price.", [(TOOL_BY_ID[t]["name"], sb_score(t), SB_FIT[t][0]) for t in order[:5]])}
<section class="prose"><p>A small business needs a CRM its team will actually use, at a price that makes sense for a handful of seats. This guide covers teams of roughly 1 to 20 people. We used the same ratings as our <a href="/tools/best-crm-software/">main CRM ranking</a>, but weighted ease of use and price more heavily, because those matter most when nobody on the team is a full-time CRM admin.</p></section>
<section id="shortlist"><h2>The shortlist</h2><ol class="shortlist">{short}</ol></section>
<section id="compare"><h2>Small-business CRMs compared</h2>
<div class="table-wrap"><table><thead><tr><th>#</th><th>Tool</th><th>Best for</th><th>Starting price</th><th>Free plan / trial</th><th>5 users, year one*</th><th>Score</th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="small muted">*Entry plan list price × 5 users × 12 months, billed annually (Attio: $40 workspace price with 1 user plus $35 per extra user), from each vendor's pricing page on {PRICES_CHECKED}. Entry plans differ in features; check each tool below.</p></section>
<section class="prose" id="free"><h2>Best free CRMs for small businesses</h2>
<ul><li><b>HubSpot:</b> free plan for up to 2 users, no credit card required.</li><li><b>Zoho CRM:</b> free edition for up to 3 users.</li><li><b>Attio:</b> free plan for up to 3 seats.</li></ul>
<p>Pipedrive, Freshsales, Close and folk offer 14-day free trials instead. Salesforce offers a Free Suite and a free trial.</p></section>
<section id="reviews"><h2>The reviews</h2>{''.join(cards)}</section>
<section id="weights"><h2>How we scored CRMs for small businesses</h2>
<p class="prose">Each tool keeps the same 0 to 5 ratings it has in our <a href="/tools/best-crm-software/">main CRM ranking</a>. For this guide we changed only the weights, then included every tool that scores 70 or higher. See our <a href="/methodology/">methodology</a>.</p>
<div class="table-wrap"><table><thead><tr><th>Criterion</th><th>Main ranking</th><th>Small business</th></tr></thead><tbody>{wrows}</tbody></table></div></section>
<section class="prose" id="choose"><h2>How to choose a CRM for a small business</h2>
<ol><li><b>Start with who will use it daily.</b> If it's two founders, a free plan may be enough. If it's a sales team, pick the plan that includes the follow-up automation you need.</li>
<li><b>Price the plan you'll need in six months,</b> not the entry plan. Automation, forecasting and custom reports are usually one or two tiers up.</li>
<li><b>Test with real deals.</b> Import 20 live deals during the trial and run your normal week in the tool.</li>
<li><b>Check the exit.</b> Make sure you can export contacts, deals and activity history before you commit.</li></ol></section>
<section id="faq"><h2>Small business CRM FAQ</h2><div>{faq}</div></section>
<section class="prose"><h2>Related</h2><ul><li><a href="/tools/best-crm-software/">Best CRM software for sales teams</a></li><li><a href="/compare/hubspot-vs-pipedrive/">HubSpot vs Pipedrive</a></li><li><a href="/compare/salesforce-vs-hubspot/">Salesforce vs HubSpot</a></li><li><a href="/tools/best-pipedrive-alternatives/">Best Pipedrive alternatives</a></li><li><a href="/tools/best-hubspot-alternatives/">Best HubSpot alternatives</a></li></ul></section>
<section class="author-box"><div class="avatar team-mark">{LOGO}</div><div><b>Vettlo Editorial Team</b><p class="small muted">Researched and written by the Vettlo editorial team using our <a href="/methodology/">methodology</a>.</p></div></section>
</div>
<nav class="toc" aria-label="On this page"><span class="label">On this page</span><a href="#shortlist">Shortlist</a><a href="#compare">Comparison table</a><a href="#free">Free CRMs</a><a href="#reviews">Reviews</a><a href="#weights">How we scored</a><a href="#faq">FAQ</a></nav>
</div></div>
{newsletter()}"""
    url = "/tools/best-crm-for-small-business/"
    ld = [
        {"@context": "https://schema.org", "@type": "Article", "headline": h1, "datePublished": SB_DATE, "dateModified": page_dates("/tools/best-crm-for-small-business/", SB_DATE, SB_DATE)[0],
         "author": {"@type": "Organization", "name": "Vettlo Editorial Team", "url": DOMAIN + "/team/"},
         "publisher": {"@type": "Organization", "name": "Vettlo", "url": DOMAIN}, "mainEntityOfPage": DOMAIN + url},
        {"@context": "https://schema.org", "@type": "ItemList", "name": "Best CRM software for small businesses",
         "itemListElement": [{"@type": "ListItem", "position": i, "name": TOOL_BY_ID[t]["name"], "url": f"{DOMAIN}{url}#{t}"} for i, t in enumerate(order, 1)]},
        {"@context": "https://schema.org", "@type": "FAQPage",
         "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in SB_FAQS]},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": DOMAIN + "/"},
            {"@type": "ListItem", "position": 2, "name": "Sales", "item": DOMAIN + "/sales-software/"},
            {"@type": "ListItem", "position": 3, "name": "CRM Software", "item": DOMAIN + "/tools/best-crm-software/"},
            {"@type": "ListItem", "position": 4, "name": "Small business", "item": DOMAIN + url}]},
    ]
    page(url, f"{n} Best CRM Software for Small Businesses ({YEAR}) | Vettlo",
         "The best CRMs for small businesses and small sales teams, scored with extra weight on ease of use and price. Free plans, year-one cost for 5 users and who each CRM suits.",
         body, cur="/best-tools/", jsonld=ld, ptype="article")


# Small-business CRM page: restored Dec 7, 2026 with its own cost tables and fit notes (not a re-cut of the main list's cards).
sb_page()

# ---------- COMPARE: HUBSPOT VS PIPEDRIVE
CMP_UPDATED = "2026-10-14"
CMP_UPDATED_H = "Oct 14, 2026"
CMP_CHECKED_H = hdate(page_dates("/compare/hubspot-vs-pipedrive/", CMP_UPDATED, CMP_UPDATED)[1])
CMP_FAQS = [
    ("Is HubSpot or Pipedrive cheaper?", "At the entry level HubSpot is cheaper: Sales Hub Starter lists at $7 per seat per month billed annually, against $14 for Pipedrive Lite. Once you need email sequences, workflow automation and forecasting, Pipedrive is cheaper: those features are listed on Pipedrive Growth at $39 per seat per month, while HubSpot lists sequences and forecasting on Sales Hub Professional at $90 per seat per month plus a $1,500 one-time onboarding fee."),
    ("Does HubSpot have a free CRM?", "Yes. HubSpot's free plan covers up to 2 users with no credit card required. Pipedrive has no free plan but offers a 14-day free trial on every paid plan."),
    ("Which is easier for sales reps to use?", "Pipedrive is built around a visual deal pipeline and activity reminders, and small teams can usually work in it within a day. HubSpot is also approachable, but its wider feature set and shared marketing data take longer to configure well."),
    ("Should a team that uses HubSpot Marketing Hub pick HubSpot Sales Hub?", "Usually yes. Sales and marketing then share one contact database, lifecycle stages and attribution, so RevOps doesn't have to maintain a sync between two systems."),
    ("Can I switch from Pipedrive to HubSpot later?", "Yes, both tools support CSV import and export and have migration integrations. Plan field mapping, deduplication and activity history before the cutover, because history is the part teams most often lose."),
]

page("/compare/hubspot-vs-pipedrive/", f"HubSpot vs Pipedrive ({YEAR}): Pricing and Features | Vettlo",
     "HubSpot Sales Hub vs Pipedrive compared on real list prices, plan features and team fit. See what a 10-rep team pays on each, and which CRM to pick.",
     f"""<div class="wrap">
<nav class="crumbs" aria-label="Breadcrumb"><a href="/">Home</a> / {dept_crumb("best-crm-software")} / <a href="/tools/best-crm-software/">CRM Software</a> / HubSpot vs Pipedrive</nav>
<header class="article-head">
<span class="eyebrow">Comparison · CRM software</span>
<h1>HubSpot vs Pipedrive: Which CRM Should Your Sales Team Pick in {YEAR}?</h1>
{byline("/compare/hubspot-vs-pipedrive/", CMP_UPDATED, CMP_UPDATED)}
<p class="disclose">We may earn money when you click links on this page. Partner compensation may affect which products we include and where they appear. See <a href="/how-we-make-money/">how we make money</a>.</p>
</header>
<div class="layout"><div class="main-col">

<section class="verdict" aria-label="Quick verdict">
<span class="label">Quick verdict</span>
<div class="vs">
<div><h3>Pick Pipedrive if…</h3><ul><li>You run a pipeline-first sales team of roughly 3 to 25 reps</li><li>You need email sequences, automation and forecast reports without enterprise pricing</li><li>Nobody on the team has time to be a CRM admin</li></ul></div>
<div><h3>Pick HubSpot if…</h3><ul><li>Your marketing already runs on HubSpot, or will</li><li>You want a free or very cheap CRM for 1 or 2 users</li><li>You need deep custom reporting and can budget for Sales Hub Professional</li></ul></div>
</div>
<p class="small">In our <a href="/tools/best-crm-software/">CRM rankings</a>, HubSpot Sales Hub scores <b>{score("hubspot")}/100</b> and Pipedrive <b>{score("pipedrive")}/100</b>. HubSpot wins on reporting and integrations; Pipedrive wins on rep adoption and value.</p>
</section>

<section class="prose"><h2>The short answer</h2>
<p>The two CRMs split at the point where a team needs sales automation. HubSpot is cheaper to start: its free plan covers 2 users and Sales Hub Starter lists at $7 per seat per month on annual billing. But HubSpot lists email sequences and forecasting on Sales Hub Professional, at $90 per seat per month plus a $1,500 one-time onboarding fee. Pipedrive lists sequences, workflow automation and forecast reports on its Growth plan at $39 per seat per month. For a team that needs those features, Pipedrive costs well under half as much.</p></section>

<section id="cost"><h2>What a 10-rep team pays in year one</h2>
<p class="prose">List prices, billed annually, for 10 seats. Taxes, add-ons and discounts excluded.</p>
<div class="table-wrap"><table><thead><tr><th>Need</th><th>HubSpot plan</th><th>HubSpot year one</th><th>Pipedrive plan</th><th>Pipedrive year one</th></tr></thead><tbody>
<tr><td>Basic pipeline and contacts</td><td>Starter ($7)</td><td class="num">$840</td><td>Lite ($14)</td><td class="num">$1,680</td></tr>
<tr><td>Plus sequences, automation and forecasting</td><td>Professional ($90 + $1,500 onboarding)</td><td class="num">$12,300</td><td>Growth ($39)</td><td class="num">$4,680</td></tr>
<tr><td>Plus custom reports</td><td>Professional ($90 + $1,500 onboarding)</td><td class="num">$12,300</td><td>Premium ($59)</td><td class="num">$7,080</td></tr>
</tbody></table></div>
<p class="small muted">Prices from <a href="https://www.hubspot.com/pricing/sales" target="_blank" rel="sponsored nofollow noopener">HubSpot</a> and <a href="https://www.pipedrive.com/en/pricing" target="_blank" rel="sponsored nofollow noopener">Pipedrive</a> pricing pages, checked {CMP_CHECKED_H}.</p></section>

<section id="features"><h2>Plan features side by side</h2>
<div class="table-wrap"><table><thead><tr><th>Feature</th><th>HubSpot Sales Hub</th><th>Pipedrive</th></tr></thead><tbody>
<tr><td>Free option</td><td>Free plan for up to 2 users</td><td>No free plan; 14-day free trial</td></tr>
<tr><td>Entry paid plan</td><td>Starter, $7/seat/mo (annual), $20 monthly</td><td>Lite, $14/seat/mo (annual)</td></tr>
<tr><td>Email sequences</td><td>Listed from Professional</td><td>Listed from Growth</td></tr>
<tr><td>Workflow automation</td><td>Starter: up to 50 workflows with restricted triggers; Professional: up to 300</td><td>Listed from Growth</td></tr>
<tr><td>Forecasting</td><td>Listed from Professional</td><td>Forecast reports from Growth</td></tr>
<tr><td>Custom reports</td><td>Professional: up to 100 custom reports</td><td>Listed from Premium</td></tr>
<tr><td>Lead routing</td><td>Not compared here</td><td>Listed from Premium</td></tr>
<tr><td>Calling minutes</td><td>Starter 500, Professional 3,000</td><td>Not listed on pricing page</td></tr>
<tr><td>Onboarding fee</td><td>$1,500 (Professional), $3,500 (Enterprise)</td><td>None listed</td></tr>
<tr><td>G2 user rating</td><td class="num">{G2["hubspot"][0]}/5 ({G2["hubspot"][1]} reviews)</td><td class="num">{G2["pipedrive"][0]}/5 ({G2["pipedrive"][1]} reviews)</td></tr>
<tr><td>Vettlo score</td><td class="num">{score("hubspot")}/100</td><td class="num">{score("pipedrive")}/100</td></tr>
</tbody></table></div>
<p class="small muted">"Listed from" means the feature first appears on that plan on the vendor's public pricing page. Feature availability by plan from vendor pricing pages, {CMP_CHECKED_H}.</p></section>

<section class="prose"><h2>Where HubSpot is stronger</h2>
<ul>
<li><b>One database with marketing.</b> If marketing uses HubSpot, leads, lifecycle stages and attribution flow into sales records without a sync to maintain.</li>
<li><b>A real free tier.</b> Two users can run a pipeline at no cost, which is useful for founders before the first sales hire.</li>
<li><b>Reporting depth at Professional.</b> Custom reports and forecasting at Professional go further than Pipedrive's equivalents.</li>
<li><b>Ecosystem.</b> A large integration marketplace and partner network.</li>
</ul>
<h2>Where Pipedrive is stronger</h2>
<ul>
<li><b>Price of automation.</b> Sequences, automation and forecast reports arrive on a $39 plan instead of a $90 plan with an onboarding fee.</li>
<li><b>Rep adoption.</b> The visual pipeline and activity prompts keep reps focused on the next step on every deal, with little setup.</li>
<li><b>No admin required.</b> Small teams can run it without a dedicated RevOps person.</li>
</ul>
<h2>How to decide in one afternoon</h2>
<ol>
<li>List the three workflows your team can't live without, for example "follow-up sequence after a demo" or "weekly forecast call".</li>
<li>Check which plan on each side includes all three. That's your real price, not the entry price.</li>
<li>Multiply by your seat count for 12 months, and add HubSpot's onboarding fee if you land on Professional.</li>
<li>Start both trials with a slice of your real pipeline and have two reps use each for a week.</li>
</ol></section>

<section id="faq"><h2>HubSpot vs Pipedrive FAQ</h2><div>{"".join(f'<details class="faq"><summary>{q}</summary><p>{a}</p></details>' for q, a in CMP_FAQS)}</div></section>

<section class="prose"><h2>Other options</h2><p>If neither fits, see our full <a href="/tools/best-crm-software/">ranking of {len(TOOLS)} CRMs for sales teams</a>, including Salesforce for complex enterprise processes and Zoho CRM for budget-conscious teams that want depth. Or see our guides to the <a href="/tools/best-pipedrive-alternatives/">best Pipedrive alternatives</a> and <a href="/tools/best-hubspot-alternatives/">best HubSpot alternatives</a>, or compare <a href="/compare/salesforce-vs-hubspot/">Salesforce vs HubSpot</a>.</p></section>

<section class="author-box"><div class="avatar team-mark">{LOGO}</div><div><b>Vettlo Editorial Team</b><p class="small muted">Researched and written by the Vettlo editorial team using our <a href="/methodology/">methodology</a>. Prices and plan features come from each vendor's public pricing page.</p></div></section>
</div>
<nav class="toc" aria-label="On this page"><span class="label">On this page</span><a href="#cost">Year-one cost</a><a href="#features">Features</a><a href="#faq">FAQ</a></nav>
</div></div>
{newsletter()}""", cur="/best-tools/", ptype="article", jsonld=[
        {"@context": "https://schema.org", "@type": "Article", "headline": f"HubSpot vs Pipedrive: Which CRM Should Your Sales Team Pick in {YEAR}?",
         "datePublished": CMP_UPDATED, "dateModified": page_dates("/compare/hubspot-vs-pipedrive/", CMP_UPDATED, CMP_UPDATED)[0],
         "author": {"@type": "Organization", "name": "Vettlo Editorial Team", "url": DOMAIN + "/team/"},
         "publisher": {"@type": "Organization", "name": "Vettlo", "url": DOMAIN},
         "mainEntityOfPage": DOMAIN + "/compare/hubspot-vs-pipedrive/"},
        {"@context": "https://schema.org", "@type": "FAQPage",
         "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in CMP_FAQS]},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": DOMAIN + "/"},
            {"@type": "ListItem", "position": 2, "name": "Sales", "item": DOMAIN + "/sales-software/"},
            {"@type": "ListItem", "position": 3, "name": "CRM Software", "item": DOMAIN + "/tools/best-crm-software/"},
            {"@type": "ListItem", "position": 4, "name": "HubSpot vs Pipedrive", "item": DOMAIN + "/compare/hubspot-vs-pipedrive/"}]},
    ])

# ---------- CATEGORY MODULES
exec(open(ROOT / "catlib.py").read())
for _f in sorted((ROOT / "categories").glob("*.py")):
    exec(open(_f).read())

# ---------- METHODOLOGY
page("/methodology/", "How We Score Software: Our Review Methodology | Vettlo",
     "How Vettlo selects, tests and scores business software: weighted criteria per category, prices checked at the source, and how scores stay independent of ads.",
     f"""<section class="cats-hero meth-hero"><div class="wrap"><span class="kicker">How we vet</span><h1>Our review methodology</h1>
<p class="lede">Choosing business software is expensive to get wrong. Here is exactly how we build a shortlist, so you can judge it yourself.</p>
<div class="meth-chips"><span>6 steps</span><span>Weighted criteria per category</span><span>Prices checked at the source</span><span class="mono">Last updated {UPDATED_H}</span></div></div></section>
<div class="wrap meth">
<ol class="msteps"><li class="mstep"><span class="mstep-n">1</span><div><h2>Build the long list</h2><p>For each category we start from every product a team could reasonably buy: vendor directories, review platforms (G2, Capterra, TrustRadius), practitioner communities and reader suggestions. A tool does not need any relationship with us to be considered.</p></div></li><li class="mstep"><span class="mstep-n">2</span><div><h2>Set criteria for the category</h2><p>We write criteria specific to the job the software does. A dialer is judged on dialing modes and CRM sync; a CRM on pipeline management and reporting; a payroll tool on tax filing and compliance. Each criterion gets a published weight, shown on the review.</p></div></li><li class="mstep"><span class="mstep-n">3</span><div><h2>Verify plans and features at the source</h2><p>We read each vendor's current pricing page, plan comparison, help center and product documentation, and record exactly which plan a feature sits on, what each plan's limits are and what costs extra. Where a vendor hides prices, we say so instead of guessing.</p></div></li><li class="mstep"><span class="mstep-n">4</span><div><h2>Check against real users</h2><p>We compare our findings with verified user reviews on G2, looking for strengths and complaints that repeat across company sizes. Each review shows the G2 rating and review count with a link to the source.</p></div></li><li class="mstep"><span class="mstep-n">5</span><div><h2>Score and rank</h2><p>Each tool gets a 0 to 5 rating per criterion. Weighted totals become a score out of 100. Tools below 70 are usually not included in the ranked list; we list them under <b>Also considered</b> with their score. Position follows score, adjusted only by editorial judgment we explain in the review. The exception: partner compensation may affect which products we include and where they appear, as disclosed on every review.</p></div></li><li class="mstep"><span class="mstep-n">6</span><div><h2>Re-check every 90 days</h2><p>We re-verify pricing, plans and major features at least every 90 days and show the date on each review. Each review shows its latest change under the byline.</p></div></li></ol>
<section class="meth-std" id="standards"><h2>Editorial standards</h2><div class="std4"><div class="std"><h3>Independence</h3><p>Scores come from the published criteria and weights. A paid placement can change where a product appears on a page, never its score or what the review says about it.</p></div><div class="std"><h3>Accuracy</h3><p>Prices, plan limits and feature claims are checked against the vendor's own current pages, and the source is linked on the review. Every review shows its last verified date.</p></div><div class="std"><h3>Corrections</h3><p>When we get something wrong, we fix it and note the change in the review's change log. Report an error through our <a href="/contact/">contact page</a>.</p></div></div>
<p class="std-money">What vendors can pay for, and what money never buys: see <a href="/how-we-make-money/">how we make money</a>.</p></section>
<section class="meth-foot"><div><h2>Who reviews</h2><p>Reviews are researched and written by the <a href="/team/">Vettlo Editorial Team</a> from vendor documentation, pricing pages and verified user reviews.</p></div><div><h2>Change log</h2><p class="small mono">{UPDATED_H}: First version published.</p></div></section>
</div>""", cur="/methodology/")

# ---------- MONEY
page("/how-we-make-money/", "How We Make Money (Affiliate Disclosure) | Vettlo",
     "Vettlo's affiliate and advertising disclosure: how commissions and partner payments work, what they can affect, and what they never change, like our scores.",
     f"""<div class="wrap"><div class="page-head"><span class="eyebrow">Disclosure</span><h1>How we make money</h1>
<p>Vettlo is free to read. Here is every way we earn revenue, what partner payments can affect, and what money can never buy.</p>
<p class="small mono">Last updated {UPDATED_H}</p></div>
<div class="page-body prose">
<h2>Affiliate links</h2>
<p>Some links to software vendors are affiliate links. If you click one and later buy, we may earn a commission. The disclosure line at the top of each review tells you when a page contains them. Links are marked <code>rel="sponsored"</code>.</p>
<h2>Paid positions</h2>
<p>Software vendors can buy a position, from #1 to #10, on a category shortlist or an alternatives page through our <a href="/vendors/">vendor portal</a>, billed monthly or yearly. So partner compensation may affect which products we include in a list and where they appear, including the top of a list. We say this in the disclosure line at the top of every review.</p>
<p>A paid position changes where a product appears. Its score is the same score it would have without paying, and payment never changes what we write about it or about its competitors. Every product goes through the same review before it appears. Tools without any commercial relationship appear in our lists too.</p>
<h2>Sponsored content</h2>
<p>If we publish content paid for by a vendor, such as a partner guide, it is labeled <b>Sponsored</b> at the top and is never presented as a review.</p>
<h2>What money never buys</h2>
<div class="callout">A score, the wording of a review, or the removal of criticism.</div>
<h2>Who decides what we write</h2>
<p>Editorial decisions are made by the editorial team. Nobody is paid by clicks, conversions or which tools we recommend, and people who sell positions don't assign, edit or approve reviews.</p>
<p>Questions about a specific relationship? <a href="/contact/">Contact us</a> and we'll answer.</p>
</div></div>""")

# ---------- ABOUT (facts)
_ex = TOOLS[0]
_ex_rows = "".join(f'<div class="crit"><span class="nm">{n}</span><span class="w">{r:g}/5</span><span class="bar"><i style="width:{r*20:.0f}%"></i></span></div>' for (n, w), r in zip(CRITERIA, SCORES[_ex["id"]]))
page("/about/", "About Vettlo: Business Software Reviews",
     "Vettlo researches and scores business software for every team on published, weighted criteria, with prices checked on each vendor's own pricing page.",
     f"""<section class="about-hero"><div class="wrap">
<div><span class="kicker">About Vettlo</span>
<h1>We help teams choose software they won't regret.</h1>
<p class="lede">Vettlo scores the software businesses run on, from CRM and help desks to payroll and accounting. Every shortlist shows its criteria, weights and checked prices, so you can see why a tool ranks where it does.</p>
<div class="ctas"><a class="btn" href="/best-tools/">Browse categories</a><a class="btn ghost" href="/methodology/">How we vet</a></div></div>
<aside class="flow3" aria-label="How a review is made"><ol><li><span class="f3-ic"><svg viewBox="0 0 24 24" width="22" height="22" fill="currentColor" aria-hidden="true"><path d="M10.5 3a7.5 7.5 0 0 1 5.9 12.1l4.3 4.3-1.4 1.4-4.3-4.3A7.5 7.5 0 1 1 10.5 3Zm0 2a5.5 5.5 0 1 0 0 11 5.5 5.5 0 0 0 0-11Z"/></svg></span><span class="f3-tx"><span class="f3-n">Step 1</span><b>Research</b><span>We study each tool, its plans and what teams use it for.</span></span></li><li><span class="f3-ic"><svg viewBox="0 0 24 24" width="22" height="22" fill="currentColor" aria-hidden="true"><path d="M4 20V10h3v10H4Zm6.5 0V4h3v16h-3ZM17 20v-7h3v7h-3Z"/></svg></span><span class="f3-tx"><span class="f3-n">Step 2</span><b>Score</b><span>Six criteria, weighted for the category, rated 0 to 5.</span></span></li><li><span class="f3-ic"><svg viewBox="0 0 24 24" width="22" height="22" fill="currentColor" aria-hidden="true"><path d="M12 4a8 8 0 0 1 7.4 5H17v2h6V5h-2v2.3A10 10 0 0 0 2 12h2a8 8 0 0 1 8-8Zm8 8a8 8 0 0 1-15.4 3H7v-2H1v6h2v-2.3A10 10 0 0 0 22 12h-2Z"/></svg></span><span class="f3-tx"><span class="f3-n">Step 3</span><b>Keep current</b><span>Prices re-checked at the source; the page and its date updated.</span></span></li></ol></aside>
</div></section>
<div class="wrap about">
<section><div class="section-head"><div><span class="kicker">What we promise</span><h2>Three things on every page</h2></div></div>
<div class="pledges promise about3">
<div class="pledge"><span class="n">01</span><h3>Our working, in the open</h3><p class="muted small">Criteria, weights and every rating are published, so any score can be broken down and checked.</p></div>
<div class="pledge"><span class="n">02</span><h3>Prices from the source</h3><p class="muted small">Prices come from each vendor's own pricing page, with the date we checked them.</p></div>
<div class="pledge"><span class="n">03</span><h3>Kept current</h3><p class="muted small">We re-check plans and prices regularly and update the page, and its date, when something changes.</p></div>
</div></section>
<section><div class="section-head"><div><span class="kicker">What you'll find</span><h2>Four ways to compare</h2></div></div><div class="formats">
<a href="/tools/best-crm-software/"><span class="label">Shortlists</span><b>The best tools in a category</b><span class="muted small">Ranked on published, weighted criteria.</span></a>
<a href="/tools/best-mailchimp-alternatives/"><span class="label">Alternatives</span><b>When a tool stops fitting</b><span class="muted small">Why teams switch and where they go.</span></a>
<a href="/compare/salesforce-vs-hubspot/"><span class="label">Comparisons</span><b>Two tools, head to head</b><span class="muted small">Cost for the same team, and who should pick which.</span></a>
<a href="/guides/"><span class="label">Guides</span><b>Buying and how-to guides</b><span class="muted small">Costs, terms and setup, explained plainly.</span></a>
</div></section>
<section class="split about-money"><div><span class="kicker">How we make money</span><h2>Scores and reviews aren't for sale</h2></div>
<div class="prose"><p>Vendors can pay for a position on a page through our <a href="/vendors/">vendor portal</a>, and some links earn us a commission. Payment can affect which products appear and where. It never changes a score or what we write, and every review says so at the top. <a href="/how-we-make-money/">Read the full disclosure</a>.</p></div></section>
<section class="about-cta"><div><h2>Choosing software this quarter?</h2><p>Start with a shortlist you can check. Questions or a price we got wrong? <a href="/contact/">Tell us</a>.</p></div><a class="btn" href="/best-tools/">See every category</a></section>
</div>""", cur="/about/", jsonld=[ORG, {"@context": "https://schema.org", "@type": "AboutPage", "name": "About Vettlo", "url": DOMAIN + "/about/",
     "description": "Vettlo researches and scores business software for every team on published, weighted criteria.", "publisher": {"@type": "Organization", "name": "Vettlo", "url": DOMAIN}}])

# ---------- TEAM
page("/team/", "Editorial Team: Who Researches and Writes Our Reviews | Vettlo",
     "Who writes Vettlo's business software reviews, how the editorial team researches and scores tools, and how to reach the editors with corrections.",
     f"""<div class="wrap"><div class="page-head" style="grid-template-columns:auto minmax(0,1fr);align-items:center;gap:1.25rem"><div class="avatar team-mark" style="width:88px;height:88px">{LOGO}</div>
<div style="display:grid;gap:.4rem"><span class="eyebrow">Editorial team</span><h1>Vettlo Editorial Team</h1><p class="small muted">Business software reviews</p></div></div>
<div class="page-body prose">
<p>The Vettlo Editorial Team researches, scores and writes every review on this site. We cover software for every team: sales, marketing, projects and operations, customer support, HR, finance, and IT and security.</p>
<h2>How we work</h2>
<ul><li>Every review follows our published <a href="/methodology/">methodology</a>, with category-specific criteria and weights shown on the page.</li>
<li>Prices, plans and ratings are re-checked at least every 90 days, and each review shows its last verified date.</li>
<li>Facts come from each vendor's own pricing pages and documentation, linked on the review; user sentiment comes from verified G2 reviews.</li>
<li>When we get something wrong, we fix it and record the change with its date. Report an error through our <a href="/contact/">contact page</a>.</li>
<li>Advertising and affiliate relationships never affect scores or what we write. Partner compensation may affect which products we include and where they appear. See <a href="/how-we-make-money/">how we make money</a>.</li></ul>
<h2>Published reviews</h2>
<p>See <a href="/reviews/">all reviews</a>.</p>
<h2>Join us</h2>
<p>We're looking for practitioners who have bought, rolled out or administered business software to write reviews. See <a href="/write-for-us/">write for us</a>.</p>
</div></div>""", jsonld=[{"@context": "https://schema.org", "@type": "Organization", "name": "Vettlo Editorial Team", "parentOrganization": {"@type": "Organization", "name": "Vettlo", "url": DOMAIN}}])

# ---------- WRITE FOR US
page("/write-for-us/", "Write for Us: Contribute Business Software Guides | Vettlo",
     "Pitch Vettlo if you've chosen, rolled out or run business software and want to write practical, sourced guides about the tools that work for teams.",
     """<div class="wrap"><div class="page-head"><span class="eyebrow">Contributors</span><h1>Write for Vettlo</h1>
<p>We publish practitioners: people who have chosen, rolled out or run the software their team depends on.</p></div>
<div class="page-body prose">
<h2>What we're looking for</h2><ul><li>Hands-on tool reviews in a category you've worked in</li><li>Playbooks from real rollouts, migrations and stack consolidations</li><li>Opinionated takes on buying and running software well</li></ul>
<h2>What we don't accept</h2><ul><li>Pieces written on behalf of a vendor, or with links a vendor paid for</li><li>Generic or AI-generated drafts without first-hand experience</li></ul>
<h2>How to pitch</h2><p>Send a short pitch, your LinkedIn profile and two writing samples through our <a href="/contact/">contact page</a>.</p>
</div></div>""")

# ---------- CONTACT
page("/contact/", "Contact Vettlo: Suggest a Tool or Report an Error",
     "Contact the Vettlo editors to suggest a tool for review, report an error or an outdated price, or pitch a story. Software vendors can reach us here too.",
     """<section class="cats-hero contact-hero"><div class="wrap contact-grid">
<div class="contact-intro"><span class="kicker">Contact</span><h1>Get in touch</h1>
<p class="lede">Tell us about a tool we should review, a price that changed or anything we got wrong. Every message is read by our editors.</p>
<div class="contact-topics" role="group" aria-label="What's it about?">
<button type="button" class="ct" data-topic="Suggest a tool"><span class="ct-ic"><svg viewBox="0 0 24 24" width="20" height="20" fill="currentColor" aria-hidden="true"><path d="M11 4h2v7h7v2h-7v7h-2v-7H4v-2h7z"/></svg></span><b>Suggest a tool</b><small>A product we should review</small></button>
<button type="button" class="ct" data-topic="Report an error"><span class="ct-ic"><svg viewBox="0 0 24 24" width="20" height="20" fill="currentColor" aria-hidden="true"><path d="M12 2 1 21h22L12 2Zm1 15h-2v2h2v-2Zm0-7h-2v5h2v-5Z"/></svg></span><b>Report an error</b><small>An outdated price or a wrong fact</small></button>
<button type="button" class="ct" data-topic="Pitch a story"><span class="ct-ic"><svg viewBox="0 0 24 24" width="20" height="20" fill="currentColor" aria-hidden="true"><path d="M4 4h16v12H5.2L4 17.2V4Zm2 3v2h12V7H6Zm0 4v2h8v-2H6Z"/></svg></span><b>Pitch a story</b><small>An idea or data for a guide</small></button>
<a class="ct" href="/vendors/"><span class="ct-ic"><svg viewBox="0 0 24 24" width="20" height="20" fill="currentColor" aria-hidden="true"><path d="M4 7h16v12H4V7Zm5-3h6v3h-2V6h-2v1H9V4Z"/></svg></span><b>Software vendor?</b><small>Use the vendor portal →</small></a>
</div></div>
<form class="form contact-form" id="c-form"><div aria-hidden="true" style="position:absolute;left:-9999px"><label>Website<input name="website" tabindex="-1" autocomplete="off"></label></div>
<h2>Send us a message</h2>
<div class="cf-row"><label for="c-name">Name<input id="c-name" required autocomplete="name"></label>
<label for="c-email">Email<input id="c-email" type="email" required autocomplete="email"></label></div>
<label for="c-topic">Topic<select id="c-topic"><option>Suggest a tool</option><option>Report an error</option><option>Pitch a story</option><option>Vendor question</option><option>Something else</option></select></label>
<label for="c-msg">Message<textarea id="c-msg" rows="6" required placeholder="Links help: the tool's website, or the page and the price that changed."></textarea></label>
<button class="btn" type="submit">Send message</button><p class="form-msg" id="c-out" aria-live="polite"></p>
<p class="small muted">We reply by email. We use your details only to answer you; see our <a href="/privacy/">privacy policy</a>.</p></form>
</div></section>
<script>(function(){var t0=Date.now();var f=document.getElementById('c-form'),o=document.getElementById('c-out'),sel=document.getElementById('c-topic');
function pick(t){for(var i=0;i<sel.options.length;i++){if(sel.options[i].text===t){sel.selectedIndex=i;}}
document.querySelectorAll('.ct[data-topic]').forEach(function(b){b.classList.toggle('on',b.getAttribute('data-topic')===sel.value);});}
document.querySelectorAll('.ct[data-topic]').forEach(function(b){b.addEventListener('click',function(){pick(b.getAttribute('data-topic'));document.getElementById('c-msg').focus();});});
sel.addEventListener('change',function(){pick(sel.value);});
var q=new URLSearchParams(location.search).get('topic');if(q){pick(q);}else{pick(sel.value);}
f.addEventListener('submit',function(e){e.preventDefault();var b=f.querySelector('button[type=submit]');b.disabled=true;o.textContent='Sending…';
var d={form:'contact',elapsed:Date.now()-t0,website:f.querySelector('[name=website]').value,name:f.querySelector('#c-name').value,email:f.querySelector('#c-email').value,topic:sel.value,message:f.querySelector('#c-msg').value};
fetch('/api/form',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(d)}).then(function(r){return r.json().catch(function(){return {ok:false}})}).then(function(r){
if(r.ok){f.reset();pick(sel.value);o.textContent='Thanks, your message was sent. We\\'ll reply by email.';}else{o.textContent=r.error||'Something went wrong. Please try again.';}b.disabled=false;}).catch(function(){o.textContent='Network error. Please try again.';b.disabled=false;});});})();</script>""")

# ---------- PRIVACY / TERMS
page("/privacy/", "Privacy Policy: Cookies, Analytics and Your Data | Vettlo", "How Vettlo handles information: analytics without cookies, contact forms, vendor portal accounts, payments, the providers we use and your choices.",
     """<div class="wrap"><div class="page-head"><span class="eyebrow">Legal</span><h1>Privacy Policy</h1><p class="small mono">Last updated Nov 20, 2026</p></div>
<div class="page-body prose">
<p>This policy explains what information Vettlo handles when you visit vettlo.com, contact us or use the vendor portal. Contact: <a href="mailto:vendors@vettlo.com">vendors@vettlo.com</a> or our <a href="/contact/">contact page</a>.</p>
<h2>Visiting the site</h2>
<p>Vettlo does not use advertising trackers or marketing cookies. We measure visits with Cloudflare Web Analytics, which counts page views without cookies and without building a profile of you. Our hosting and security provider, Cloudflare, processes standard technical data such as IP addresses and browser details to deliver and protect the site.</p>
<h2>Contact, suggestion and newsletter forms</h2>
<p>When you send a form, your name, email address and message are emailed to us so we can reply. To stop abuse, we keep a one-way hashed version of your IP address for up to 24 hours.</p>
<h2>Vendor portal</h2>
<ul><li><b>Account details:</b> your email address, company name and website, and the name and website of the products you add.</li>
<li><b>Billing details:</b> if you enter them in the portal, the name, phone number, tax or ID number and address you give us for invoicing.</li>
<li><b>Sign-in cookie:</b> when you sign in, a strictly necessary cookie keeps you signed in for up to 30 days. It isn't used for advertising or tracking.</li>
<li><b>Visit reports:</b> we count clicks on product links using a hashed version of the visitor's IP address to tell repeat clicks apart. We don't store the IP address itself.</li>
<li><b>Order records:</b> your orders, invoices and when you accepted our terms.</li></ul>
<h2>Payments</h2>
<p>When you pay for a position, you pay by card or bank transfer through a payment request we send you. Card details are handled by the payment provider and never reach Vettlo. We keep a record of each payment (amount, date and reference) for our accounts.</p>
<h2>Providers we use</h2>
<ul><li><b>Cloudflare:</b> hosting, security, database and email routing.</li>
<li><b>Brevo:</b> sending sign-in links and service emails.</li>
<li><b>Payment providers:</b> processing the payments vendors make to us.</li></ul>
<p>Some of these providers process data outside your country.</p>
<h2>Links to other sites</h2>
<p>Reviews link to software vendors and review platforms. Some links are affiliate links. Those sites have their own privacy policies.</p>
<h2>Your rights</h2>
<p>You can ask what information we hold about you, or ask us to correct or delete it, through our <a href="/contact/">contact page</a>.</p>
<h2>Changes</h2>
<p>We'll post any changes on this page and update the date above.</p>
</div></div>""")

page("/terms/", "Terms of Use: Using Our Reviews, Content and Site | Vettlo", "The terms for using vettlo.com: how you may use our reviews and content, links to vendor sites, disclaimers and limits of liability.",
     f"""<div class="wrap"><div class="page-head"><span class="eyebrow">Legal</span><h1>Terms of Use</h1><p class="small mono">Last updated {UPDATED_H}</p></div>
<div class="page-body prose">
<p>By using vettlo.com you agree to these terms. Vendors who buy a position also agree to our <a href="/advertiser-terms/">advertiser terms</a> and <a href="/refunds/">refund policy</a>. Contact: <a href="mailto:vendors@vettlo.com">vendors@vettlo.com</a>.</p>
<h2>Information, not advice</h2>
<p>Our reviews, scores and prices are provided for general information. Vendors change prices and features often, so confirm details with the vendor before you buy. Nothing on this site is professional, legal or financial advice.</p>
<h2>Accuracy</h2>
<p>We work to keep content accurate and show the date each review was last verified. If you spot an error, please <a href="/contact/">tell us</a> and we'll correct it.</p>
<h2>Affiliate links and sponsorships</h2>
<p>Some links earn us money, and partner compensation may affect which products we include and where they appear. See <a href="/how-we-make-money/">how we make money</a>.</p>
<h2>Content</h2>
<p>Text and design on this site belong to Vettlo. You may quote short passages with a link back to the source page. Product names and trademarks belong to their owners.</p>
<h2>Liability</h2>
<p>The site is provided as is. Vettlo is not liable for decisions made based on its content or for content on third-party sites we link to.</p>
<h2>Changes</h2>
<p>We may update these terms and will post changes on this page.</p>
</div></div>""")

# ---------- 404
page("/404/", "Page Not Found | Vettlo", "This page doesn't exist.",
     """<div class="wrap"><div class="page-head"><span class="eyebrow">404</span><h1>This page didn't pass inspection</h1>
<p>It may have moved. Try the <a href="/best-tools/">tools index</a> or the <a href="/">home page</a>.</p></div></div>""")


# ------------------------------------------------------------------ render
# Static explainer pages that read as articles get Article schema too (Ahrefs flagged them).
for _pth in ("/how-we-make-money/",):
    if _pth in PAGES:
        PAGES[_pth]["jsonld"] = PAGES[_pth]["jsonld"] + [{"@context": "https://schema.org", "@type": "Article",
            "headline": PAGES[_pth]["title"].split(" | ")[0], "url": DOMAIN + _pth, "mainEntityOfPage": DOMAIN + _pth,
            "author": {"@type": "Organization", "name": "Vettlo", "url": DOMAIN},
            "publisher": {"@type": "Organization", "name": "Vettlo", "url": DOMAIN, "logo": {"@type": "ImageObject", "url": DOMAIN + "/assets/logo.svg"}}}]
        PAGES[_pth]["ptype"] = "article"
def head_block(path, p, css_href):
    canon = DOMAIN + path
    ld = "".join(f'<script type="application/ld+json">{json.dumps(j, ensure_ascii=False)}</script>' for j in p["jsonld"])
    robots = ('<meta name="robots" content="noindex, nofollow">' if (path in NO_SITEMAP - {"/vendors/login/"} or PRELAUNCH_NOINDEX)
              else '<meta name="robots" content="noindex, follow">' if path == "/vendors/login/"
              else '<meta name="robots" content="noindex, follow">' if path in NOINDEX
              else '<meta name="robots" content="index, follow, max-image-preview:large">')
    if path == "/":
        robots += '<meta name="yandex-verification" content="5f475d4efe20ffdc">'
    return (f'<title>{p["title"]}</title><meta name="description" content="{p["desc"]}">{robots}'
            f'<link rel="canonical" href="{canon}"><meta property="og:type" content="{p["ptype"]}"><meta property="og:site_name" content="Vettlo">'
            f'<meta property="og:title" content="{p["title"]}"><meta property="og:description" content="{p["desc"]}"><meta property="og:url" content="{canon}">'
            f'<meta property="og:image" content="{DOMAIN}{p.get("og") or "/assets/og.png"}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">'
            f'<meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="{DOMAIN}{p.get("og") or "/assets/og.png"}"><link rel="icon" href="/favicon.ico" sizes="48x48"><link rel="icon" href="/icon-192.png" type="image/png" sizes="192x192"><link rel="icon" href="/assets/logo.svg?v=2" type="image/svg+xml"><link rel="apple-touch-icon" href="/apple-touch-icon.png"><link rel="manifest" href="/site.webmanifest">'
            f'{FONTS}<link rel="stylesheet" href="{css_href}">{ld}')


def body_block(p, path):
    return f'{header(p["cur"])}<main id="main">{p["body"]}</main>{FOOTER}{NL_SCRIPT}'


def out_file(path):
    return "index.html" if path == "/" else (path.strip("/") + "/index.html" if path != "/404/" else "404.html")


def relativize(html, path, out_rel):
    depth = out_rel.count("/")
    up = "../" * depth

    def fix(m):
        attr, url = m.group(1), m.group(2)
        if url.startswith("//") or not url.startswith("/"):
            return m.group(0)
        u, frag = (url.split("#", 1) + [""])[:2]
        frag = ("#" + frag) if frag else ""
        if u == "/":
            target = "index.html"
        elif u.endswith("/"):
            target = u.strip("/") + "/index.html"
        else:
            target = u.lstrip("/")
        if u == "/404/":
            target = "404.html"
        return f'{attr}="{up}{target}{frag}"'
    return re.sub(r'(href|src)="(/[^"]*)"', fix, html)


CRM_PAGES = [
    ("/tools/best-crm-software/", "Best CRM Software for Sales Teams", "Our CRM shortlist, scored on six weighted criteria.", "Shortlist"),
    ("/compare/hubspot-vs-pipedrive/", "HubSpot vs Pipedrive", "What a 10-rep team pays for automation on each.", "Comparison"),
    ("/tools/best-pipedrive-alternatives/", "Best Pipedrive Alternatives", "Six CRMs for teams outgrowing Pipedrive.", "Alternatives"),
    ("/tools/best-hubspot-alternatives/", "Best HubSpot Alternatives", "Six CRMs for teams leaving HubSpot Sales Hub.", "Alternatives"),
]


def reviews_page():
    allp = CRM_PAGES + CATEGORY_PAGES
    groups = [("Shortlists", "Shortlist", "Ranked lists for one software category, scored on weighted criteria."),
              ("Alternatives", "Alternatives", "Where to go when a popular tool stops fitting, and what you give up."),
              ("Comparisons", "Comparison", "Two tools side by side, with real year-one costs."),
              ("Tool reviews", "Review", "One tool in depth: pricing, pros and cons, score and alternatives.")]
    body = f'''<div class="wrap"><div class="page-head"><span class="eyebrow">Reviews</span><h1>All reviews</h1>
<p>Every shortlist, alternatives guide and comparison we've published ({len(allp)} so far). Prices on each page were checked on the date it shows.</p></div>
<div class="page-body">'''
    for h, k, sub in groups:
        cards = "".join(f'<a class="card" href="{u}"><span class="label">{kk}</span><h3>{t}</h3><p class="muted small">{b}</p></a>' for u, t, b, kk in allp if kk == k)
        if cards:
            body += f'<h2 id="{k.lower()}" style="margin:2rem 0 .3rem">{h}</h2><p class="muted small" style="margin:0 0 1rem">{sub}</p><div class="cards3">{cards}</div>'
    body += "</div></div>" + newsletter()
    items = [{"@type": "ListItem", "position": i + 1, "url": DOMAIN + u, "name": t} for i, (u, t, b, k) in enumerate(allp)]
    page("/reviews/", "All Software Reviews, Shortlists and Comparisons | Vettlo",
         "Every Vettlo shortlist, alternatives guide and head-to-head comparison of business software in one place, grouped by team, from CRM to payroll.",
         body, cur="/reviews/", jsonld=[{"@context": "https://schema.org", "@type": "CollectionPage", "name": "All reviews", "url": DOMAIN + "/reviews/",
                                          "mainEntity": {"@type": "ItemList", "itemListElement": items}}])


def badge_svg(top, cat):
    label = f"Top pick {YEAR}" if top else f"Shortlisted {YEAR}"
    cat = html.escape(cat)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="260" height="84" viewBox="0 0 260 84" role="img" aria-label="Vettlo {label}: {cat}">
<rect width="260" height="84" rx="12" fill="#0a1f20"/><rect x="0.5" y="0.5" width="259" height="83" rx="11.5" fill="none" stroke="#1b3a3b"/>
<rect x="16" y="16" width="26" height="26" rx="7" fill="#10a19c"/><path d="M22.9 24.5l5 9.9c.4.8 1.5.8 1.9 0l5.9-12.3" fill="none" stroke="#fff" stroke-width="2.9" stroke-linecap="round" stroke-linejoin="round"/>
<text x="50" y="35" font-family="Geist, Inter, Helvetica, Arial, sans-serif" font-size="17" font-weight="600" fill="#eef6f6" letter-spacing="-0.4">vettlo</text>
<text x="16" y="62" font-family="Geist, Inter, Helvetica, Arial, sans-serif" font-size="15" font-weight="600" fill="{'#5fe3b4' if top else '#eef6f6'}">{label}</text>
<text x="16" y="76" font-family="Geist, Inter, Helvetica, Arial, sans-serif" font-size="11" fill="#91acab">{cat}</text></svg>"""


def badges_page():
    rows = [("CRM", "best-crm-software", t["id"], t["name"], i) for i, t in enumerate(TOOLS, 1)] + BADGES
    groups = {}
    for cat, slug, tid, name, rank in rows:
        groups.setdefault((cat, slug), []).append((tid, name, rank))
    for (cat, slug), items in groups.items():
        for tid, name, rank in items:
            fn = f"{slug}-{tid}.svg"
            BADGE_FILES[fn] = badge_svg(rank == 1, cat)
            alt = f"{name}: {'Top pick' if rank == 1 else 'Shortlisted'} in Vettlo's best {cat.lower().replace('itsm', 'ITSM')} {YEAR}"
            BADGE_CODES.append((name, cat, rank, f'<a href="{DOMAIN}/tools/{slug}/" rel="nofollow"><img src="{DOMAIN}/badges/{fn}" alt="{alt}" width="260" height="84"></a>'))
    BADGE_FILES["sample-top-pick.svg"] = badge_svg(True, "Project management")
    BADGE_FILES["sample-shortlisted.svg"] = badge_svg(False, "Project management")
    body = """<div class="wrap"><div class="page-head"><span class="eyebrow">For vendors</span><h1>Vettlo badges</h1>
<p>Products ranked on a Vettlo shortlist can show it on their own website with a badge. Badges are free and never sold.</p></div>
<div class="page-body prose">
<div class="badge-samples"><img src="/badges/sample-top-pick.svg" alt="Sample Vettlo Top pick badge" width="260" height="84"><img src="/badges/sample-shortlisted.svg" alt="Sample Vettlo Shortlisted badge" width="260" height="84"></div>
<h2>Two badges</h2>
<ul><li><b>Top pick</b> goes to the product ranked first on a shortlist.</li>
<li><b>Shortlisted</b> goes to every other product in the ranked list.</li></ul>
<p>Each badge names the category and year, and links to the review it comes from.</p>
<h2>How to get yours</h2>
<p>If your product is ranked on one of our <a href="/reviews/">shortlists</a>, <a href="/contact/">contact us</a> from your company email and we'll send the embed code for your product.</p>
<h2>Rules</h2>
<ul><li>Use the badge only for the product, category and year it was issued for.</li>
<li>Keep the link to the review and don't change the design.</li>
<li>If a product drops off a shortlist at a re-check, its badge should come down.</li>
<li>Badges are never a condition of being reviewed, and showing one doesn't affect rankings.</li></ul>
</div></div>"""
    page("/badges/", "Badges for Software Ranked on Our Shortlists | Vettlo",
         "How software vendors ranked on a Vettlo shortlist can get a free Top pick or Shortlisted badge for their website, with the embed code and usage rules.",
         body, cur=None)


def scoreboard():
    """Hero visual: a brand-free collage of three cards that show how Vettlo works (score, price check, cost)."""
    best = max([v[2] for v in SCOREBOARD] + [score(t["id"]) for t in TOOLS[:1]])
    try:
        upd = json.load(open(ROOT / "data" / "updates.json"))
        last = max(v.get("checked", "") for v in upd.values())
        last_h = _dt.date.fromisoformat(last).strftime("%b %-d, %Y")
    except Exception:
        last_h = ""
    crit = [("Core features", 25, 92), ("Automation", 20, 84), ("Reporting", 15, 88), ("Price &amp; value", 15, 76)]
    rows = "".join(f'<li><span class="nm">{n}</span><span class="wt">{w}%</span><span class="tr"><i style="--v:{v}%"></i></span></li>' for n, w, v in crit)
    ok = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3.5 8.5l3 3 6-7"/></svg>'
    board = f"""<div class="collage" aria-label="How Vettlo rates software: a weighted score, prices checked at the source, and year-one costs compared">
<div class="cc cc-score"><div class="cc-head"><b>Vettlo Score</b><span class="cc-chip"><i></i>Weighted</span></div>
<div class="cc-score-body"><div class="ring" aria-hidden="true"><svg viewBox="0 0 120 120"><circle class="r-track" cx="60" cy="60" r="50"/><circle class="r-arc" cx="60" cy="60" r="50" pathLength="100" style="--s:{best}"/></svg><div class="r-val"><b>{best}</b><span>/100</span></div></div>
<ul class="wts">{rows}</ul></div></div>
<div class="cc cc-price"><span class="cc-badge">{ok}Price verified</span>
<div class="sk"><i style="width:62%"></i><i style="width:40%"></i></div>
<div class="cc-line"><span>Entry plan</span><b>$<i class="skn"></i>/user/mo</b></div>
<div class="cc-line"><span>Source</span><b>Vendor pricing page</b></div>
<p class="cc-foot">{"Latest check: " + last_h if last_h else "Checked at the source"}</p></div>
<div class="cc cc-cost"><b class="cc-t">Year-one cost, 10 users</b>
<div class="bars" aria-hidden="true"><span style="--h:78%"><em>A</em></span><span style="--h:52%"><em>B</em></span><span style="--h:64%"><em>C</em></span></div></div>
<span class="cc-pill">{ok}6 weighted criteria</span>
</div>"""
    PAGES["/"]["body"] = PAGES["/"]["body"].replace("<!--SCOREBOARD-->", board)
    home_sections()


HOME_CATS = ["best-crm-software", "best-accounting-software", "best-payroll-software", "best-project-management-software",
             "best-help-desk-software", "best-email-marketing-software"]
HOME_COMPARE = [("salesforce-vs-hubspot", "salesforce.com", "hubspot.com"), ("quickbooks-vs-xero", "quickbooks.intuit.com", "xero.com"),
                ("asana-vs-monday", "asana.com", "monday.com"), ("zendesk-vs-freshdesk", "zendesk.com", "freshdesk.com"),
                ("gusto-vs-quickbooks-payroll", "gusto.com", "quickbooks.intuit.com"), ("1password-vs-bitwarden", "1password.com", "bitwarden.com"),
                ("klaviyo-vs-mailchimp", "klaviyo.com", "mailchimp.com"), ("freshbooks-vs-quickbooks", "freshbooks.com", "quickbooks.intuit.com")]
HOME_CHIPS = [("CRM", "best-crm-software"), ("Accounting", "best-accounting-software"), ("Payroll", "best-payroll-software"),
              ("Project management", "best-project-management-software"), ("Help desk", "best-help-desk-software"), ("Password managers", "best-password-managers-for-business")]


def _fav(domain, size=40):
    return (f'<img class="tlogo" src="https://www.google.com/s2/favicons?domain={domain}&amp;sz=64" alt="" width="{size}" height="{size}" loading="lazy" decoding="async">')


def categories_page(picks, n_tools):
    """/best-tools/: published categories only, grouped by team, with search and team filters."""
    groups = []
    for name, sub, cs in DEPTS:
        live = [(sl, n, sb) for sl, n, sb, lv in cs if lv and f"/tools/{sl}/" in PAGES]
        if live:
            groups.append((name, sub, DEPT_SLUG[name], live))
    n_cats = sum(len(g[3]) for g in groups)
    chips = '<button type="button" class="cf-chip is-on" data-team="">All teams</button>' + "".join(
        f'<button type="button" class="cf-chip" data-team="{slug}">{html.escape(name)}</button>' for name, _, slug, _ in groups)
    cards = []
    for name, sub, slug, live in groups:
        names = [n for _, n, _ in live]
        tools_n = sum(picks.get(sl, {}).get("n", 0) for sl, _, _ in live)
        q = html.escape((name + " " + sub + " " + " ".join(n + " " + sb for _, n, sb in live)).lower())
        preview = ", ".join(names[:3]) + (f" and {len(names) - 3} more" if len(names) > 3 else "")
        cards.append(f'<a class="team-card" href="/{slug}/" data-q="{q}"><span class="tc-ic"><svg viewBox="0 0 24 24" aria-hidden="true">{TEAM_ICONS.get(name, "")}</svg></span>'
                     f'<span class="tc-name">{html.escape(name)}</span><span class="tc-sub">{html.escape(preview)}</span>'
                     f'<span class="tc-meta"><b>{len(live)}</b> {"category" if len(live) == 1 else "categories"} · <b>{tools_n}</b> tools <span aria-hidden="true">→</span></span></a>')
    secs = ['<div class="team-grid">' + "".join(cards) + "</div>"]
    icons = [  # (label, shortlist slug, svg path data) — simple line icons, no brands
        ("CRM", "best-crm-software", '<circle cx="9" cy="8" r="3.2"/><path d="M3.5 19c.8-3.2 3-5 5.5-5s4.7 1.8 5.5 5"/><path d="M16 6.5h4.5M16 10h4.5M17.5 13.5h3"/>'),
        ("Payroll", "best-payroll-software", '<rect x="3" y="6" width="18" height="12" rx="2.5"/><circle cx="12" cy="12" r="2.6"/><path d="M6.5 9.5v5M17.5 9.5v5"/>'),
        ("Email", "best-email-marketing-software", '<rect x="3" y="5.5" width="18" height="13" rx="2.5"/><path d="M4 7l8 6 8-6"/>'),
        ("Projects", "best-project-management-software", '<rect x="4" y="4" width="16" height="16" rx="3"/><path d="M8 9l1.6 1.6L12.5 7.7M8 15l1.6 1.6 2.9-2.9M14.5 9.5H17M14.5 15.5H17"/>'),
        ("Passwords", "best-password-managers-for-business", '<rect x="5" y="10.5" width="14" height="9.5" rx="2.5"/><path d="M8 10.5V8a4 4 0 0 1 8 0v2.5"/><circle cx="12" cy="15.2" r="1.3"/>'),
        ("Analytics", "best-product-analytics-tools", '<path d="M4 20V4M4 20h16"/><path d="M8 16v-4M12 16V8M16 16v-6"/>'),
        ("Help desk", "best-help-desk-software", '<path d="M4.5 13v-1a7.5 7.5 0 0 1 15 0v1"/><rect x="3.5" y="13" width="4" height="6" rx="1.5"/><rect x="16.5" y="13" width="4" height="6" rx="1.5"/>'),
        ("E-signature", "best-e-signature-software", '<path d="M4 17c2.5 0 3-6 5.5-6s1.5 5 4 5 2.5-3 4.5-3"/><path d="M4 20.5h16"/><path d="M15 4.5l3.5 3.5L11 15.5l-4 .5.5-4z"/>'),
        ("Time tracking", "best-time-tracking-software", '<circle cx="12" cy="13" r="7.5"/><path d="M12 9.5V13l2.5 2M10 3h4M18.5 6.5l1.2-1.2"/>'),
    ]
    tiles_v = "".join(f'<a class="mz-tile" href="/tools/{sl}/" style="--d:{i}" title="{lb}"><svg viewBox="0 0 24 24" aria-hidden="true">{d}</svg><span>{lb}</span></a>'
                      for i, (lb, sl, d) in enumerate(icons) if f"/tools/{sl}/" in PAGES)
    return f"""<section class="cats-hero"><div class="wrap cats-hero-grid"><div>
<h1>Every category we review</h1>
<p class="lede">Pick your team to see its software shortlists. Each one ranks tools on published, weighted criteria with prices checked on the vendor's own page.</p>
<div class="cats-stats"><span><b>{n_cats}</b> categories</span><span><b>{n_tools}</b> tools scored</span><span><b>6</b> weighted criteria each</span></div>
<div class="cats-find"><label class="sr-only" for="cf-q">Filter categories</label><input id="cf-q" type="search" placeholder="Find a category, e.g. payroll, chat, contracts" autocomplete="off">
</div>
</div><div class="mosaic" aria-label="Popular categories">{tiles_v}</div></div></section>
<div class="wrap cats-body">{"".join(secs)}
<p class="cats-empty" hidden>No category matches that yet. <a href="/contact/">Tell us what you're looking for</a> and we'll add it to the research queue.</p>
<div class="cats-cta"><div><h2>Missing a category your team buys?</h2><p>Tell us what you're evaluating and we'll add it to the research queue.</p></div><a class="btn" href="/contact/">Suggest a category</a></div>
</div>
<script>(function(){{var q=document.getElementById("cf-q"),cards=[].slice.call(document.querySelectorAll(".team-card")),empty=document.querySelector(".cats-empty");
q.addEventListener("input",function(){{var t=q.value.trim().toLowerCase(),n=0;cards.forEach(function(c){{var ok=!t||c.dataset.q.indexOf(t)>-1;c.hidden=!ok;if(ok)n++}});empty.hidden=n>0}});}})();</script>"""


def home_sections():
    """Home page blocks built from live data: search index, top picks per category, comparisons, trust numbers."""
    picks = dict(TOPPICKS)
    picks["best-crm-software"] = dict(plural="CRM Software", n=len(TOOLS),
                                      top=[(t["name"], URLS[t["id"]], score(t["id"]), PRICING[t["id"]]["price"]) for t in TOOLS[:3]])
    host = lambda u: re.sub(r"^https?://(www\.)?", "", u).split("/")[0]
    cards = []
    for slug in HOME_CATS:
        c = picks.get(slug)
        if not c:
            continue
        (n1, u1, s1, p1), rest = c["top"][0], c["top"][1:]
        others = "".join(f'<li>{_fav(host(u), 20)}<span class="nm">{n}</span><span class="sc">{sc}</span></li>' for n, u, sc, _ in rest)
        cards.append(f'''<a class="pick-card" href="/tools/{slug}/"><span class="pc-cat">{html.escape(c["plural"])}</span>
<div class="pc-top">{_fav(host(u1), 40)}<div><span class="pc-rank">Top pick</span><b>{n1}</b><span class="pc-price">From {html.escape(p1)}</span></div><span class="pc-score"><b>{s1}</b>/100</span></div>
<ul class="pc-rest">{others}</ul><span class="pc-link">Compare all {c["n"]} <span aria-hidden="true">→</span></span></a>''')
    top = '<div class="pick-grid">' + "".join(cards) + "</div>"

    comps = []
    for slug, da, db in HOME_COMPARE:
        pg = PAGES.get(f"/compare/{slug}/")
        if not pg:
            continue
        a_, b_ = pg["title"].split(" (")[0].split(" vs ", 1)
        comps.append(f'<a class="vs-card" href="/compare/{slug}/"><span class="vs-logos">{_fav(da, 32)}{_fav(db, 32)}</span><span class="vs-name">{a_} <i>vs</i> {b_}</span></a>')
    compare = '<div class="vs-grid">' + "".join(comps) + "</div>"

    # trust band: counts come from the data, so they stay true as the site grows
    n_cats = len(picks)
    n_tools = sum(len(c["tools"]) for c in ALLCATS) + len(CONSIDERED)
    chk = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3.5 8.5l3 3 6-7"/></svg>'
    stats = [(f"{n_tools}", "tools scored", f"across {n_cats} categories, each on the same weighted criteria"),
             ("100%", "prices from the source", "every price read from the vendor's own pricing page, with the date shown"),
             ("6", "weighted criteria", "per category, published on every shortlist so you can check the math"),
             ("90", "days, at most", "between price and plan re-checks on every review")]
    rules = [("Scores aren't for sale", "Partners can pay for placement, never for a score or for what we write. Every review says so."),
             ("Show the working", "Each tool's score breaks down criterion by criterion, so you can see why it placed where it did."),
             ("Dated and re-checked", "Every page shows when its prices were last verified, and we correct errors in public.")]
    trust = ('<section class="trust"><div class="wrap"><div class="trust-head"><div><h2>Why buyers trust the shortlist</h2>'
             '<p>Software reviews are easy to fake. Here is what we do differently, in numbers you can check.</p></div>'
             '<div class="trust-links"><a href="/methodology/">How we score</a><a href="/how-we-make-money/">How we make money</a></div></div>'
             '<div class="trust-stats">' + "".join(f'<div class="ts"><span class="ts-n">{n}</span><span class="ts-l">{l}</span><span class="ts-d">{d}</span></div>' for n, l, d in stats) + '</div>'
             '<div class="trust-rules">' + "".join(f'<div class="tr-item"><span class="tr-ic">{chk}</span><div><h3>{h}</h3><p>{t}</p></div></div>' for h, t in rules) + '</div>'
             '</div></section>')

    idx = []
    for path, pg in PAGES.items():
        if path in NOINDEX or path in NO_SITEMAP or not re.match(r"^/(tools|compare|guides)/.+", path):
            continue
        kind = "Comparison" if path.startswith("/compare/") else "Guide" if path.startswith("/guides/") else "Review" if path.endswith("-review/") else "Shortlist"
        idx.append([pg["title"].split(" | ")[0], path, kind])
    chips = "".join(f'<a href="/tools/{sl}/">{n}</a>' for n, sl in HOME_CHIPS)
    search = (f'''<form class="home-search" role="search" action="/reviews/" onsubmit="var a=this.querySelector('.hs-list a');if(a){{location.href=a.href;return false}}">
<label class="sr-only" for="hs-q">Search software, categories and comparisons</label>
<input id="hs-q" type="search" placeholder="Search a tool or category, e.g. payroll, Asana, QuickBooks" autocomplete="off" aria-controls="hs-list">
<button class="btn" type="submit">Search</button>
<div class="hs-list" id="hs-list" role="listbox" hidden></div></form>
<div class="home-chips"><span>Popular:</span>{chips}</div>
<script>(function(){{var D={json.dumps(idx, ensure_ascii=False)};var q=document.getElementById("hs-q"),L=document.getElementById("hs-list");
function esc(s){{return s.replace(/[&<>"]/g,function(c){{return {{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}}[c]}})}}
q.addEventListener("input",function(){{var t=q.value.trim().toLowerCase();if(t.length<2){{L.hidden=true;L.innerHTML="";return}}
var w=t.split(/\\s+/),r=D.filter(function(d){{var s=d[0].toLowerCase();return w.every(function(x){{return s.indexOf(x)>-1}})}});
r.sort(function(a,b){{var o={{Shortlist:0,Comparison:1,Review:2,Guide:3}};return o[a[2]]-o[b[2]]}});
L.innerHTML=r.slice(0,8).map(function(d){{return '<a role="option" href="'+d[1]+'"><span>'+esc(d[0])+'</span><small>'+d[2]+'</small></a>'}}).join("")||'<p class="hs-none">No match. Try a category like CRM or payroll.</p>';L.hidden=false}});
document.addEventListener("click",function(e){{if(!e.target.closest(".home-search"))L.hidden=true}});}})();</script>''')
    PAGES["/best-tools/"]["body"] = PAGES["/best-tools/"]["body"].replace("<!--CATSPAGE-->", categories_page(picks, n_tools))
    b = PAGES["/"]["body"]
    for k, v in (("HOMESEARCH", search), ("HOMETOP", top), ("HOMECOMPARE", compare), ("HOMETRUST", trust)):
        b = b.replace(f"<!--{k}-->", v)
    PAGES["/"]["body"] = b


import hashlib
def min_css(css):
    """Small, safe CSS minifier: drops comments and collapses whitespace (never touches colons, so selectors keep their meaning)."""
    import re as _r
    css = _r.sub(r"/\*.*?\*/", "", css, flags=_r.S)
    css = _r.sub(r"\s+", " ", css)
    css = _r.sub(r"\s*([{};,>])\s*", r"\1", css)
    return css.replace(";}", "}").strip()


CSS_V = hashlib.md5((ROOT / "src" / "site.css").read_bytes()).hexdigest()[:8]


BADGE_FILES = {}
CF_BEACON = ('<script defer src="https://static.cloudflareinsights.com/beacon.min.js" '
             'data-cf-beacon=\'{"token": "c7d69cc877594ab2abc01e1906e9628d"}\'></script>')
BADGE_CODES = []  # (tool, category, rank, embed html) for outreach emails


DEPT_INTRO = {
    "Sales": "The software a sales team runs on: a CRM to track deals, a sales engagement platform for outreach, contact data to find buyers, a dialer to call them and conversation intelligence to learn from every call. Each shortlist below is scored on criteria built for that job, with prices checked against the vendors' own pricing pages.",
    "Projects & operations": "The tools teams use to plan and deliver work: project management for tasks and timelines, time tracking for billable hours, a knowledge base for the documentation everyone relies on and workflow automation to move data between apps without copying it by hand. Each shortlist shows which plan unlocks the features that matter, at real per-seat or usage-based prices.",
    "Customer support": "The software support teams use to answer customers: help desks for ticketing, SLAs and self-service, live chat for real-time conversations, and AI customer service agents that resolve questions on their own. Each shortlist compares channels, AI and what you really pay per agent and per AI resolution.",
    "Finance": "The software that keeps a company's books and spending in order: accounting for bookkeeping and reporting, expense management for cards and receipts, and subscription billing for recurring invoices, usage charges and failed-payment recovery. Each shortlist compares regular prices after introductory discounts end, and what each plan limits.",
    "Marketing": "The software marketing teams use to reach and convert buyers: email marketing for newsletters and automated campaigns, marketing automation for lead nurturing and scoring, webinar software for live and on-demand events, SEO tools, and social media management for scheduling posts and answering comments from one inbox. Each shortlist compares what you pay at the same list or audience size and which plan unlocks the automation you need.",
    "HR & people": "The software HR teams use to hire, pay and manage people: payroll to run pay and file taxes, an HRIS for employee records and time off, an applicant tracking system for hiring, and a learning management system for training. Each shortlist compares what you really pay per employee, including base fees and add-ons, and which plan first includes multi-state payroll, time tracking and HR support.",
    "Engineering & DevOps": "The tools engineering teams use to build, ship and run software: issue tracking for sprints and bugs, CI/CD for builds and deploys, monitoring and logs for production, and testing, code review and feature flags in between. Each shortlist compares what the free tier covers, how pricing scales with users or usage, and which plan unlocks SSO and audit logs.",
    "Data & analytics": "The software teams use to collect, move and understand their data: business intelligence for dashboards, product and web analytics for user behavior, ETL tools and data warehouses for pipelines, and customer data platforms for unified profiles. Each shortlist explains how pricing scales with usage, seats or data volume.",
    "Collaboration": "The tools teams use to work together every day: video conferencing, team chat, online whiteboards, document management, e-signature and file sharing. Each shortlist compares free plan limits, per-user prices and the admin and security controls bigger companies need.",
    "Legal & compliance": "The software legal, security and operations teams use to manage contracts, risk and privacy: contract management, compliance automation for SOC 2 and ISO 27001, privacy management and policy management. Each shortlist explains what's included and how vendors price.",
    "IT & security": "The software IT teams use to secure and support people and systems: a password manager for shared logins and access policies, MDM software to enroll, configure and wipe laptops and phones, ITSM software for service requests, incidents, changes and IT assets, incident management software for on-call paging, outage response and postmortems, and bot management software to filter scrapers, credential-stuffing bots and AI crawlers. Each shortlist compares which plan first includes what IT asks for, such as SSO and provisioning in a password manager, Windows and Mac coverage in an MDM tool, change management and a CMDB in a service desk, on-call and status pages in an incident tool, or AI crawler controls in a bot tool, at published prices where vendors list them.",
}
HUB_URLS = []


DEPT_TITLE = {"Sales": "Sales Software", "Projects & operations": "Project & Operations Software", "Customer support": "Customer Support Software",
              "Finance": "Finance & Accounting Software", "Marketing": "Marketing Software", "HR & people": "HR Software", "IT & security": "IT & Security Software",
              "Engineering & DevOps": "Engineering & DevOps Software", "Data & analytics": "Data & Analytics Software",
              "Collaboration": "Collaboration Software", "Legal & compliance": "Legal & Compliance Software"}


def _catname(name):
    if not name.endswith(("s", "Software")):
        name += " Tools"
    return " ".join(w if (w.isupper() and len(w) > 1) or w in ("DevOps",) else w.lower() for w in name.split())


TEAM_ICONS = {
    "Sales": '<path d="M4 19V9M10 19V5M16 19v-7M3 19.5h18"/><path d="M14 6l3-2.5L20 6"/>',
    "Marketing": '<path d="M4 10v4l3 .5 2 5h2.5l-1.5-4.6L19 18V6L7 9.5z"/>',
    "Projects & operations": '<rect x="4" y="4" width="16" height="16" rx="3"/><path d="M8 9l1.6 1.6L12.5 7.7M8 15l1.6 1.6 2.9-2.9M14.5 9.5H17M14.5 15.5H17"/>',
    "Customer support": '<path d="M4.5 13v-1a7.5 7.5 0 0 1 15 0v1"/><rect x="3.5" y="13" width="4" height="6" rx="1.5"/><rect x="16.5" y="13" width="4" height="6" rx="1.5"/>',
    "HR & people": '<circle cx="9" cy="8.5" r="3"/><path d="M3.5 19c.7-3 2.8-4.8 5.5-4.8s4.8 1.8 5.5 4.8"/><circle cx="17" cy="9.5" r="2.3"/><path d="M15.5 14.4c2.4-.3 4.3 1.2 5 4.1"/>',
    "Finance": '<rect x="3" y="6" width="18" height="12" rx="2.5"/><circle cx="12" cy="12" r="2.6"/><path d="M6.5 9.5v5M17.5 9.5v5"/>',
    "IT & security": '<path d="M12 3.5l7 2.8v5.2c0 4.4-3 7.8-7 9-4-1.2-7-4.6-7-9V6.3z"/><path d="M9 12l2.2 2.2L15.5 10"/>',
    "Engineering & DevOps": '<path d="M8.5 8L4.5 12l4 4M15.5 8l4 4-4 4M13.5 5.5l-3 13"/>',
    "Data & analytics": '<path d="M4 20V4M4 20h16"/><path d="M8 16v-4M12 16V8M16 16v-6"/>',
    "Collaboration": '<path d="M4 6.5h11a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2H9l-4 3v-3H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2z"/><path d="M19 9.5h1a2 2 0 0 1 2 2v4.5a2 2 0 0 1-2 2v2.5l-3-2.5h-4"/>',
    "Legal & compliance": '<path d="M12 4v16M7 20h10M5 7h14"/><path d="M5 7l-2.5 6a2.8 2.8 0 0 0 5 0zM19 7l-2.5 6a2.8 2.8 0 0 0 5 0z"/>',
}


def dept_hubs():
    top = {u: (n, v, cnt) for _, n, v, u, cnt in SCOREBOARD}
    top["/tools/best-crm-software/"] = (TOOLS[0]["name"], score(TOOLS[0]["id"]), len(CONSIDERED))
    CLUSTER.setdefault("best-crm-software", [])
    CLUSTER["best-crm-software"] = [(u, t, k) for u, t, _, k in CRM_PAGES if u != "/tools/best-crm-software/"] + CLUSTER["best-crm-software"]
    for dname, dsub, cats in DEPTS:
        live = [c for c in cats if c[3]]
        if not live:
            continue
        hub = f"/{DEPT_SLUG[dname]}/"
        HUB_URLS.append(hub)
        if len(live) < 2:
            NOINDEX.add(hub)  # a hub with one shortlist is mostly template; index it once it has two or more
        title = DEPT_TITLE[dname]
        label = (title[0] + title[1:].lower().replace("hr ", "HR ").replace("it ", "IT ").replace("devops", "DevOps")).replace("It & ", "IT & ")
        items, cards, faqs = [], [], []
        n_tools = 0
        host = lambda u: re.sub(r"^https?://(www\\.)?", "", u).split("/")[0]
        for slug, name, sub, _ in live:
            url = f"/tools/{slug}/"
            tn, tv, cnt = top[url]
            n_tools += cnt
            items.append((tn, tv, f"our top pick for {_catname(name)}"))
            tp = TOPPICKS.get(slug) if slug != "best-crm-software" else dict(top=[(t["name"], URLS[t["id"]], score(t["id"]), PRICING[t["id"]]["price"]) for t in TOOLS[:3]])
            head = rest = ""
            if tp and tp.get("top"):
                (n1, u1, s1, p1), others = tp["top"][0], tp["top"][1:]
                head = (f'<div class="pc-top">{_fav(host(u1), 40)}<div><span class="pc-rank">Top pick</span><b>{n1}</b><span class="pc-price">From {html.escape(p1)}</span></div>'
                        f'<span class="pc-score"><b>{s1}</b>/100</span></div>')
                rest = '<ul class="pc-rest">' + "".join(f'<li>{_fav(host(u), 20)}<span class="nm">{n}</span><span class="sc">{sc}</span></li>' for n, u, sc, _ in others) + "</ul>"
            sup = "".join(f'<a href="{u}">{t}</a>' for u, t, k in CLUSTER.get(slug, [])[:4])
            cards.append(f'<article class="hub-card"><div class="hc-head"><h3><a href="{url}">Best {_catname(name)}</a></h3><p>{sub}</p></div>{head}{rest}'
                         + (f'<div class="hc-more">{sup}</div>' if sup else '') + f'<a class="pc-link" href="{url}">Compare all {cnt} <span aria-hidden="true">→</span></a></article>')
            faqs.append((f"What is the best {_catname(name)}?" if name.endswith("Software") else f"What are the best {_catname(name)}?",
                         f"{tn} ranks first of the {cnt} {_catname(name)} we scored, at {tv}/100."))
        faqs.append((f"How does Vettlo rank {label.lower()}?", f"Each of the {len([c for c in cats if c[3]])} categories on this page has its own weighted criteria, listed on its shortlist. Tools get a 0 to 5 rating per criterion, converted to a score out of 100. Vendors cannot pay for a score. Partner compensation may affect which products we include and where they appear. See our methodology page for details."))
        h1 = f"Best {title} in {YEAR}"
        dl = dname.lower().replace('hr &', 'HR &').replace('it &', 'IT &').replace('devops', 'DevOps')
        body = f"""<section class="cats-hero hub-hero"><div class="wrap">
<nav class="crumbs" aria-label="Breadcrumb"><a href="/">Home</a> / <a href="/best-tools/">Categories</a> / {dname}</nav>
<div class="hub-hero-grid"><div><h1>{h1}</h1><p class="lede">{DEPT_INTRO[dname]}</p>
<div class="cats-stats"><span><b>{len(live)}</b> {"category" if len(live) == 1 else "categories"}</span><span><b>{n_tools}</b> tools scored</span><span><b>6</b> weighted criteria each</span></div></div>
<div class="hub-emblem" aria-hidden="true"><svg viewBox="0 0 24 24">{TEAM_ICONS.get(dname, "")}</svg></div></div>
</div></section>
<div class="wrap hub-body">
{answer_box(f"Our top picks across {len(live)} {dl} categor{'y' if len(live) == 1 else 'ies'}, from shortlists scored on published criteria:", items)}
<section><h2>{dname} software categories</h2><div class="hub-cards">{"".join(cards)}</div></section>
<section id="faq" class="hub-faq"><h2>{label} FAQ</h2><div>{"".join(f'<details class="faq"><summary>{q}</summary><p>{a}</p></details>' for q, a in faqs)}</div></section>
<div class="cats-cta"><div><h2>Looking for another team's tools?</h2><p>Browse every team and category we review.</p></div><a class="btn" href="/best-tools/">All categories</a></div>
</div>
{newsletter()}"""
        ld = [{"@context": "https://schema.org", "@type": "CollectionPage", "name": h1, "url": DOMAIN + hub,
               "mainEntity": {"@type": "ItemList", "itemListElement": [{"@type": "ListItem", "position": i, "url": f"{DOMAIN}/tools/{c[0]}/", "name": f"Best {_catname(c[1])}"} for i, c in enumerate(live, 1)]}},
              {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs]},
              {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
                  {"@type": "ListItem", "position": 1, "name": "Home", "item": DOMAIN + "/"},
                  {"@type": "ListItem", "position": 2, "name": "Categories", "item": DOMAIN + "/best-tools/"},
                  {"@type": "ListItem", "position": 3, "name": dname, "item": DOMAIN + hub}]}]
        page(hub, fit_title(f"Best {title} ({YEAR}): Shortlists by Category | Vettlo", f"Best {title} ({YEAR}): Top Picks | Vettlo", f"Best {title} ({YEAR}) | Vettlo"),
             f"The best {label.lower()} by category, with our top-ranked tool in each, scored on published criteria and checked against vendor pricing pages.",
             body, cur="/best-tools/", jsonld=ld)
        # "More in this department" block on each category page in the department
        for slug, name, _, _ in live:
            url = f"/tools/{slug}/"
            others = [c for c in live if c[0] != slug]
            lis = "".join(f'<li><a href="/tools/{c[0]}/">Best {_catname(c[1])}</a>: top pick {top[f"/tools/{c[0]}/"][0]} ({top[f"/tools/{c[0]}/"][1]}/100)</li>' for c in others)
            lab = label.lower().replace('hr ', 'HR ').replace('it &', 'IT &').replace('devops', 'DevOps')
            block = (f'<section class="prose"><h2>More {lab}</h2><ul>{lis}<li><a href="{hub}">All {lab}</a></li></ul></section>\n')
            b = PAGES[url]["body"]
            i = b.find('<section class="author-box">')
            if i > 0:
                PAGES[url]["body"] = b[:i] + block + b[i:]


def link_compares():
    for path, pg in PAGES.items():
        for slug, items in COMPARES.items():
            tag = f"<!--COMPARES:{slug}-->"
            if tag in pg["body"]:
                pg["body"] = pg["body"].replace(tag, "".join(f'<li><a href="{u}">{t}</a></li>' for u, t in items))
            ctag = f"<!--CMPLINKS:{slug}-->"
            if ctag in pg["body"]:
                pg["body"] = pg["body"].replace(ctag, "".join(f'<a href="{u}">{t} →</a> ' for u, t in items))
        pg["body"] = re.sub(r"<!--(COMPARES|CMPLINKS):[^>]*-->", "", pg["body"])
        pg["body"] = pg["body"].replace('<p class="small"></p>', '')


PRICE_CSV = ""


def price_index():
    """/software-price-index/: every ranked tool's verified starting price in one place, plus the price changes we recorded."""
    global PRICE_CSV
    import csv, io
    upd = json.load(open(ROOT / "data" / "updates.json"))
    chg = json.load(open(ROOT / "data" / "price_changes.json"))["changes"]
    dept_of = {c[0]: d for d, _, cs in DEPTS for c in cs}
    by_slug = {c["slug"]: c for c in ALLCATS}

    def checked(slug):
        iso = (upd.get(f"/tools/{slug}/") or {}).get("checked")
        if not iso and slug in by_slug:
            try: iso = _dt.datetime.strptime(by_slug[slug]["checked"], "%b %d, %Y").date().isoformat()
            except Exception: iso = None
        return iso

    def fmt(iso):
        return _dt.date.fromisoformat(iso).strftime("%b %-d, %Y") if iso else "–"

    def has_price(p):
        return p[:1] in "$€£" or p.startswith("From ") or p.lower().startswith("free") or "%" in p

    def free_plan(price, trial):
        return "free plan" in trial.lower() or price.lower().startswith(("free", "$0"))

    rows, groups = [], {}
    for slug, pr in PRICEROWS.items():
        name = next((c[1] for c in CATS if c[0] == slug), pr["plural"])
        dept = dept_of.get(slug, "Other")
        iso = checked(slug)
        for tool, price, note, trial, anchor in pr["rows"]:
            r = dict(dept=dept, cat=name, slug=slug, tool=tool, price=price, note=note, trial=trial, checked=iso, url=f"/tools/{slug}/{anchor}")
            rows.append(r)
            groups.setdefault(dept, {}).setdefault((name, slug, iso), []).append(r)

    tools = {r["tool"] for r in rows}
    n_pub = sum(1 for r in rows if has_price(r["price"]))
    n_free = sum(1 for r in rows if free_plan(r["price"], r["trial"]))
    n_quote = len(rows) - n_pub
    latest = max((r["checked"] for r in rows if r["checked"]), default=None)
    kinds = {k: sum(1 for c in chg if c["kind"] == k) for k in ("increase", "decrease", "quote", "restructure", "promotion")}
    since = fmt(min(c["date"] for c in chg)) if chg else ""
    pct = lambda n: f"{round(100 * n / len(rows))}%"

    label = {"increase": "Price increase", "decrease": "Price cut", "quote": "Moved to custom quote", "restructure": "New pricing model", "promotion": "Offer changed"}
    chg_rows = "".join(f'<tr><td>{fmt(c["date"])}</td><td><b>{c["vendor"]}</b><br><span class="small muted">{c["plan"]}</span></td><td>{c["old"]}</td><td>{c["new"]}</td>'
                       f'<td>{label[c["kind"]]}</td><td><a href="{c["page"]}">Details</a></td></tr>' for c in chg)
    order = [d for d, _, _ in DEPTS if d in groups] + [d for d in groups if d not in [x for x, _, _ in DEPTS]]
    sections = ""
    for dept in order:
        cats = ""
        for (name, slug, iso), rs in sorted(groups[dept].items(), key=lambda kv: kv[0][0]):
            trs = "".join(f'<tr><td><a href="{r["url"]}">{r["tool"]}</a></td><td><b>{r["price"]}</b><br><span class="small muted">{r["note"]}</span></td><td>{r["trial"]}</td></tr>' for r in rs)
            cats += (f'<details class="pi-cat"><summary><b>{name}</b> <span class="muted small">{len(rs)} tools · checked {fmt(iso)}</span></summary>'
                     f'<div class="table-wrap"><table><thead><tr><th>Tool</th><th>Starting price</th><th>Free plan / trial</th></tr></thead><tbody>{trs}</tbody></table></div>'
                     f'<p class="small"><a href="/tools/{slug}/">Full {name.lower()} comparison →</a></p></details>')
        sections += f'<h3>{dept}</h3>{cats}'

    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["department", "category", "tool", "starting_price", "price_note", "free_plan_or_trial", "last_checked", "vettlo_url"])
    for r in rows:
        w.writerow([r["dept"], r["cat"], r["tool"], r["price"], r["note"], r["trial"], r["checked"] or "", DOMAIN + r["url"]])
    PRICE_CSV = buf.getvalue()

    url = "/software-price-index/"
    h1 = "Business Software Price Index"
    faqs = [
        ("Where do these prices come from?", "From each vendor's own public pricing page, checked on the date shown for each category. We list the lowest plan that includes the features the category is about, billed annually where the vendor shows an annual price. We don't use prices from resellers, press releases or sales calls."),
        ("How often is the index updated?", f"Categories are re-checked on a rolling schedule, so each one shows its own check date. The most recent check in this index was {fmt(latest)}. When a vendor changes a price, the change is added to the table of recorded price changes."),
        ("Can I use this data?", f'Yes. You can quote or republish the figures with a link to this page as the source. The full table is available as a <a href="/data/software-prices.csv">CSV file</a>.'),
        ("Why do some tools show no price?", "Some vendors only sell by custom quote. We show what their pricing page says rather than estimating a price."),
    ]
    body = f"""<div class="wrap"><div class="page-head"><span class="eyebrow">Data</span><h1>{h1}</h1>
<p>Starting prices for {len(tools)} business software tools across {len(PRICEROWS)} categories, each checked on the vendor's own pricing page, plus every price change we've recorded since {since}.</p></div>
{byline(url, "2026-12-22", latest or "2026-12-22")}
<section class="prose"><h2>Key figures</h2>
<ul>
<li><b>{pct(n_pub)}</b> of the {len(rows)} tool listings publish a price on the vendor's website (a plan price or a share of payment volume); the other {n_quote} sell by custom quote only.</li>
<li><b>{pct(n_free)}</b> offer a free plan.</li>
<li>Since {since} we've recorded <b>{len(chg)}</b> price changes: {kinds["increase"]} increases, {kinds["decrease"]} price cuts, {kinds["quote"]} moves to custom-quote pricing, {kinds["restructure"]} new pricing model and {kinds["promotion"]} change to a new-customer offer.</li>
</ul>
<p class="small muted">Figures from this page as of {fmt(latest)}. Counts are per listing, so a tool that appears in two categories is counted twice.</p></section>
<section class="prose" id="changes"><h2>Recorded price changes</h2>
<p>Changes we found when re-checking vendor pricing pages, newest first. The old price is the one we had verified before.</p></section>
<div class="table-wrap"><table><thead><tr><th>Date found</th><th>Vendor and plan</th><th>Before</th><th>After</th><th>Change</th><th></th></tr></thead><tbody>{chg_rows}</tbody></table></div>
<section class="prose" id="prices"><h2>Starting prices by category</h2>
<p>The lowest plan that includes what each category is about, from each vendor's pricing page. Open a category to see its tools. <a href="/data/software-prices.csv">Download all prices as CSV</a>.</p>
{sections}</section>
<section class="prose" id="method"><h2>How we collect prices</h2>
<p>We read each vendor's public pricing page and record the plan, its price, the billing basis and any free plan or trial. Prices are in US dollars unless the vendor only shows another currency, and exclude tax. We don't estimate prices that vendors don't publish. See our <a href="/methodology/">methodology</a> for how we choose tools and score them; a sponsored position on a list never changes a tool's price data or score.</p>
<p><b>How to cite:</b> Vettlo, "{h1}", {fmt(latest)}, {DOMAIN}{url}</p></section>
<section class="prose"><h2>FAQ</h2>{"".join(f'<details class="faq"><summary>{q}</summary><p>{a}</p></details>' for q, a in faqs)}</section>
</div>"""
    ld = [
        {"@context": "https://schema.org", "@type": "Dataset", "name": h1, "url": DOMAIN + url,
         "description": f"Verified starting prices for {len(tools)} business software tools in {len(PRICEROWS)} categories, from each vendor's own pricing page, plus recorded price changes.",
         "creator": {"@type": "Organization", "name": "Vettlo", "url": DOMAIN}, "dateModified": latest,
         "isAccessibleForFree": True, "license": DOMAIN + "/terms/",
         "distribution": [{"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": DOMAIN + "/data/software-prices.csv"}]},
        {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": re.sub(r"<[^>]+>", "", a)}} for q, a in faqs]},
    ]
    page(url, f"Business Software Price Index ({_dt.date.fromisoformat(latest).strftime('%B %Y')}) | Vettlo",
         f"Verified starting prices for {len(tools)} business software tools in {len(PRICEROWS)} categories, plus every price change we've recorded. Free to cite, with a CSV download.",
         body, jsonld=ld)


def build():
    link_compares()
    insert_review_links()
    _crm = PAGES["/tools/best-crm-software/"]
    CLUSTER.setdefault("best-crm-software", []).insert(0, ("/tools/best-crm-for-small-business/", "Best CRM software for small businesses", "Shortlist"))
    _rel = "".join(f'<li><a href="{u}">{t}</a></li>' for u, t, k in CLUSTER.get("best-crm-software", []))
    _i = _crm["body"].find('<section class="author-box">')
    if _rel and _i > 0 and "<h2>Related</h2>" not in _crm["body"]:
        _crm["body"] = _crm["body"][:_i] + f'<section class="prose"><h2>Related</h2><ul>{_rel}</ul></section>\n' + _crm["body"][_i:]
    PRICEROWS["best-crm-software"] = dict(noun="CRMs", plural="CRM Software", others=[("Copper", "CRM that works inside Google Workspace, built for service businesses such as agencies and consultancies."), ("Insightly", "CRM for growing businesses with lead scoring, marketing campaigns and support tickets."), ("Nutshell", "Sales CRM with built-in email marketing for small businesses."), ("Capsule", "Simple CRM for managing contacts, pipelines, projects and tasks."), ("Salesflare", "Sales CRM for small B2B teams that fills in contact records and logs conversations automatically."), ("Microsoft Dynamics 365 Sales", "AI-driven CRM from Microsoft for managing pipelines and deals.")], rows=[(SHORT[t["id"]], PRICING[t["id"]]["price"], PRICING[t["id"]]["note"], PRICING[t["id"]]["trial"], "#" + t["id"]) for t in TOOLS])
    dept_hubs()
    guides_index()
    link_guides()
    fill_explainers()
    price_index()
    for _t in TOOLS + [t for t in CONSIDERED if t not in TOOLS]:
        LOGOS[_t["name"]] = URLS[_t["id"]]; LOGOS[SHORT[_t["id"]]] = URLS[_t["id"]]
    add_logos()
    reviews_page()
    badges_page()
    scoreboard()
    if CATEGORY_PAGES:
        cards = "".join(f'<a class="card" href="{u}"><span class="label">{k}</span><h3>{t}</h3><p class="muted small">{b}</p></a>' for u, t, b, k in CATEGORY_PAGES)
        pass
    if DIST.exists():
        shutil.rmtree(DIST)
    site, prev = DIST / "site", DIST / "preview"
    for d in (site, prev):
        (d / "assets").mkdir(parents=True)
        (d / "assets" / "site.css").write_text(min_css((ROOT / "src" / "site.css").read_text()))
        (d / "assets" / "fonts").mkdir()
        for _f in (ROOT / "src" / "fonts").iterdir():
            shutil.copy(_f, d / "assets" / "fonts" / _f.name)
        (d / "badges").mkdir(exist_ok=True)
        for fn, svg in BADGE_FILES.items():
            (d / "badges" / fn).write_text(svg)
        shutil.copy(ROOT / "src" / "og.png", d / "assets" / "og.png")
        (d / "assets" / "covers").mkdir(exist_ok=True)
        for _slug, _svg in COVERS.items():
            (d / "assets" / "covers" / f"{_slug}.svg").write_text(_svg)
        if (ROOT / "src" / "covers").exists():
            for _png in (ROOT / "src" / "covers").glob("*.png"):
                shutil.copy(_png, d / "assets" / "covers" / _png.name)
        for fn in ("favicon.ico", "apple-touch-icon.png", "icon-192.png"):
            shutil.copy(ROOT / "src" / fn, d / fn)
        # web app manifest: gives browsers and search engines a clear, crawlable site icon and name
        (d / "site.webmanifest").write_text(json.dumps({"name": "Vettlo", "short_name": "Vettlo", "start_url": "/",
            "display": "browser", "background_color": "#ffffff", "theme_color": "#0b827f",
            "icons": [{"src": "/icon-192.png", "sizes": "192x192", "type": "image/png"},
                      {"src": "/apple-touch-icon.png", "sizes": "180x180", "type": "image/png"},
                      {"src": "/assets/logo.svg", "sizes": "any", "type": "image/svg+xml"}]}))
        shutil.copy(ROOT / "src" / "portal-client.js", d / "assets" / "portal.js")
        (d / "data").mkdir(exist_ok=True)
        _cats = [{"slug": "best-crm-software", "name": "CRM Software", "dept": "Sales", "tools": [{"id": t["id"], "name": t["name"]} for t in CONSIDERED]}]
        _cats += [{"slug": c["slug"], "name": c["plural"], "dept": DEPT_OF[c["slug"]][0], "tools": [{"id": k, "name": t["name"]} for k, t in c["tools"].items()]} for c in ALLCATS]
        # pages where vendors can buy positions: each category shortlist and its alternatives pages
        import re as _re
        _h1 = lambda body: _re.sub(r"<[^>]+>", "", (_re.search(r"<h1[^>]*>(.*?)</h1>", body, _re.S) or [None, ""])[1]).strip()
        for c in _cats:
            sl = "/tools/" + c["slug"] + "/"
            c["pages"] = [{"url": sl, "title": _h1(PAGES[sl]["body"]) if sl in PAGES else c["name"], "kind": "shortlist"}]
            ids = {t["id"] for t in c["tools"]}
            names = {t["name"]: t["id"] for t in c["tools"]}
            for url, pg in sorted(PAGES.items()):
                if not _re.fullmatch(r"/tools/best-.+-alternatives/", url) or "noindex" in str(pg.get("robots", "")):
                    continue
                arts = set(_re.findall(r'<article class="tool" id="([^"]+)"', pg["body"]))
                ref = _re.search(r'<tr class="ref"><td><b>(.*?)</b>', pg["body"])
                if arts and arts <= ids:
                    c["pages"].append({"url": url, "title": _h1(pg["body"]), "kind": "alternatives", "exclude": names.get(ref.group(1)) if ref else None})
        (d / "data" / "categories.json").write_text(json.dumps(_cats))
        (d / "data" / "software-prices.csv").write_text(PRICE_CSV)
        # retired URLs -> where their content now lives (served as 301s by src/worker.js)
        (d / "data" / "redirects.json").write_text((ROOT / "data" / "redirects.json").read_text() if (ROOT / "data" / "redirects.json").exists() else "{}")
        (d / "assets" / "logo.svg").write_text(LOGO.replace('aria-hidden="true"', 'xmlns="http://www.w3.org/2000/svg"').replace("var(--brand-ink)", "#ffffff").replace("var(--brand)", "#0b827f"))
    for path, p in PAGES.items():
        rel = out_file(path)
        # deploy version
        doc = (f'<!doctype html><html lang="{p.get("lang", "en")}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">'
               f'{head_block(path, p, "/assets/site.css?v=" + CSS_V)}</head><body>{body_block(p, path)}{CF_BEACON}</body></html>')
        f = site / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(doc)
        # preview version
        if path == "/":
            pdoc = f'<title>Vettlo Site Preview</title>{FONTS}<link rel="stylesheet" href="assets/site.css">{body_block(p, path)}'
        else:
            pdoc = (f'<!doctype html><html lang="{p.get("lang", "en")}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">'
                    f'<title>{p["title"]}</title>{FONTS}<link rel="stylesheet" href="/assets/site.css?v={CSS_V}"></head><body>{body_block(p, path)}</body></html>')
        pdoc = relativize(pdoc, path, rel)
        g = prev / rel
        g.parent.mkdir(parents=True, exist_ok=True)
        g.write_text(pdoc)

    lastmod = {"/compare/hubspot-vs-pipedrive/": "2026-10-14", "/tools/best-pipedrive-alternatives/": "2026-10-14", "/tools/best-hubspot-alternatives/": "2026-10-14", "/tools/best-crm-for-small-business/": "2026-10-14", "/team/": "2026-10-14", "/privacy/": "2026-10-14", "/terms/": "2026-10-14", "/": "2026-10-14"}
    for u, *_ in CATEGORY_PAGES:
        lastmod.setdefault(u, "2026-10-14")
    for u, pg in PAGES.items():
        for j in pg["jsonld"]:
            if isinstance(j, dict) and j.get("dateModified"):
                lastmod[u] = max(lastmod.get(u, ""), j["dateModified"])
    newest = max(lastmod.values())
    for u in ("/", "/best-tools/", "/reviews/", *HUB_URLS):
        lastmod[u] = newest
    urls = "".join(f"<url><loc>{DOMAIN}{p}</loc><lastmod>{lastmod.get(p, UPDATED)}</lastmod></url>" for p in PAGES if p not in NO_SITEMAP and p not in NOINDEX)
    (site / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>')
    (site / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {DOMAIN}/sitemap.xml\n")
    (site / "llms.txt").write_text(f"""# Vettlo

> Vettlo is a publication that reviews business software for every team: sales, marketing, projects and operations, customer support, HR, finance, and IT and security. Plans, limits and prices are checked against each vendor's own pricing pages and documentation, and user sentiment against verified G2 reviews.

Scores are editorial only and based on published, weighted criteria per category. Vendors cannot pay for a score or review wording. Partner compensation may affect which products we include and where they appear. Reviews are re-verified every 90 days.

## Data
- [Business Software Price Index]({DOMAIN}/software-price-index/): verified starting prices for every ranked tool, by category, plus recorded price changes ([CSV]({DOMAIN}/data/software-prices.csv))

## Reviews
- [Best CRM Software for Sales Teams]({DOMAIN}/tools/best-crm-software/): shortlist of {len(TOOLS)} CRMs scored on pipeline management, automation, reporting, integrations, usability and value
- [HubSpot vs Pipedrive]({DOMAIN}/compare/hubspot-vs-pipedrive/): list prices, plan features and year-one cost for a 10-rep team
- [Best Pipedrive alternatives]({DOMAIN}/tools/best-pipedrive-alternatives/): 6 CRMs for teams leaving Pipedrive, with what you gain and give up
- [Best HubSpot alternatives]({DOMAIN}/tools/best-hubspot-alternatives/): 6 CRMs for teams leaving HubSpot Sales Hub
{"".join(f"- [{t}]({DOMAIN}{u}): {b}" + chr(10) for u, t, b, k in CATEGORY_PAGES)}- [All categories]({DOMAIN}/best-tools/)

## Guides
{"".join(f"- [{t}]({DOMAIN}{u}): {c}" + chr(10) for u, t, c, *_r in GUIDES)}- [All guides]({DOMAIN}/guides/)

## Trust
- [Review methodology]({DOMAIN}/methodology/)
- [How we make money]({DOMAIN}/how-we-make-money/)
- [About Vettlo]({DOMAIN}/about/)
- [Editorial team]({DOMAIN}/team/)
""")
    (site / f"{INDEXNOW_KEY}.txt").write_text(INDEXNOW_KEY)
    # Yandex Webmaster ownership verification (file method)
    (site / "yandex_5f475d4efe20ffdc.html").write_text('<html>\n    <head>\n        <meta http-equiv="Content-Type" content="text/html; charset=UTF-8">\n    </head>\n    <body>Verification: 5f475d4efe20ffdc</body>\n</html>\n')
    (site / "_redirects").write_text("/author/editor/ /team/ 301\n/author/editor /team/ 301\n/topics/ /reviews/ 301\n/topics /reviews/ 301\n/advertise/ /vendors/ 301\n/advertise /vendors/ 301\n/editorial-standards/ /methodology/#standards 301\n/editorial-standards /methodology/#standards 301\n")
    (site / ".well-known").mkdir(exist_ok=True)
    (site / ".well-known" / "security.txt").write_text("Contact: https://vettlo.com/contact/\nExpires: 2027-11-17T00:00:00.000Z\nPreferred-Languages: en, tr\nCanonical: https://vettlo.com/.well-known/security.txt\n")
    # security headers for every static file (the Worker adds the same ones to the responses it builds itself)
    # Versioned files (site.css?v=hash, fonts renamed on change) can sit in browser and edge caches for a year.
    (site / "_headers").write_text("/*\n" + "".join(f"  {k}: {v}\n" for k, v in SECURITY_HEADERS.items()) + ("  X-Robots-Tag: noindex, nofollow\n" if PRELAUNCH_NOINDEX else "")
        + "\n/assets/site.css\n  Cache-Control: public, max-age=31536000, immutable\n"
        + "\n/assets/fonts/*\n  Cache-Control: public, max-age=31536000, immutable\n  Access-Control-Allow-Origin: *\n")
    pub = ROOT / "public"
    if pub.exists():
        shutil.rmtree(pub)
    shutil.copytree(site, pub)
    print("pages:", len(PAGES))


if __name__ == "__main__":
    build()
