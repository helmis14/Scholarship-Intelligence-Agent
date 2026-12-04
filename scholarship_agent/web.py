"""HTTP JSON API for the multi-user service (round 46), standard library only.

    python3 -m scholarship_agent serve --host 127.0.0.1 --port 8765

Run it behind a reverse proxy that terminates HTTPS (Caddy, nginx); it binds to 127.0.0.1 unless
SCHOLAR_ALLOW_PUBLIC_BIND=1. Set SCHOLAR_HTTPS=1 behind HTTPS (adds Strict-Transport-Security) and
SCHOLAR_TRUST_PROXY=1 only when the proxy sets X-Forwarded-For (used for rate limits). SCHOLAR_CORS_ORIGINS lists the
web front ends allowed to call the API (comma separated; none by default).

The web front end (webui/: search, scholarship cards with quotations, sign-up, profile, matches, applications,
account) is served at / with a same-origin content security policy. Public routes read the catalog; account and
applicant routes need `Authorization: Bearer <token>` from
/auth/register or /auth/login, and only ever see the caller's own profile. Discovery, ingestion and operator routes are
not exposed here (they stay on the command line). Request bodies are JSON, at most 1 MB.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import os
import re
import sys
import threading
import time
import uuid
from datetime import date, datetime, timezone
from collections import defaultdict, deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Callable, Optional
from urllib.parse import parse_qs, unquote, urlsplit

from . import site
from .accounts import Accounts, AuthError, ConfirmMismatch, PasswordMismatch
from .supabase_auth import AuthUnavailable, SupabaseAuth
from .service import NotFound, ProfileMissing, ScholarshipService
from .store import Store
from .tracker import TransitionError

PREFIX = "/api/v1"
UI = Path(__file__).resolve().parent / "webui"
LEGAL = Path(__file__).resolve().parents[1] / "docs" / "scholarship-agent" / "legal"
STATIC = {"/": (UI / "index.html", "text/html; charset=utf-8"), "/index.html": (UI / "index.html", "text/html; charset=utf-8"),
          "/static/app.js": (UI / "app.js", "text/javascript; charset=utf-8"),
          "/static/app.css": (UI / "app.css", "text/css; charset=utf-8"),
          }
LEGAL_PAGES = {"/legal/terms": (LEGAL / "TERMS_DRAFT.md", "Syarat layanan"),
               "/legal/privacy": (LEGAL / "PRIVACY_NOTICE_DRAFT.md", "Pemberitahuan privasi")}
# round 47: the site's strings, one file per language (English is the source; see webui/i18n/en.json)
STATIC.update({f"/static/i18n/{f.name}": (f, "application/json; charset=utf-8") for f in sorted((UI / "i18n").glob("*.json"))})
# the calling codes and number lengths the phone field uses (webui/data/phone.json)
STATIC.update({f"/static/data/{f.name}": (f, "application/json; charset=utf-8") for f in sorted((UI / "data").glob("*.json"))})
UI_CSP = ("default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; "
          "font-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
MAX_BODY = 1024 * 1024

# ---------------------------------------------------------------- round 51: pages search engines can read
# The site itself is one page that draws everything in the browser (#/o/<id>), which search engines do not index. Each
# listed programme also has a plain page at /p/<id> with its facts, description and a link into the site, listed in
# /sitemap.xml. The legal texts are served as pages too, with the operator's details filled in from the environment.

PUBLIC_IDS = re.compile(r"^/p/(?:[a-z0-9-]{0,80}--)?(sch_[0-9a-f]{6,40})/?$")
OPERATOR_FIELDS = {"[Operator name]": "SCHOLAR_OPERATOR_NAME", "[Nama operator]": "SCHOLAR_OPERATOR_NAME",
                   "[address]": "SCHOLAR_OPERATOR_ADDRESS", "[alamat]": "SCHOLAR_OPERATOR_ADDRESS",
                   "[contact e-mail]": "SCHOLAR_CONTACT_EMAIL", "[e-mail kontak]": "SCHOLAR_CONTACT_EMAIL",
                   "[takedown e-mail]": "SCHOLAR_TAKEDOWN_EMAIL", "[e-mail penghapusan]": "SCHOLAR_TAKEDOWN_EMAIL",
                   "[privacy e-mail]": "SCHOLAR_PRIVACY_EMAIL", "[e-mail privasi]": "SCHOLAR_PRIVACY_EMAIL"}


def _labels() -> dict:
    try:
        return json.loads((UI / "i18n" / "id.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def public_base(headers, https: bool) -> str:
    return (os.environ.get("SCHOLAR_PUBLIC_URL") or f"{'https' if https else 'http'}://{headers.get('Host', 'localhost')}").rstrip("/")


def programme_page(s: dict, base: str) -> str:
    """One programme as a plain page (Indonesian labels, the programme's own words where it has them)."""
    from html import escape
    from .countries import name as country_name
    L = _labels()
    lv = ", ".join(L.get("levelsShort", {}).get(x, x) for x in s.get("levels", []))
    where = ", ".join(country_name(c) for c in s.get("countries", [])[:6])
    fund = L.get("funding", {}).get(s.get("funding") or "", "")
    held = set(s.get("held") or [])
    n = s.get("nationality") or {}
    who = ("Terbuka untuk semua kewarganegaraan" if n.get("mode") == "any" else
           "Khusus warga " + ", ".join(country_name(c) for c in n.get("countries", [])[:8]) if n.get("mode") == "include" else
           "Semua kecuali warga " + ", ".join(country_name(c) for c in n.get("countries", [])[:8]) if n.get("mode") == "exclude" else
           "Periksa di halaman resmi")
    if "eligibility" in held and n.get("mode") in ("any", "include", "exclude"):
        who += " (periksa di halaman resmi)"
    deadline = s.get("next_deadline") or s.get("expected_deadline") or ""
    cycle = L.get("cycle", {}).get(s.get("cycle") or "", "") or "Tidak disebutkan"
    desc = s.get("description") or ("Beasiswa" + (f" {fund.lower()}" if fund and "funding" not in held else "") +
                                    (f" untuk {lv}" if lv else "") + (f" di {where}" if where and not s.get("countries_inferred") else "")
                                    + (f", dari {s.get('provider')}" if s.get("provider") else "") + ".")
    url = f"{base}/p/{s['id']}"
    ld = {"@context": "https://schema.org", "@type": "MonetaryGrant", "name": s["title"], "description": desc, "url": url,
          "funder": {"@type": "Organization", "name": s.get("provider") or ""}}
    if s.get("official_url"):
        ld["sameAs"] = s["official_url"]
    facts = [("Penyelenggara", s.get("provider") or "—"), ("Jenjang", lv or "—"), ("Negara tujuan", where or "—"),
             ("Pendanaan", (fund + (" (periksa)" if "funding" in held else "")) if fund else "Tidak disebutkan"),
             ("Siapa yang boleh melamar", who), ("Status", cycle), ("Tenggat", deadline or "Tidak disebutkan")]
    rows = "".join(f"<dt>{escape(k)}</dt><dd>{escape(v)}</dd>" for k, v in facts)
    official = (f'<a class="secondary" href="{escape(s["official_url"])}" rel="nofollow noopener" target="_blank">Halaman resmi</a>'
                if s.get("official_url") else "")
    ld_text = json.dumps(ld, ensure_ascii=False).replace("</", "<\\/")   # no backslash inside the f-string (Python < 3.12)
    return (f'<!doctype html><html lang="id"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{escape(s["title"])} – Scholarship Intelligence</title>'
            f'<meta name="description" content="{escape(desc[:300])}"><link rel="canonical" href="{escape(url)}">'
            f'<meta property="og:type" content="website"><meta property="og:title" content="{escape(s["title"])}">'
            f'<meta property="og:description" content="{escape(desc[:300])}"><meta property="og:url" content="{escape(url)}">'
            f'<link rel="stylesheet" href="/static/app.css">'
            f'<script type="application/ld+json">{ld_text}</script></head>'
            f'<body class="public-page"><main class="pub"><a class="brand" href="/">Scholarship Intelligence</a><article>'
            f'<p class="eyebrow"><a href="/#/search">Cari beasiswa</a></p><h1>{escape(s["title"])}</h1>'
            f'<p class="lead">{escape(desc)}</p><dl class="facts">{rows}</dl>'
            f'<p class="actions"><a class="primary" href="/#/o/{escape(s["id"])}">Lihat rincian lengkap dan simpan</a>{official}</p>'
            f'<p class="small muted">Setiap nilai diambil dari halaman resmi penyedia. Selalu pastikan di halaman resmi sebelum '
            f'melamar. Terakhir dicek {escape(s.get("last_checked") or "")}.</p></article></main></body></html>')


def sitemap(entries, base: str) -> str:
    from html import escape
    rows = [f"<url><loc>{escape(base)}/</loc></url>"]
    rows += [f"<url><loc>{escape(base)}/p/{e.summary['id']}</loc>"
             + (f"<lastmod>{e.summary['last_checked']}</lastmod>" if e.summary.get("last_checked") else "") + "</url>"
             for e in entries]
    return ('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            + "".join(rows) + "</urlset>")


def markdown_page(md: str, title: str) -> str:
    """The legal texts as a page: headings, numbered and plain lists, quotes, bold and links (all they use)."""
    from html import escape
    for placeholder, var in OPERATOR_FIELDS.items():
        if os.environ.get(var):
            md = md.replace(placeholder, os.environ[var])
    both = ", ".join(os.environ[v] for v in ("SCHOLAR_CONTACT_EMAIL", "SCHOLAR_OPERATOR_ADDRESS") if os.environ.get(v))
    if both:
        md = md.replace("[Contact e-mail and address.]", both + ".").replace("[E-mail dan alamat kontak.]", both + ".")

    def inline(t: str) -> str:
        t = escape(t)
        t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
        return re.sub(r"\[([^\]]+)\]\(((?:https?://|/)[^)\s]+)\)", r'<a href="\2" rel="noopener">\1</a>', t)

    out, para, kind = [], [], ""
    def flush():
        nonlocal para, kind
        if para:
            text = " ".join(para)
            out.append(f"<li>{inline(text)}</li>" if kind in ("ol", "ul") else f"<blockquote>{inline(text)}</blockquote>"
                       if kind == "quote" else f"<p>{inline(text)}</p>")
        para = []
    lists = None
    for line in md.splitlines():
        s = line.strip()
        m = re.match(r"^(\d+)\.\s+(.*)", s) or re.match(r"^[-*]\s+(.*)", s)
        if not s:
            flush()
            continue
        if s.startswith("#"):
            flush()
            if lists:
                out.append(f"</{lists}>")
                lists = None
            lvl = min(len(s) - len(s.lstrip("#")), 3)
            out.append(f"<h{lvl}>{inline(s.lstrip('#').strip())}</h{lvl}>")
            kind = ""
            continue
        if m:
            flush()
            want = "ol" if s[0].isdigit() else "ul"
            if lists != want:
                if lists:
                    out.append(f"</{lists}>")
                out.append(f"<{want}>")
                lists = want
            kind, para = want, [m.group(m.lastindex)]
            continue
        if s.startswith(">"):
            if kind != "quote":
                flush()
            kind = "quote"
            para.append(s.lstrip("> ").strip())
            continue
        if kind in ("ol", "ul") and line.startswith("   "):   # a list item that runs on
            para.append(s)
            continue
        if kind != "p":
            flush()
            if lists:
                out.append(f"</{lists}>")
                lists = None
        kind = "p"
        para.append(s)
    flush()
    if lists:
        out.append(f"</{lists}>")
    return (f'<!doctype html><html lang="id"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, '
            f'initial-scale=1"><title>{escape(title)} – Scholarship Intelligence</title><link rel="stylesheet" href="/static/app.css">'
            f'</head><body class="public-page"><main class="pub legal"><a class="brand" href="/">Scholarship Intelligence</a>'
            f'<article>{"".join(out)}</article></main></body></html>')
LIMITS = {"auth": (10, 60), "report": (5, 60), "default": (120, 60)}   # requests per window (seconds) and client
GUEST_RESULTS = 24   # round 48: search results a visitor sees before logging in
# routes a signed-in person may use before accepting the terms (round 48: Supabase accounts accept them here)
BEFORE_CONSENT = {"account", "accept", "logout", "export", "delete_account", "consent"}


class RateLimiter:
    def __init__(self):
        self.hits: dict[tuple, deque] = defaultdict(deque)
        self.lock = threading.Lock()

    def allow(self, bucket: str, client: str) -> bool:
        n, window = LIMITS[bucket]
        t = time.monotonic()
        with self.lock:
            if len(self.hits) > 50000:   # forget idle clients
                for k in [k for k, q in self.hits.items() if not q or q[-1] <= t - 300]:
                    del self.hits[k]
            q = self.hits[(bucket, client)]
            while q and q[0] <= t - window:
                q.popleft()
            if len(q) >= n:
                return False
            q.append(t)
            return True


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status, self.code, self.message = status, code, message


ROUTES: list[tuple[str, re.Pattern, str, bool, str]] = []   # method, path, handler name, needs login, rate bucket


# ---------------------------------------------------------------- round 51: plans (free / premium), set by an admin
# Membership lives in this server's private database, not in Supabase: the plan, the date it is paid until, the
# destination countries a free account may browse, and the admin's payment note. An admin is an account whose e-mail
# address is in SCHOLAR_ADMIN_EMAILS. What a free account may use is a setting the admin changes on the Admin page.
FEATURES = ("search", "matches", "applications", "profile")
DEFAULT_SETTINGS = {"free": {"features": ["search"], "max_destinations": 1}, "premium": {"price": "", "how_to_pay": ""}}
FEATURE_PATHS = (("/applications", "applications"), ("/deadlines", "applications"), ("/ranking", "matches"),
                 ("/matches/", "matches"))
_MEMBER_TABLES: set = set()


def admin_emails() -> set:
    return {e.strip().lower() for e in os.environ.get("SCHOLAR_ADMIN_EMAILS", "").split(",") if e.strip()}


def member_tables(store) -> None:
    where = str(getattr(store, "dir", ""))
    if where in _MEMBER_TABLES:
        return
    store.x("CREATE TABLE IF NOT EXISTS memberships (user_id TEXT PRIMARY KEY, plan TEXT NOT NULL DEFAULT 'free', "
            "paid_until TEXT, destinations TEXT NOT NULL DEFAULT '[]', note TEXT NOT NULL DEFAULT '', updated_at TEXT, "
            "updated_by TEXT)")
    store.x("CREATE TABLE IF NOT EXISTS plan_settings (id INTEGER PRIMARY KEY CHECK (id = 1), data TEXT NOT NULL)")
    have = {r["name"] for r in store.q("PRAGMA table_info(memberships)")}
    for col, decl in (("role", "TEXT NOT NULL DEFAULT 'member'"), ("blocked", "INTEGER NOT NULL DEFAULT 0")):
        if col not in have:   # round 53: account management (admin role, blocked accounts)
            store.x(f"ALTER TABLE memberships ADD COLUMN {col} {decl}")
    _MEMBER_TABLES.add(where)


def plan_settings(store) -> dict:
    member_tables(store)
    rows = store.q("SELECT data FROM plan_settings WHERE id = 1")
    saved = json.loads(rows[0]["data"]) if rows else {}
    return {k: v | saved.get(k, {}) for k, v in DEFAULT_SETTINGS.items()}


def membership(store, user: dict) -> dict:
    """The plan an account has today; premium ends by itself after its paid-until date."""
    member_tables(store)
    rows = store.q("SELECT * FROM memberships WHERE user_id = ?", (user["id"],))
    m = dict(rows[0]) if rows else {}
    owner = (user.get("email") or "").lower() in admin_emails()   # admins from the server settings: never blocked
    admin = owner or m.get("role") == "admin"
    paid = m.get("plan") == "premium" and (not m.get("paid_until") or m["paid_until"] >= date.today().isoformat())
    plan = "premium" if admin or paid else "free"
    free = plan_settings(store)["free"]
    limit = int(free.get("max_destinations") or 0)
    return {"plan": plan, "admin": admin, "owner": owner, "blocked": bool(m.get("blocked")) and not owner,
            "paid_until": m.get("paid_until"),
            "expired": m.get("plan") == "premium" and not paid and not admin,
            "features": list(FEATURES) if plan == "premium" else ["search"] + [f for f in free["features"] if f in FEATURES[1:]],
            "destinations": json.loads(m.get("destinations") or "[]"),
            "max_destinations": None if plan == "premium" or limit <= 0 else limit}


def save_membership(store, user_id: str, by: str, **fields) -> None:
    member_tables(store)
    cur = store.q("SELECT * FROM memberships WHERE user_id = ?", (user_id,))
    row = dict(cur[0]) if cur else {"plan": "free", "paid_until": None, "destinations": "[]", "note": "", "role": "member",
                                     "blocked": 0}
    row["note"] = _note(store, row["note"])
    row.update({k: v for k, v in fields.items() if v is not None})
    store.x("INSERT INTO memberships (user_id, plan, paid_until, destinations, note, updated_at, updated_by, role, blocked) "
            "VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT(user_id) DO UPDATE SET plan=excluded.plan, paid_until=excluded.paid_until, "
            "destinations=excluded.destinations, note=excluded.note, updated_at=excluded.updated_at, "
            "updated_by=excluded.updated_by, role=excluded.role, blocked=excluded.blocked",
            (user_id, row["plan"], row["paid_until"] or None, row["destinations"],
             store.enc(row["note"], "memberships", "note") if row["note"] else "",
             datetime.now(timezone.utc).isoformat(timespec="seconds"), by, row["role"], int(bool(row["blocked"]))))


def _note(store, value) -> str:
    """The admin's note about a payment is personal data: kept encrypted like the profile."""
    return store.dec(value, "memberships", "note") if value else ""


def membership_export(store, user: dict) -> dict:
    rows = store.q("SELECT plan, paid_until, destinations, note, updated_at FROM memberships WHERE user_id = ?", (user["id"],))
    saved = dict(rows[0]) if rows else {}
    return membership(store, user) | {"saved_plan": saved.get("plan", "free"), "note": _note(store, saved.get("note")),
                                      "updated_at": saved.get("updated_at")}


def forget_membership(store, user_id: str) -> int:
    member_tables(store)
    with store.private as c:
        n = c.execute("DELETE FROM memberships WHERE user_id = ?", (user_id,)).rowcount
    store.private.execute("VACUUM")
    return n


def _codes(values) -> list:
    from .countries import COUNTRIES
    if not isinstance(values, list):
        raise ValueError("countries: a list of country codes")
    out = []
    for v in values:
        c = str(v).strip().upper()
        if c not in COUNTRIES:
            raise ValueError(f"unknown country code: {v}")
        if c not in out:
            out.append(c)
    return out


def route(method: str, path: str, auth: bool = False, bucket: str = "default"):
    def deco(fn):
        ROUTES.append((method, re.compile("^" + PREFIX + path + "$"), fn.__name__, auth, bucket))
        return fn
    return deco


class Api:
    """The route handlers; `ctx` carries the request's service, accounts, user, query and body."""

    # ---------------------------------------------------------------- public

    @route("GET", "/health")
    def health(self, ctx):
        return {"ok": True, "schema_version": "1.0", "encryption_at_rest": ctx.store.cipher.enabled}

    @route("GET", "/meta/countries")
    def countries(self, ctx):
        from .countries import COUNTRIES
        return {"countries": sorted(({"code": c, "name": n} for c, (n, _) in COUNTRIES.items()), key=lambda x: x["name"])}

    @route("GET", "/meta/auth")
    def auth_config(self, ctx):
        """How the site logs people in: Supabase (its address and browser key) or this server's own accounts."""
        return ctx.supa.public_config() if ctx.supa else {"provider": "local"}

    @route("GET", "/meta/stats")
    def stats(self, ctx):
        from . import site
        return site.stats(ctx.store, ctx.svc.today)

    @route("GET", "/opportunities")
    def opportunities(self, ctx):
        q = ctx.query
        num = lambda k, d: int(q[k]) if q.get(k, "").isdigit() else d   # noqa: E731
        limit, offset = num("limit", 60), num("offset", 0)
        if ctx.user is None:   # round 48: visitors see the first results; the rest after logging in
            offset = min(offset, GUEST_RESULTS)
            limit = max(0, min(limit, GUEST_RESULTS - offset))
        allowed = None   # round 51: a free account browses its own destination countries only
        if ctx.user is not None:
            m = membership(ctx.store, ctx.user)
            if m["max_destinations"] is not None:
                allowed = m["destinations"]
                if not allowed:
                    return {"results": [], "count": 0, "match": "", "facets": {}, "needs_destination": True,
                            "max_destinations": m["max_destinations"]}
        out = ctx.svc.search_opportunities(country=q.get("country", "")[:2], level=q.get("level", "")[:20],
                                            text=(q.get("q") or q.get("text", ""))[:200], funding=q.get("funding", "")[:30],
                                            open_only=q.get("open") == "1", citizenship=q.get("citizenship", "")[:2],
                                            sort=q.get("sort", "")[:20], limit=max(limit, 1), offset=offset,
                                            within_days=min(num("within", 0), 3650), discipline=q.get("discipline", "")[:120],
                                            countries=allowed)
        if allowed is not None:
            out["destinations"] = allowed
        if ctx.user is None:
            out["results"] = out["results"][:limit]
            out["guest_limit"] = GUEST_RESULTS
        return out

    @route("GET", r"/opportunities/(?P<ref>[^/]{1,200})")
    def opportunity(self, ctx, ref):
        return ctx.svc.get_opportunity(ref)

    @route("GET", r"/opportunities/(?P<ref>[^/]{1,200})/card")
    def card(self, ctx, ref):
        c = ctx.svc.decision_card(ref)
        if ctx.user is not None:   # round 51: a free account opens programmes in its destinations
            m = membership(ctx.store, ctx.user)
            if m["max_destinations"] is not None and not set(m["destinations"]) & set(c.get("destination_country_codes") or []):
                raise ApiError(403, "premium_required", "this scholarship is outside the destination of your free plan")
        return c

    @route("POST", r"/opportunities/(?P<ref>[^/]{1,200})/reports", bucket="report")
    def report(self, ctx, ref):
        b = ctx.body
        return ctx.svc.report_issue(ref, str(b.get("field", "")), str(b.get("note", "")), str(b.get("shown_value", "")))

    # ---------------------------------------------------------------- accounts

    @route("POST", "/auth/register", bucket="auth")
    def register(self, ctx):
        _local_only(ctx)
        b = ctx.body
        return ctx.accounts.register(str(b.get("email", "")), str(b.get("password", "")), b.get("accept_terms") is True,
                                     b.get("accept_privacy") is True, b.get("ai_drafting_consent") is True,
                                     b.get("age_confirmed") is True)

    @route("POST", "/auth/login", bucket="auth")
    def login(self, ctx):
        _local_only(ctx)
        return ctx.accounts.login(str(ctx.body.get("email", "")), str(ctx.body.get("password", "")))

    @route("POST", "/auth/password-reset/request", bucket="auth")
    def reset_request(self, ctx):
        _local_only(ctx)
        return ctx.accounts.request_reset(str(ctx.body.get("email", "")))

    @route("POST", "/auth/password-reset/confirm", bucket="auth")
    def reset_confirm(self, ctx):
        _local_only(ctx)
        return ctx.accounts.confirm_reset(str(ctx.body.get("code", "")), str(ctx.body.get("new_password", "")))

    @route("POST", "/auth/logout", auth=True)
    def logout(self, ctx):
        if not ctx.supa:   # a Supabase session ends at Supabase (the page calls it)
            ctx.accounts.logout(ctx.token)
        return {"logged_out": True}

    @route("POST", "/auth/password", auth=True, bucket="auth")
    def password(self, ctx):
        _local_only(ctx)
        return ctx.accounts.change_password(ctx.user, str(ctx.body.get("current_password", "")),
                                            str(ctx.body.get("new_password", "")))

    @route("GET", "/account", auth=True)
    def account(self, ctx):
        return {"account": ctx.accounts.public(ctx.user) | {"provider": "supabase" if ctx.supa else "local"},
                "needs_consent": not ctx.accounts.consented(ctx.user), "membership": membership(ctx.store, ctx.user)}

    @route("PUT", "/account/destinations", auth=True)
    def destinations(self, ctx):
        """A free account chooses its destination countries once; after that only an admin changes them."""
        m = membership(ctx.store, ctx.user)
        if m["max_destinations"] is None:
            raise ValueError("this plan already covers every destination")
        if m["destinations"]:
            raise ApiError(403, "admin_only", "your destination is set; ask the admin to change it")
        want = _codes(ctx.body.get("countries"))
        if not 0 < len(want) <= m["max_destinations"]:
            raise ValueError(f"choose up to {m['max_destinations']} destination(s)")
        save_membership(ctx.store, ctx.user["id"], ctx.user.get("email") or "", destinations=json.dumps(want))
        return {"membership": membership(ctx.store, ctx.user)}

    # ---------------------------------------------------------------- round 51: plans, public and admin

    @route("GET", "/meta/plans")
    def plans(self, ctx):
        st = plan_settings(ctx.store)
        return {"features": list(FEATURES), "free": st["free"], "premium": st["premium"]}

    @route("GET", "/admin/users", auth=True)
    def admin_users(self, ctx):
        q = (ctx.query.get("q") or "").strip().lower()
        out = []
        for r in ctx.store.q("SELECT id FROM users ORDER BY created_at DESC LIMIT 2000"):
            u = ctx.accounts._user(r["id"])
            if not u:
                continue
            p = ctx.store.get_profile(u["profile_id"])
            row = {"user_id": u["id"], "email": u["email"], "created_at": u["created_at"], "name": p.name if p else "",
                   "phone": p.phone if p else "", "membership": membership(ctx.store, u)}
            raw = ctx.store.q("SELECT plan, note, updated_at, updated_by FROM memberships WHERE user_id = ?", (u["id"],))
            row |= {"saved_plan": raw[0]["plan"] if raw else "free", "note": _note(ctx.store, raw[0]["note"]) if raw else "",
                    "updated_at": raw[0]["updated_at"] if raw else None, "updated_by": raw[0]["updated_by"] if raw else None}
            if not q or q in " ".join([row["email"] or "", row["name"] or "", row["phone"] or ""]).lower():
                out.append(row)
        return {"users": out[:500], "count": len(out)}

    @route("PATCH", r"/admin/users/(?P<uid>usr_[0-9a-f]{6,40})", auth=True)
    def admin_user(self, ctx, uid):
        if not ctx.accounts._user(uid):
            raise NotFound("no such account")
        b = ctx.body
        plan = b.get("plan")
        if plan is not None and plan not in ("free", "premium"):
            raise ValueError("plan: free or premium")
        paid = b.get("paid_until")
        if paid not in (None, "") and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(paid)):
            raise ValueError("paid_until: a date, YYYY-MM-DD")
        dest = json.dumps(_codes(b["destinations"])) if "destinations" in b else None
        note = str(b["note"])[:500] if "note" in b else None
        role = b.get("role")
        if role is not None and role not in ("member", "admin"):
            raise ValueError("role: member or admin")
        blocked = b.get("blocked")
        u = ctx.accounts._user(uid)
        if role == "member" or blocked:   # an admin cannot lock themselves out, nor demote the server's own admins
            if uid == ctx.user["id"]:
                raise ApiError(403, "not_yourself", "you cannot remove your own admin role or block yourself")
            if membership(ctx.store, u)["owner"]:
                raise ApiError(403, "owner_account", "this admin is set in the server settings (SCHOLAR_ADMIN_EMAILS)")
        save_membership(ctx.store, uid, ctx.user.get("email") or "", plan=plan, destinations=dest, note=note,
                        paid_until=(paid or "") if "paid_until" in b else None, role=role,
                        blocked=None if blocked is None else int(bool(blocked)))
        return {"membership": membership(ctx.store, u)}

    @route("DELETE", r"/admin/users/(?P<uid>usr_[0-9a-f]{6,40})", auth=True)
    def admin_user_delete(self, ctx, uid):
        """Delete an account's data here (profile, applications, membership). The Supabase log-in itself stays."""
        u = ctx.accounts._user(uid)
        if not u:
            raise NotFound("no such account")
        if uid == ctx.user["id"]:
            raise ApiError(403, "not_yourself", "delete your own account from the account page")
        if membership(ctx.store, u)["owner"]:
            raise ApiError(403, "owner_account", "this admin is set in the server settings (SCHOLAR_ADMIN_EMAILS)")
        counts = ctx.accounts._delete_everything(u)
        return {"deleted": counts | {"memberships": forget_membership(ctx.store, uid)}}

    @route("GET", "/admin/plans", auth=True)
    def admin_plans(self, ctx):
        return plan_settings(ctx.store)

    @route("PUT", "/admin/plans", auth=True)
    def admin_plans_put(self, ctx):
        b = ctx.body
        free, premium = b.get("free") or {}, b.get("premium") or {}
        feats = [f for f in (free.get("features") or []) if f in FEATURES]
        n = free.get("max_destinations", 1)
        if not isinstance(n, int) or not 0 <= n <= 50:
            raise ValueError("max_destinations: 0 (no limit) to 50")
        data = {"free": {"features": sorted(set(["search"] + feats), key=FEATURES.index), "max_destinations": n},
                "premium": {"price": str(premium.get("price", ""))[:120], "how_to_pay": str(premium.get("how_to_pay", ""))[:2000]}}
        member_tables(ctx.store)
        ctx.store.x("INSERT INTO plan_settings (id, data) VALUES (1, ?) ON CONFLICT(id) DO UPDATE SET data = excluded.data",
                    (json.dumps(data),))
        return plan_settings(ctx.store)

    @route("POST", "/account/accept", auth=True)
    def accept(self, ctx):
        b = ctx.body
        return {"consent": ctx.accounts.accept(ctx.user, b.get("accept_terms") is True, b.get("accept_privacy") is True,
                                               b.get("age_confirmed") is True, b.get("ai_drafting_consent") is True)}

    @route("PATCH", "/account/consent", auth=True)
    def consent(self, ctx):
        return {"consent": ctx.accounts.update_consent(ctx.user, ctx.body.get("ai_drafting") is True)}

    @route("GET", "/account/export", auth=True)
    def export(self, ctx):
        return ctx.accounts.export(ctx.user) | {"membership": membership_export(ctx.store, ctx.user)}

    @route("DELETE", "/account", auth=True, bucket="auth")
    def delete_account(self, ctx):
        if ctx.supa:   # no password here: the person types their e-mail address
            counts = ctx.accounts.delete_confirmed(ctx.user, str(ctx.body.get("confirm", "")))
        else:
            counts = ctx.accounts.delete(ctx.user, str(ctx.body.get("password", "")))
        return {"deleted": counts | {"memberships": forget_membership(ctx.store, ctx.user["id"])}}

    # ---------------------------------------------------------------- applicant (own profile only)

    @route("GET", "/profile", auth=True)
    def profile(self, ctx):
        try:
            return ctx.svc.get_profile(ctx.pid)
        except NotFound:
            return {"profile": None, "missing": ["everything: send PATCH /profile"]}

    @route("PATCH", "/profile", auth=True)
    def profile_patch(self, ctx):
        patch = ctx.body.get("profile", ctx.body)
        if not isinstance(patch, dict):
            raise ValueError("send the profile fields as a JSON object")
        patch.pop("id", None)
        return ctx.svc.setup_profile(patch, ctx.pid)

    @route("GET", "/ranking", auth=True)
    def ranking(self, ctx):
        r = ctx.svc.rank(ctx.pid, top=min(int(ctx.query.get("top", "20") or 20), 100), listed_only=True)
        r["excluded"] = len(r["excluded"])   # the page shows how many were left out, not 2,000 rows of reasons
        return r

    @route("GET", r"/matches/(?P<ref>[^/]{1,200})", auth=True)
    def match(self, ctx, ref):
        return ctx.svc.match(ref, ctx.pid)

    @route("GET", "/applications", auth=True)
    def applications(self, ctx):
        return ctx.svc.track(profile_id=ctx.pid)

    @route("GET", r"/applications/(?P<ref>[^/]{1,200})", auth=True)
    def application(self, ctx, ref):
        return ctx.svc.track(ref, profile_id=ctx.pid)

    @route("PATCH", r"/applications/(?P<ref>[^/]{1,200})", auth=True)
    def application_patch(self, ctx, ref):
        b = ctx.body
        return ctx.svc.track(ref, b.get("status"), str(b.get("note", ""))[:2000], b.get("item"), b.get("item_status"),
                             profile_id=ctx.pid)

    @route("POST", r"/applications/(?P<ref>[^/]{1,200})/plan", auth=True)
    def plan(self, ctx, ref):
        return ctx.svc.plan(ref, ctx.pid)

    @route("GET", r"/applications/(?P<ref>[^/]{1,200})/briefs/(?P<kind>[a-z_]{2,40})", auth=True)
    def brief(self, ctx, ref, kind):
        return ctx.svc.brief(ref, kind, ctx.pid)

    @route("PUT", r"/applications/(?P<ref>[^/]{1,200})/documents/(?P<kind>[a-z_]{2,40})", auth=True)
    def save_draft(self, ctx, ref, kind):
        content = ctx.body.get("content", "")
        if not isinstance(content, str) or not content.strip():
            raise ValueError("send the draft as {\"content\": \"...\"}")
        return ctx.svc.save_draft(ref, kind, content, ctx.pid)

    @route("POST", r"/applications/(?P<ref>[^/]{1,200})/prepare", auth=True)
    def prepare(self, ctx, ref):
        kinds = ctx.body.get("kinds")
        if kinds is not None and not (isinstance(kinds, list) and all(isinstance(k, str) and re.fullmatch(r"[a-z_]{2,40}", k)
                                                                     for k in kinds)):
            raise ValueError("kinds: a list of document kinds")
        r = ctx.svc.prepare(ref, kinds or None, ctx.pid)
        return {"application_id": r["application_id"], "writing_tasks": r["writing_tasks"],
                "documents": [{"kind": d["kind"], "title": d["title"], "method": d["method"], "review": d["review"]}
                              for d in r["documents"]]}

    @route("GET", r"/applications/(?P<ref>[^/]{1,200})/documents", auth=True)
    def documents(self, ctx, ref):
        return ctx.svc.application_documents(ref, ctx.pid)

    @route("GET", r"/applications/(?P<ref>[^/]{1,200})/documents/(?P<kind>[a-z_]{2,40})/file", auth=True)
    def document_file(self, ctx, ref, kind):
        import base64
        name, ctype, data = ctx.svc.document_file(ref, kind, ctx.query.get("format", "docx"), ctx.pid)
        return {"filename": name, "content_type": ctype, "base64": base64.b64encode(data).decode("ascii")}

    @route("GET", r"/applications/(?P<ref>[^/]{1,200})/readiness", auth=True)
    def readiness(self, ctx, ref):
        return ctx.svc.documents_audit(ref, ctx.pid)

    @route("GET", "/deadlines", auth=True)
    def deadlines(self, ctx):
        return ctx.svc.deadlines(min(int(ctx.query.get("within_days", "90") or 90), 730), ctx.pid,
                                 ctx.query.get("tracked_only") == "1")


def _local_only(ctx) -> None:
    if ctx.supa:
        raise ApiError(404, "not_available", "log in and sign up through Supabase on this site")


class Context:
    def __init__(self, store: Store, svc: ScholarshipService, query: dict, body: dict):
        self.store, self.svc, self.query, self.body = store, svc, query, body
        self.accounts = Accounts(store)
        self.user: Optional[dict] = None
        self.token = ""
        self.supa: Optional[SupabaseAuth] = None

    @property
    def pid(self) -> str:
        return self.user["profile_id"]


def make_handler(data_dir: Optional[Path] = None, service_factory: Optional[Callable[[Store], ScholarshipService]] = None,
                 quiet: bool = False, supabase="env"):
    """supabase: "env" reads SUPABASE_URL / SUPABASE_PUBLISHABLE_KEY (log-in through Supabase when both are set),
    None keeps this server's own accounts, or a SupabaseAuth instance (tests)."""
    api, limiter = Api(), RateLimiter()
    supa = SupabaseAuth.from_env() if supabase == "env" else supabase
    csp = UI_CSP.replace("connect-src 'self'", f"connect-src 'self' {supa.url}") if supa else UI_CSP
    if supa and os.environ.get("SUPABASE_CAPTCHA_SITE_KEY", "").strip():   # round 51: the CAPTCHA widget's script and frame
        csp = (csp.replace("script-src 'self'", "script-src 'self' https://challenges.cloudflare.com")
               .replace("frame-ancestors 'none'", "frame-src https://challenges.cloudflare.com; frame-ancestors 'none'"))
    origins = {o.strip() for o in os.environ.get("SCHOLAR_CORS_ORIGINS", "").split(",") if o.strip()}
    https = os.environ.get("SCHOLAR_HTTPS") == "1"
    trust_proxy = os.environ.get("SCHOLAR_TRUST_PROXY") == "1"

    def resources():
        # one connection pair per request: sqlite connections stay in their own thread, and nothing is kept between
        # requests except the rate-limit counters
        store = Store(data_dir)
        return store, (service_factory or (lambda st: ScholarshipService(store=st, search=None, llm=None,
                                                                       extractor_llm=None)))(store)

    static_cache: dict = {}
    static_lock = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        server_version = "ScholarshipAPI"
        sys_version = ""

        def log_message(self, fmt, *args):   # method, path without query string, status; no tokens, no bodies
            if not quiet:
                sys.stderr.write("%s %s %s\n" % (self.command, urlsplit(self.path).path, args[1] if len(args) > 1 else ""))

        def _client(self) -> str:
            if trust_proxy and self.headers.get("X-Forwarded-For"):
                return self.headers["X-Forwarded-For"].split(",")[0].strip()
            return self.client_address[0]

        def _gzip_ok(self) -> bool:
            return "gzip" in self.headers.get("Accept-Encoding", "")

        def _send(self, status: int, payload: dict, extra: Optional[dict] = None) -> None:
            body = json.dumps(payload, ensure_ascii=False, default=str).encode("utf-8")
            zipped = len(body) > 1400 and self._gzip_ok()   # round 51: lists of scholarships shrink about five times
            if zipped:
                body = gzip.compress(body, compresslevel=5)
            self.send_response(status)
            headers = {"Content-Type": "application/json; charset=utf-8", "Content-Length": str(len(body)),
                       "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer",
                       "X-Frame-Options": "DENY", "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'"}
            if zipped:
                headers |= {"Content-Encoding": "gzip", "Vary": "Accept-Encoding"}
            if https:
                headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
            origin = self.headers.get("Origin", "")
            if origin and origin in origins:
                headers |= {"Access-Control-Allow-Origin": origin, "Vary": "Origin",
                            "Access-Control-Allow-Headers": "Authorization, Content-Type",
                            "Access-Control-Allow-Methods": "GET, POST, PUT, PATCH, DELETE, OPTIONS"}
            for k, v in (headers | (extra or {})).items():
                self.send_header(k, v)
            self.end_headers()
            if self.command != "HEAD" and status != 204:
                self.wfile.write(body)

        def _error(self, status: int, code: str, message: str) -> None:
            self._send(status, {"error": code, "message": message})

        def do_OPTIONS(self):
            self._send(204 if self.headers.get("Origin", "") in origins else 403, {})

        def do_GET(self):
            path = urlsplit(self.path).path
            if path in STATIC:
                return self._static(path)
            if path in ("/sitemap.xml", "/robots.txt") or path in LEGAL_PAGES or path.startswith("/p/"):
                return self._public(path)
            self._dispatch()

        def _page(self, status: int, body: str, ctype: str = "text/html; charset=utf-8") -> None:
            data = body.encode("utf-8")
            zipped = len(data) > 1400 and self._gzip_ok()
            if zipped:
                data = gzip.compress(data, compresslevel=6)
            self.send_response(status)
            headers = {"Content-Type": ctype, "Content-Length": str(len(data)), "Cache-Control": "public, max-age=600",
                       "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "X-Frame-Options": "DENY",
                       "Content-Security-Policy": csp, "Vary": "Accept-Encoding"}
            if zipped:
                headers["Content-Encoding"] = "gzip"
            if https:
                headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
            for k, v in headers.items():
                self.send_header(k, v)
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(data)

        def _public(self, path: str) -> None:   # round 51: what search engines read
            base = public_base(self.headers, https)
            if path == "/robots.txt":
                return self._page(200, f"User-agent: *\nAllow: /\nDisallow: /api/\nSitemap: {base}/sitemap.xml\n",
                                  "text/plain; charset=utf-8")
            if path in LEGAL_PAGES:
                file, title = LEGAL_PAGES[path]
                try:
                    return self._page(200, markdown_page(file.read_text(encoding="utf-8"), title))
                except OSError:
                    return self._error(404, "not_found", "no such page")
            store = Store(data_dir)
            try:
                entries = site.index(store, date.today())
                if path == "/sitemap.xml":
                    return self._page(200, sitemap(entries, base), "application/xml; charset=utf-8")
                m = PUBLIC_IDS.match(path)
                hit = next((e for e in entries if m and e.summary["id"] == m.group(1)), None)
                if not hit:
                    return self._page(404, markdown_page("# Halaman tidak ditemukan\n\n[Cari beasiswa](/#/search)", "Tidak ditemukan"))
                summary = dict(hit.summary, official_url=getattr(hit.opp, "info_url", ""))
                return self._page(200, programme_page(summary, base))
            finally:
                store.close()

        def _static(self, path: str) -> None:
            file, ctype = STATIC[path]
            try:
                stat = file.stat()
                stamp = (stat.st_mtime_ns, stat.st_size)
                with static_lock:
                    hit = static_cache.get(path)
                if not hit or hit[0] != stamp:   # read, hash and compress once per version of the file
                    raw = file.read_bytes()
                    hit = (stamp, raw, gzip.compress(raw, compresslevel=6), '"%s"' % hashlib.sha1(raw).hexdigest()[:20])
                    with static_lock:
                        static_cache[path] = hit
            except OSError:
                return self._error(404, "not_found", "no such page")
            _, raw, packed, etag = hit
            headers = {"Content-Type": ctype, "Cache-Control": "no-cache", "ETag": etag, "Vary": "Accept-Encoding",
                       "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "X-Frame-Options": "DENY",
                       "Content-Security-Policy": csp}
            if https:
                headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
            if etag in self.headers.get("If-None-Match", ""):
                self.send_response(304)
                body = b""
            else:
                self.send_response(200)
                zipped = len(raw) > 1400 and self._gzip_ok()
                body = packed if zipped else raw
                if zipped:
                    headers["Content-Encoding"] = "gzip"
                headers["Content-Length"] = str(len(body))
            for k, v in headers.items():
                self.send_header(k, v)
            self.end_headers()
            if body and self.command != "HEAD":
                self.wfile.write(body)

        def do_POST(self):
            self._dispatch()

        def do_PUT(self):
            self._dispatch()

        def do_PATCH(self):
            self._dispatch()

        def do_DELETE(self):
            self._dispatch()

        def _dispatch(self):
            parts = urlsplit(self.path)
            path = parts.path.rstrip("/") or "/"
            match = None
            for method, rx, name, needs_auth, bucket in ROUTES:
                m = rx.match(path)
                if m and method == self.command:
                    match = (name, needs_auth, bucket, {k: unquote(v) for k, v in m.groupdict().items()})
                    break
                if m:
                    match = match or ("__method__", False, "default", {})
            if not match:
                return self._error(404, "not_found", "no such route")
            name, needs_auth, bucket, args = match
            if name == "__method__":
                return self._error(405, "method_not_allowed", "this route does not take that method")
            if not limiter.allow(bucket, self._client()):
                return self._send(429, {"error": "rate_limited", "message": "too many requests; wait a minute"},
                                  {"Retry-After": "60"})
            store = None
            try:
                body = self._body()
                store, svc = resources()
                ctx = Context(store, svc, {k: v[0] for k, v in parse_qs(parts.query).items()}, body)
                ctx.supa = supa
                auth = self.headers.get("Authorization", "")
                ctx.token = auth[7:].strip() if auth.lower().startswith("bearer ") else ""
                if needs_auth or (ctx.token and name == "opportunities"):
                    try:
                        ctx.user = self._who(ctx)
                    except (AuthError, AuthUnavailable):   # an optional log-in that fails leaves a visitor
                        if needs_auth:
                            raise
                    if needs_auth and name not in BEFORE_CONSENT and not ctx.accounts.consented(ctx.user):
                        raise ApiError(403, "consent_required", "accept the terms and the privacy notice first")
                    if needs_auth:   # round 51: admin pages and Premium features
                        sub = path[len(PREFIX):]
                        m = membership(store, ctx.user)
                        if m["blocked"]:   # round 53: an admin blocked this account
                            raise ApiError(403, "account_blocked", "this account has been blocked; contact the admin")
                        if sub.startswith("/admin") or any(sub.startswith(p) for p, _ in FEATURE_PATHS):
                            if sub.startswith("/admin") and not m["admin"]:
                                raise ApiError(403, "admin_only", "this page is for administrators")
                            need = next((f for p, f in FEATURE_PATHS if sub.startswith(p)), None)
                            if need and need not in m["features"]:
                                raise ApiError(403, "premium_required", "this feature is part of the Premium plan")
                status = 201 if name == "register" else 200
                return self._send(status, getattr(api, name)(ctx, **args))
            except ApiError as e:
                return self._error(e.status, e.code, e.message)
            except AuthUnavailable as e:   # Supabase down: not a log-out
                return self._error(503, "auth_unavailable", str(e))
            except ConfirmMismatch as e:
                return self._error(403, "confirm_mismatch", str(e))
            except PasswordMismatch as e:   # 403, not 401: the client keeps its session
                return self._error(403, "wrong_password", str(e))
            except AuthError as e:
                return self._error(401, "unauthorized", str(e))
            except ProfileMissing as e:   # not a missing page: the page asks the person to fill in the profile
                return self._error(409, "profile_required", str(e))
            except NotFound as e:
                return self._error(404, "not_found", str(e))
            except (TransitionError, ValueError) as e:
                return self._error(400, "invalid", str(e)[:500])
            except Exception:   # never leak internals; a request id ties the log line to the answer
                rid = uuid.uuid4().hex[:12]
                sys.stderr.write(f"error {rid} on {self.command} {path}\n")
                import traceback
                traceback.print_exc(file=sys.stderr)
                return self._error(500, "server_error", f"internal error (request {rid})")
            finally:
                if store is not None:
                    store.close()

        def _who(self, ctx) -> dict:
            if ctx.supa is None:
                return ctx.accounts.authenticate(ctx.token)
            sb = ctx.supa.user(ctx.token) if ctx.token else None
            if sb is None:
                raise AuthError("the session has ended; log in again" if ctx.token else "log in first")
            return ctx.accounts.from_supabase(sb)

        def _body(self) -> dict:
            if self.command in ("GET", "DELETE") and not self.headers.get("Content-Length"):
                return {}
            n = int(self.headers.get("Content-Length") or 0)
            if n > MAX_BODY:
                raise ApiError(413, "too_large", "the request body is larger than 1 MB")
            if n == 0:
                return {}
            if "application/json" not in (self.headers.get("Content-Type") or ""):
                raise ApiError(415, "unsupported_media_type", "send JSON with Content-Type: application/json")
            try:
                data = json.loads(self.rfile.read(n).decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                raise ApiError(400, "invalid_json", "the body is not valid JSON")
            if not isinstance(data, dict):
                raise ApiError(400, "invalid_json", "the body must be a JSON object")
            return data

    return Handler


def serve(host: str = "127.0.0.1", port: int = 8765, data_dir: Optional[Path] = None) -> ThreadingHTTPServer:
    if host not in ("127.0.0.1", "::1", "localhost") and os.environ.get("SCHOLAR_ALLOW_PUBLIC_BIND") != "1":
        raise ValueError("bind to 127.0.0.1 behind an HTTPS reverse proxy, or set SCHOLAR_ALLOW_PUBLIC_BIND=1")
    first = Store(data_dir)   # migrations and key checks before the first request (fails early in production)
    site.warm(first, date.today())   # round 51: the search index is built before the first visitor asks for it
    first.close()
    if not os.environ.get("SCHOLAR_RISK_GATE"):   # round 47: the site shows what the public setting allows
        os.environ["SCHOLAR_RISK_GATE"] = "strict"
    httpd = ThreadingHTTPServer((host, port), make_handler(data_dir))
    httpd.daemon_threads = True
    return httpd
