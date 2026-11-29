#!/usr/bin/env python3
"""Build a trip dashboard from one trip.json.

Outputs (in --out): dashboard.html (opens in any browser), dashboard.fragment.html (for hosts
that wrap the page themselves), plan.md (plain text for chat tools), trip.ics, costs.md, and
trip.pdf when a PDF engine is available. Python 3.8+, standard library only.  Also prints clash warnings as JSON.

Usage:
  python build_trip.py --in trip.json --out ./trip_out            # build everything
  python build_trip.py --in trip.json --check-only                # clash check only, no files
  python build_trip.py --in trip.json --out ./trip_out --no-pdf   # skip the PDF step

Why a script: links, clash checks, costs, calendar and layout are deterministic, so
generating them here costs no model tokens and cannot drift between runs.
"""
import argparse, hashlib, html, json, os, re, shutil, subprocess, sys
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

E = html.escape


def q(s):
    return quote(str(s), safe="")


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", str(s).lower()).strip("-")


def d(s):
    return datetime.strptime(str(s)[:10], "%Y-%m-%d").date()


def dtm(s):
    s = str(s).strip()
    return datetime.strptime(s, "%Y-%m-%d %H:%M") if " " in s else datetime.strptime(s, "%Y-%m-%d")


def fd(x):
    return f"{x.strftime('%a %b')} {x.day}"


def money(cur, v):
    return f"{cur} {v:,.0f}"


# ---------- links (pattern links are fallbacks; prefer URLs found by research) ----------
def maps_dir(a, b, mode="transit"):
    return f"https://www.google.com/maps/dir/?api=1&origin={q(a)}&destination={q(b)}&travelmode={mode}"


def maps_search(x):
    return f"https://www.google.com/maps/search/?api=1&query={q(x)}"


def booking_link(city, ci, co, n):
    return f"https://www.booking.com/searchresults.html?ss={q(city)}&checkin={ci}&checkout={co}&group_adults={n}"


def leg_links(t, l):
    a, b, day = l["from"], l["to"], l["date"]
    out = [("Google Maps transit", maps_dir(a, b, "transit")), ("Rome2rio", f"https://www.rome2rio.com/s/{q(a)}/{q(b)}")]
    modes = {o.get("mode", "").lower() for o in l.get("options", [])}
    if "flight" in modes:
        out.append(("Google Flights", f"https://www.google.com/travel/flights?q={q(f'Flights from {a} to {b} on {day}')}"))
    region = (l.get("region") or t.get("region") or "").upper()
    if region == "IN":
        sa, sb = slug(a), slug(b)
        out += [
            ("IRCTC", "https://www.irctc.co.in/nget/train-search"),
            ("ixigo trains", f"https://www.ixigo.com/by-train-rail/{sa}-to-{sb}-by-train"),
            ("RedBus", f"https://www.redbus.in/bus-tickets/{sa}-to-{sb}"),
            ("ixigo buses", f"https://www.ixigo.com/buses/{sa}-{sb}-sts"),
        ]
    return out


# ---------- helpers on the trip ----------
def picked(opts):
    for o in opts or []:
        if o.get("pick"):
            return o
    return (opts or [None])[0]


def leg_times(l):
    o = picked(l.get("options"))
    if not o or not o.get("dep") or not o.get("arr"):
        return None, None
    dep = dtm(f"{l['date']} {o['dep']}")
    arr_day = o.get("arr_date") or l["date"]
    arr = dtm(f"{arr_day} {o['arr']}")
    if not o.get("arr_date") and arr <= dep:
        arr += timedelta(days=1)
    return dep, arr


def nights(s):
    return s.get("nights", (d(s["to"]) - d(s["from"])).days + 1)


# ---------- clash checker ----------
def check(t):
    out = []
    stops = sorted(t.get("stops", []), key=lambda s: s["from"])
    legs = sorted(t.get("legs", []), key=lambda l: l["date"])
    prev = None
    for s in stops:
        a, b = d(s["from"]), d(s["to"])
        if b < a:
            out.append(("error", f"{s['city']}: the end date is before the start date."))
        if prev:
            pb = d(prev["to"])
            if a < pb:
                out.append(("error", f"{prev['city']} ({fd(d(prev['from']))} to {fd(pb)}) overlaps {s['city']} ({fd(a)} to {fd(b)}). You cannot be in both."))
            elif (a - pb).days > 1:
                out.append(("warn", f"No stay covers {fd(pb + timedelta(days=1))} to {fd(a - timedelta(days=1))} between {prev['city']} and {s['city']}."))
        prev = s
        ev = s.get("event")
        if ev:
            ef, et = d(ev["from"]), d(ev["to"])
            total = (et - ef).days + 1
            lo, hi = max(a, ef), min(b, et)
            got = max(0, (hi - lo).days + 1)
            if got < total:
                out.append(("warn", f"{ev['name']} runs {fd(ef)} to {fd(et)} ({total} days). This stay covers {got} of them."))
        for fx in s.get("fixed", []):
            f_from, f_to = dtm(fx["from"]), dtm(fx["to"])
            inc = [l for l in legs if l["to"] == s["city"] and d(l["date"]) <= f_from.date()]
            if inc:
                _, arr = leg_times(inc[-1])
                if arr and arr > f_from:
                    out.append(("error", f"Arriving in {s['city']} at {arr:%a %b %d %H:%M} is after '{fx.get('label', 'commitment')}' starts at {f_from:%H:%M on %b %d}."))
            outg = [l for l in legs if l["from"] == s["city"] and d(l["date"]) >= f_to.date()]
            if outg:
                dep, _ = leg_times(outg[0])
                if dep and dep < f_to:
                    out.append(("error", f"Leaving {s['city']} at {dep:%a %b %d %H:%M} is before '{fx.get('label', 'commitment')}' ends at {f_to:%H:%M on %b %d}."))
    cur_city = stops[0]["city"] if stops else None
    for l in legs:
        if cur_city and l["from"] != cur_city:
            out.append(("warn", f"Leg {l['from']} to {l['to']} on {fd(d(l['date']))} starts somewhere other than {cur_city}, where the previous leg ended."))
        cur_city = l["to"]
        if not picked(l.get("options")):
            out.append(("warn", f"No transport option yet for {l['from']} to {l['to']} on {fd(d(l['date']))}."))
        o = picked(l.get("options"))
        if o and not o.get("url") and not o.get("source"):
            out.append(("info", f"{o.get('name', 'Option')} on {fd(d(l['date']))} has no source link, so treat its timing as unverified."))
    return out


# ---------- costs ----------
def costs(t):
    trav, cur = t.get("travellers", 1), t.get("currency", "INR")
    rows, unknown = [], 0
    for l in sorted(t.get("legs", []), key=lambda l: l["date"]):
        o = picked(l.get("options"))
        f = o.get("fare") if o else None
        if f is None:
            unknown += 1
        rows.append(("Transport", f"{l['from']} to {l['to']} ({fd(d(l['date']))})", f * trav if f is not None else None))
    for s in t.get("stops", []):
        st = picked(s.get("stay"))
        if st:
            pn = st.get("per_night")
            if pn is None:
                unknown += 1
            rows.append(("Stay", f"{s['city']}, {nights(s)} nights, {st.get('name', '')}", pn * nights(s) if pn is not None else None))
        for r in s.get("local", []):
            c = r.get("est_cost")
            if c is None:
                continue
            rows.append(("Local", f"{s['city']}: {r.get('label', '')}", c * trav))
    total = sum(r[2] for r in rows if r[2] is not None)
    return cur, rows, total, unknown


def costs_md(t):
    cur, rows, total, unknown = costs(t)
    lines = [f"# {t.get('title', 'Trip')} cost summary", "", f"Currency: {cur}. Travellers: {t.get('travellers', 1)}.", "", "| Type | Item | Estimate |", "|---|---|---|"]
    for k, n, v in rows:
        lines.append(f"| {k} | {n} | {money(cur, v) if v is not None else 'not priced'} |")
    lines += ["", f"**Total of priced items: {money(cur, total)}**" + (f" ({unknown} items have no price yet)" if unknown else ""), ""]
    return "\n".join(lines)


# ---------- calendar ----------
def ics(t):
    def esc(x):
        return str(x).replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")

    def uid(x):
        return hashlib.md5(x.encode()).hexdigest()[:16] + "@trip-planner-dashboard"

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    L = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//trip-planner-dashboard//EN", "CALSCALE:GREGORIAN"]
    for s in t.get("stops", []):
        a, b = d(s["from"]), d(s["to"]) + timedelta(days=1)
        st = picked(s.get("stay"))
        L += ["BEGIN:VEVENT", f"UID:{uid('stop' + s['city'] + s['from'])}", f"DTSTAMP:{stamp}",
              f"DTSTART;VALUE=DATE:{a:%Y%m%d}", f"DTEND;VALUE=DATE:{b:%Y%m%d}",
              f"SUMMARY:{esc('Stay in ' + s['city'])}",
              f"DESCRIPTION:{esc(((st or {}).get('name', '') + ' ' + (st or {}).get('url', '')).strip())}", "END:VEVENT"]
    for l in t.get("legs", []):
        dep, arr = leg_times(l)
        o = picked(l.get("options")) or {}
        title = f"{l['from']} to {l['to']}" + (f" ({o['name']})" if o.get("name") else "")
        if dep and arr:
            L += ["BEGIN:VEVENT", f"UID:{uid('leg' + title + l['date'])}", f"DTSTAMP:{stamp}",
                  f"DTSTART:{dep:%Y%m%dT%H%M%S}", f"DTEND:{arr:%Y%m%dT%H%M%S}", f"SUMMARY:{esc(title)}",
                  f"DESCRIPTION:{esc(o.get('url', ''))}", "END:VEVENT"]
        else:
            a = d(l["date"])
            L += ["BEGIN:VEVENT", f"UID:{uid('leg' + title + l['date'])}", f"DTSTAMP:{stamp}",
                  f"DTSTART;VALUE=DATE:{a:%Y%m%d}", f"DTEND;VALUE=DATE:{a + timedelta(days=1):%Y%m%d}",
                  f"SUMMARY:{esc(title)}", "END:VEVENT"]
    L.append("END:VCALENDAR")
    return "\r\n".join(L) + "\r\n"


# ---------- dashboard ----------
CSS = """
:root{--bg:#F2F5F8;--surface:#FFFFFF;--fg:#14202B;--muted:#556473;--line:#D3DBE3;--warn:#9A5B00;--err:#B42318;--info:#1D4ED8;
--c0:#1D4ED8;--c1:#B45309;--c2:#0F766E;--c3:#7C3AED;--c4:#BE185D;--c5:#4D7C0F;
--font-d:'Space Grotesk',system-ui,sans-serif;--font-b:'Inter',system-ui,sans-serif}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#0E1720;--surface:#16222D;--fg:#E7EDF2;--muted:#9BAAB8;--line:#2A3946;--warn:#F5A524;--err:#F97066;--info:#6EA8FF;
--c0:#6EA8FF;--c1:#F5A524;--c2:#34D3BE;--c3:#B49CFF;--c4:#F58BB8;--c5:#A3E635;color-scheme:dark}}
:root[data-theme="dark"]{--bg:#0E1720;--surface:#16222D;--fg:#E7EDF2;--muted:#9BAAB8;--line:#2A3946;--warn:#F5A524;--err:#F97066;--info:#6EA8FF;
--c0:#6EA8FF;--c1:#F5A524;--c2:#34D3BE;--c3:#B49CFF;--c4:#F58BB8;--c5:#A3E635;color-scheme:dark}
body{background:var(--bg);color:var(--fg);font-family:var(--font-b);font-size:15px;line-height:1.5}
.wrap{max-width:48rem;margin:0 auto;padding-block:1.5rem 3rem;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}
h1,h2,h3{font-family:var(--font-d);text-wrap:balance;margin:0;line-height:1.2}
h1{font-size:1.9rem;letter-spacing:-.01em}h2{font-size:1.05rem}h3{font-size:.98rem}
.sub{color:var(--muted);margin:.35rem 0 1rem}.muted{color:var(--muted)}
a{color:var(--info);text-underline-offset:2px}a:focus-visible{outline:2px solid var(--info);outline-offset:2px}
.panel{background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:.85rem 1.1rem;margin-bottom:1.1rem}
.panel h2{margin-bottom:.5rem}.panel ol,.panel ul{margin:0;padding-left:1.2rem;display:grid;gap:.3rem}
.alert{margin:.3rem 0;padding:.4rem .7rem;border-radius:8px;border:1px solid var(--line);background:var(--surface);font-size:.9rem}
.alert b{text-transform:uppercase;font-size:.68rem;letter-spacing:.07em;margin-right:.4rem}
.alert.error b{color:var(--err)}.alert.warn b{color:var(--warn)}.alert.info b{color:var(--info)}
.route{list-style:none;padding:0;margin:0 0 1.3rem;display:flex;flex-wrap:wrap;gap:.4rem .35rem;align-items:center}
.route li{display:flex;align-items:center;gap:.35rem;font-size:.85rem}.route li+li::before{content:"\\2192";color:var(--muted)}
.chip{display:inline-block;padding:.15rem .55rem;border-radius:999px;font-weight:600;font-size:.8rem;color:var(--c);background:color-mix(in srgb,var(--c) 14%,var(--surface));border:1px solid color-mix(in srgb,var(--c) 35%,var(--line))}
.item{display:grid;grid-template-columns:4.6rem 1rem minmax(0,1fr);column-gap:.6rem}
.when{font-family:var(--font-d);font-weight:700;font-size:.92rem;padding-top:.15rem;line-height:1.25}
.when small{display:block;font-family:var(--font-b);font-weight:400;color:var(--muted);font-size:.75rem}
.rail{position:relative}.rail::before{content:"";position:absolute;left:50%;top:0;bottom:0;width:2px;transform:translateX(-50%);background:var(--line)}
.item:last-child .rail::before{bottom:auto;height:.8rem}
.rail i{position:absolute;left:50%;top:.3rem;width:12px;height:12px;border-radius:50%;transform:translateX(-50%);background:var(--c,var(--muted));box-shadow:0 0 0 3px var(--bg)}
.leg .rail i{background:var(--bg);border:2px solid var(--muted);width:8px;height:8px;top:.4rem;box-sizing:content-box}
.body{padding-bottom:1.15rem;min-width:0}
.card{background:color-mix(in srgb,var(--c) 9%,var(--surface));border:1px solid color-mix(in srgb,var(--c) 28%,var(--line));border-radius:10px;padding:.75rem .95rem}
.card h2{font-size:1.15rem;color:var(--c)}.card p{margin:.25rem 0 0}.note{color:var(--muted);font-size:.88rem}
.opts{list-style:none;margin:.35rem 0 0;padding:0;display:grid;gap:.3rem}
.opts li{display:grid;grid-template-columns:3.6rem minmax(0,1fr);gap:.5rem;font-size:.9rem}
.k{font-size:.68rem;letter-spacing:.07em;text-transform:uppercase;font-weight:700;color:var(--muted);padding-top:.2rem}.k.pick{color:var(--fg)}
.t{font-variant-numeric:tabular-nums;font-weight:600;white-space:nowrap}
.loc{list-style:none;margin:.3rem 0 0;padding:0;display:grid;gap:.25rem;font-size:.9rem}
.links{display:flex;flex-wrap:wrap;gap:.25rem .8rem;margin-top:.45rem;font-size:.82rem}
.sub2{margin-top:.6rem;font-size:.72rem;letter-spacing:.08em;text-transform:uppercase;color:var(--muted);font-weight:600}
.tbl{width:100%;border-collapse:collapse;font-size:.85rem;margin-top:.3rem}.tbl th,.tbl td{text-align:left;padding:.3rem .4rem;border-bottom:1px solid var(--line);vertical-align:top}
.scroll{overflow-x:auto}.num{font-variant-numeric:tabular-nums;text-align:right}
.foot{margin-top:1.3rem;font-size:.85rem;color:var(--muted);border-top:1px solid var(--line);padding-top:1rem;display:grid;gap:.4rem}
@media (max-width:420px){h1{font-size:1.6rem}.opts li{grid-template-columns:3.2rem minmax(0,1fr)}}
@media print{body{background:#fff;color:#000}.item{break-inside:avoid}a{color:#000}}
"""


def A(label, url):
    return f'<a href="{E(url)}" target="_blank" rel="noopener">{E(label)}</a>'


def opt_row(o, cur):
    name = E(o.get("name", ""))
    if o.get("url"):
        name = A(o.get("name", ""), o["url"])
    times = f'<span class="t">{E(o["dep"])} → {E(o["arr"])}</span>' if o.get("dep") and o.get("arr") else ""
    extra = []
    if o.get("class"):
        extra.append(o["class"])
    if o.get("fare") is not None:
        extra.append(money(cur, o["fare"]))
    if o.get("runs"):
        extra.append("runs " + o["runs"])
    if o.get("note"):
        extra.append(o["note"])
    cls = "k pick" if o.get("pick") else "k"
    return f'<li><span class="{cls}">{E(o.get("mode", ""))}</span><span>{name} {times} <span class="muted">{E(" · ".join(map(str, extra)))}</span></span></li>'


def render(t, warns):
    cur = t.get("currency", "INR")
    trav = t.get("travellers", 1)
    stops = sorted(t.get("stops", []), key=lambda s: s["from"])
    legs = sorted(t.get("legs", []), key=lambda l: l["date"])
    cities = []
    for s in stops:
        if s["city"] not in cities:
            cities.append(s["city"])
    col = {c: f"var(--c{i % 6})" for i, c in enumerate(cities)}
    first, last = (d(stops[0]["from"]), d(stops[-1]["to"])) if stops else (None, None)

    h = [f"<title>{E(t.get('title', 'Trip Plan'))}</title>", '<meta name="claude:viewport-fit-sides" content="cover">',
         '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Space+Grotesk:wght@500;700&display=swap">',
         f"<style>{CSS}</style>", '<div class="wrap">', f"<h1>{E(t.get('title', 'Trip Plan'))}</h1>"]
    if first:
        h.append(f'<p class="sub">{fd(first)} to {fd(last)}, {last.year}. {trav} traveller{"s" if trav != 1 else ""}. Prices in {E(cur)}.</p>')
    # route ribbon
    h.append('<ol class="route" aria-label="Route order">' + "".join(
        f'<li><span class="chip" style="--c:{col[s["city"]]}">{E(s["city"])}</span></li>' for s in stops) + "</ol>")
    # clashes
    if warns:
        h.append('<section class="panel"><h2>Check before you book</h2>' + "".join(
            f'<div class="alert {lv}"><b>{lv}</b>{E(m)}</div>' for lv, m in warns) + "</section>")
    # booking order
    bo = t.get("booking_order")
    if not bo:
        w = {"train": 0, "flight": 1, "bus": 2}
        items = []
        for l in legs:
            o = picked(l.get("options"))
            if o:
                items.append((fd(d(l["date"])) and (w.get(o.get("mode", "").lower(), 3), l["date"]),
                              f"{l['from']} to {l['to']}", f"{o.get('mode', '')} on {fd(d(l['date']))}"))
        items.sort()
        bo = [{"what": a, "why": b} for _, a, b in items] + [{"what": "Stays", "why": "Book once the transport is fixed; free-cancel rates give room to adjust."}]
    h.append('<section class="panel"><h2>Book in this order</h2><ol>' + "".join(
        f'<li>{E(x["what"])} <span class="muted">{E(x.get("why", ""))}</span></li>' for x in bo) + "</ol></section>")
    # timeline
    events = [(l["date"], 0, "leg", l) for l in legs] + [(s["from"], 1, "stop", s) for s in stops]
    events.sort(key=lambda e: (e[0], e[1]))
    h.append("<main>")
    for _, _, kind, x in events:
        if kind == "leg":
            dd = d(x["date"])
            opts = "".join(opt_row(o, cur) for o in x.get("options", []))
            links = "".join(A(n, u) for n, u in [(n, u) for n, u in leg_links(t, x)])
            links = '<div class="links">' + " ".join(A(n, u) for n, u in leg_links(t, x)) + "</div>"
            note = f'<p class="note">{E(x["note"])}</p>' if x.get("note") else ""
            h.append(f'<article class="item leg"><div class="when">{dd.strftime("%a")}<small>{dd.strftime("%b")} {dd.day}</small></div><div class="rail"><i></i></div>'
                     f'<div class="body"><h3>{E(x["from"])} to {E(x["to"])}</h3><ul class="opts">{opts}</ul>{note}{links}</div></article>')
        else:
            a, b = d(x["from"]), d(x["to"])
            c = col[x["city"]]
            inner = [f"<h2>{E(x['city'])}</h2>"]
            if x.get("note"):
                inner.append(f"<p>{E(x['note'])}</p>")
            ev = x.get("event")
            if ev:
                inner.append(f'<p class="note">{E(ev["name"])}: {fd(d(ev["from"]))} to {fd(d(ev["to"]))}</p>')
            for fx in x.get("fixed", []):
                f0, f1 = dtm(fx["from"]), dtm(fx["to"])
                when = f"{fd(f0.date())} {f0:%H:%M} to {f1:%H:%M}" if f0.date() == f1.date() else f"{fd(f0.date())} {f0:%H:%M} to {fd(f1.date())} {f1:%H:%M}"
                inner.append(f'<p class="note">Fixed: {E(fx.get("label", ""))}, {when}</p>')
            ven = x.get("venue")
            if ven:
                inner.append(f'<p class="note">Venue: {A(ven["name"], maps_search(ven.get("maps_q") or ven["name"]))}</p>')
            card = f'<div class="card" style="--c:{c}">{"".join(inner)}</div>'
            extra = ""
            if x.get("stay"):
                rows = ""
                for st in x["stay"]:
                    link = st.get("url") or booking_link(x["city"], x["from"], (d(x["to"]) + timedelta(days=1)).isoformat(), trav)
                    pn = money(cur, st["per_night"]) if st.get("per_night") is not None else "check"
                    mk = A("Map", maps_search(st.get("maps_q") or f"{st.get('name', '')} {x['city']}"))
                    tag = " (picked)" if st.get("pick") else ""
                    rows += f'<tr><td>{A(st.get("name", "Stay"), link)}{tag}<br>{mk}</td><td>{E(st.get("area", ""))}</td><td class="num">{pn}</td></tr>'
                extra += f'<div class="sub2">Stay shortlist, {nights(x)} nights</div><div class="scroll"><table class="tbl"><tr><th>Name</th><th>Area</th><th class="num">Per night</th></tr>{rows}</table></div>'
            if x.get("local"):
                li = "".join(f'<li>{A(r.get("label", "Route"), maps_dir(r["from"], r["to"], r.get("mode", "transit")))}'
                             f'<span class="muted"> {E(r.get("mode", "transit"))}</span></li>' for r in x["local"])
                extra += f'<div class="sub2">Local routes in {E(x["city"])}</div><ul class="loc">{li}</ul>'
            span = f"{a.day}" if a == b else f"{a.day}–{b.day}" if a.month == b.month else f"{a.strftime('%b')} {a.day} – {b.strftime('%b')} {b.day}"
            h.append(f'<article class="item"><div class="when" style="--c:{c}">{a.strftime("%b")} {span}<small>{nights(x)} night{"s" if nights(x) != 1 else ""}</small></div>'
                     f'<div class="rail" style="--c:{c}"><i></i></div><div class="body">{card}{extra}</div></article>')
    h.append("</main>")
    # costs
    cur_, rows, total, unknown = costs(t)
    tr = "".join(f'<tr><td>{E(k)}</td><td>{E(n)}</td><td class="num">{money(cur_, v) if v is not None else "not priced"}</td></tr>' for k, n, v in rows)
    h.append(f'<section class="panel"><h2>Cost summary</h2><div class="scroll"><table class="tbl"><tr><th>Type</th><th>Item</th><th class="num">Estimate</th></tr>{tr}'
             f'<tr><td></td><td><b>Total of priced items</b></td><td class="num"><b>{money(cur_, total)}</b></td></tr></table></div>'
             + (f'<p class="note">{unknown} items have no price yet.</p>' if unknown else "") + "</section>")
    if t.get("alternates"):
        h.append('<section class="panel"><h2>Alternate routes</h2><ul>' + "".join(
            f'<li><b>{E(a.get("for", ""))}</b> {E(a.get("text", ""))}</li>' for a in t["alternates"]) + "</ul></section>")
    foot = ["Timings and fares come from the listed sources and can change. Live seat and room availability was not checked, so confirm on the booking site before paying."]
    if t.get("assumptions"):
        foot.append("Assumptions: " + "; ".join(t["assumptions"]) + ".")
    h.append('<div class="foot">' + "".join(f"<span>{E(f)}</span>" for f in foot))
    if t.get("sources"):
        h.append("<span>Sources: " + " · ".join(A(s.get("title", s["url"]), s["url"]) for s in t["sources"]) + "</span>")
    h.append("</div></div>")
    return "\n".join(h)


def plan_md(t, warns):
    cur = t.get("currency", "INR")
    trav = t.get("travellers", 1)
    stops = sorted(t.get("stops", []), key=lambda s: s["from"])
    legs = sorted(t.get("legs", []), key=lambda l: l["date"])
    L = [f"# {t.get('title', 'Trip Plan')}", ""]
    if warns:
        L += ["## Check before you book", ""] + [f"- **{lv.upper()}**: {m}" for lv, m in warns] + [""]
    events = [(l["date"], 0, "leg", l) for l in legs] + [(x["from"], 1, "stop", x) for x in stops]
    events.sort(key=lambda e: (e[0], e[1]))
    for _, _, kind, x in events:
        if kind == "leg":
            L.append(f"### {fd(d(x['date']))}: {x['from']} to {x['to']}")
            for o in x.get("options", []):
                tm = f" {o['dep']} to {o['arr']}" if o.get("dep") and o.get("arr") else ""
                bits = [str(o[k]) for k in ("class", "runs", "note") if o.get(k)]
                if o.get("fare") is not None:
                    bits.insert(1 if o.get("class") else 0, money(cur, o["fare"]))
                nm = f"[{o.get('name', '')}]({o['url']})" if o.get("url") else o.get("name", "")
                L.append(f"- {'**PICK** ' if o.get('pick') else ''}{o.get('mode', '')}: {nm}{tm}" + (f" ({', '.join(bits)})" if bits else "") + (f" [source: {o['source']}]" if o.get("source") and not o.get("url") else ""))
            L.append("- Links: " + ", ".join(f"[{n}]({u})" for n, u in leg_links(t, x)))
            if x.get("note"):
                L.append(f"- Note: {x['note']}")
            L.append("")
        else:
            span = fd(d(x["from"])) if x["from"] == x["to"] else f"{fd(d(x['from']))} to {fd(d(x['to']))}"
            L.append(f"### {span}: stay in {x['city']} ({nights(x)} night{'s' if nights(x) != 1 else ''})")
            if x.get("note"):
                L.append(x["note"])
            ven = x.get("venue")
            if ven:
                L.append(f"- Venue: [{ven['name']}]({maps_search(ven.get('maps_q') or ven['name'])})")
            for st in x.get("stay", []):
                link = st.get("url") or booking_link(x["city"], x["from"], (d(x["to"]) + timedelta(days=1)).isoformat(), trav)
                pn = money(cur, st["per_night"]) + "/night" if st.get("per_night") is not None else "price: check"
                L.append(f"- Stay{' (picked)' if st.get('pick') else ''}: [{st.get('name', 'Stay')}]({link}), {st.get('area', '')}, {pn}, [map]({maps_search(st.get('maps_q') or st.get('name', '') + ' ' + x['city'])})")
            for r in x.get("local", []):
                L.append(f"- Local: [{r.get('label', 'Route')}]({maps_dir(r['from'], r['to'], r.get('mode', 'transit'))}) ({r.get('mode', 'transit')})")
            L.append("")
    c_, rows, total, unknown = costs(t)
    L += ["## Cost summary", ""] + [f"- {k}: {n}: {money(c_, v) if v is not None else 'not priced'}" for k, n, v in rows]
    L += ["", f"**Total of priced items: {money(c_, total)}**" + (f" ({unknown} items not priced)" if unknown else ""), ""]
    for a in t.get("alternates", []):
        L.append(f"- Alternate for {a.get('for', '')}: {a.get('text', '')}")
    L += ["", "Timings and fares come from the listed sources and can change. Live seat and room availability was not checked."]
    if t.get("assumptions"):
        L.append("Assumptions: " + "; ".join(t["assumptions"]) + ".")
    return "\n".join(L) + "\n"


def make_pdf(frag, path):
    full = '<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head><body>' + frag + "</body></html>"
    tmp = path[:-4] + "_print.html"
    open(tmp, "w", encoding="utf-8").write(full)
    try:
        try:
            from weasyprint import HTML  # type: ignore
            HTML(filename=tmp).write_pdf(path)
            return True
        except Exception:
            pass
        for b in ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable"):
            exe = shutil.which(b)
            if exe:
                r = subprocess.run([exe, "--headless", "--no-sandbox", "--disable-gpu", f"--print-to-pdf={path}", "--no-pdf-header-footer", "file://" + os.path.abspath(tmp)],
                                   capture_output=True, timeout=90)
                if os.path.exists(path):
                    return True
        return False
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--out")
    ap.add_argument("--check-only", action="store_true")
    ap.add_argument("--no-pdf", action="store_true")
    a = ap.parse_args()
    t = json.load(sys.stdin if a.inp == "-" else open(a.inp, encoding="utf-8"))
    warns = check(t)
    if a.check_only or not a.out:
        print(json.dumps([{"level": lv, "message": m} for lv, m in warns], indent=1))
        return 1 if any(lv == "error" for lv, _ in warns) else 0
    os.makedirs(a.out, exist_ok=True)
    frag = render(t, warns)
    # dashboard.fragment.html: for hosts that wrap the page themselves (for example Claude artifacts).
    # dashboard.html: complete page that opens in any browser, offline except for the web fonts.
    open(os.path.join(a.out, "dashboard.fragment.html"), "w", encoding="utf-8").write(frag)
    open(os.path.join(a.out, "dashboard.html"), "w", encoding="utf-8").write(
        '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head><body>' + frag + "</body></html>")
    open(os.path.join(a.out, "plan.md"), "w", encoding="utf-8").write(plan_md(t, warns))
    open(os.path.join(a.out, "trip.ics"), "w", encoding="utf-8", newline="").write(ics(t))
    open(os.path.join(a.out, "costs.md"), "w", encoding="utf-8").write(costs_md(t))
    pdf_ok = None
    if not a.no_pdf:
        pdf_ok = make_pdf(frag, os.path.join(a.out, "trip.pdf"))
    print(json.dumps({"out": a.out, "files": sorted(os.listdir(a.out)), "pdf": pdf_ok,
                      "warnings": [{"level": lv, "message": m} for lv, m in warns]}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
