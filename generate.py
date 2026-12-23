#!/usr/bin/env python3
"""Builds the profile SVGs. Standard library only.

  python generate.py            rebuild from data/
  python generate.py --fetch    refresh data/stats.json from GitHub first
                                (needs GITHUB_TOKEN; the workflow sets it)
Edit data/profile.json to change text, or "accent" to red, blue, green or violet.
"""
import datetime, hashlib, json, os, sys, urllib.request
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA, OUT = ROOT / "data", ROOT / "assets"
P = json.loads((DATA / "profile.json").read_text("utf-8"))
W = 846
MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace"

# (darkest, middle, brightest) for dark mode; (darkest, middle, palest) for light
ACCENTS = {
    "red":    (("#3a0c10", "#d3202b", "#ff8d80"), ("#5a0a12", "#cf222e", "#ffc9c2")),
    "blue":   (("#0b1f42", "#1f6feb", "#9ccbff"), ("#0a2a5e", "#0969da", "#b6dcff")),
    "green":  (("#0a2e18", "#2ea043", "#8ff0a4"), ("#0b3d1c", "#1a7f37", "#b4f0c0")),
    "violet": (("#24123f", "#8957e5", "#d6bcff"), ("#33155f", "#8250df", "#e2d0ff")),
}

FONT = {
 "A":"01110 10001 10001 11111 10001 10001 10001","B":"11110 10001 10001 11110 10001 10001 11110",
 "C":"01111 10000 10000 10000 10000 10000 01111","D":"11110 10001 10001 10001 10001 10001 11110",
 "E":"11111 10000 10000 11110 10000 10000 11111","F":"11111 10000 10000 11110 10000 10000 10000",
 "G":"01111 10000 10000 10011 10001 10001 01111","H":"10001 10001 10001 11111 10001 10001 10001",
 "I":"11111 00100 00100 00100 00100 00100 11111","J":"00111 00010 00010 00010 00010 10010 01100",
 "K":"10001 10010 10100 11000 10100 10010 10001","L":"10000 10000 10000 10000 10000 10000 11111",
 "M":"10001 11011 10101 10101 10001 10001 10001","N":"10001 11001 10101 10011 10001 10001 10001",
 "O":"01110 10001 10001 10001 10001 10001 01110","P":"11110 10001 10001 11110 10000 10000 10000",
 "Q":"01110 10001 10001 10001 10101 10010 01101","R":"11110 10001 10001 11110 10100 10010 10001",
 "S":"01111 10000 10000 01110 00001 00001 11110","T":"11111 00100 00100 00100 00100 00100 00100",
 "U":"10001 10001 10001 10001 10001 10001 01110","V":"10001 10001 10001 10001 10001 01010 00100",
 "W":"10001 10001 10001 10101 10101 11011 10001","X":"10001 10001 01010 00100 01010 10001 10001",
 "Y":"10001 10001 01010 00100 00100 00100 00100","Z":"11111 00001 00010 00100 01000 10000 11111",
 " ":"00000 00000 00000 00000 00000 00000 00000",
}


def mix(a, b, t):
    pa, pb = (tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in (a, b))
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * t) for x, y in zip(pa, pb))


def ramp(lo, mid, hi, n):
    ts = [i / (n - 1) for i in range(n)]
    return [mix(lo, mid, t * 2) if t < .5 else mix(mid, hi, t * 2 - 1) for t in ts]


def theme(mode):
    dark = mode == "dark"
    lo, mid, hi = ACCENTS[P["accent"]][0 if dark else 1]
    base = dict(portrait=ramp(lo, mid, hi, 9))
    if dark:
        return base | dict(bg="#0d1117", line="#30363d", text="#f0f6fc", dim="#9198a1",
                           empty="#171c24", acc=mix(mid, hi, .35),
                           heat=["#1b2028", mix(lo, mid, .25), mix(lo, mid, .6), mid, hi])
    return base | dict(bg="#ffffff", line="#d1d9e0", text="#1f2328", dim="#59636e",
                       empty="#f1f3f5", acc=mid,
                       heat=["#ebedf0", hi, mix(hi, mid, .5), mid, lo])


def noise(*k):
    return int(hashlib.md5(repr(k).encode()).hexdigest()[:6], 16) / 0xFFFFFF


def text(x, y, s, fill, size=14, extra=""):
    return f'<text x="{x}" y="{y}" fill="{fill}" font-size="{size}" {extra}>{escape(s)}</text>'


def sq(x, y, s):
    return f"M{x:.1f} {y:.1f}h{s}v{s}h-{s}z"


def card(name, mode, w, h, label, body, css="", edges="LR", rule=False):
    """One slice of the single profile box. edges: any of T, R, B, L."""
    t = theme(mode)
    r, a, b, c, d = 8, .5, w - .5, .5, h - .5
    p = {"L": f"M{a} {r if 'T' in edges else 0}V{h - r if 'B' in edges else h}",
         "R": f"M{b} {r if 'T' in edges else 0}V{h - r if 'B' in edges else h}",
         "T": f"M{a} {r}Q{a} {c} {r} {c}H{w - r}Q{b} {c} {b} {r}",
         "B": f"M{a} {h - r}Q{a} {d} {r} {d}H{w - r}Q{b} {d} {b} {h - r}"}
    frame = "".join(p[e] for e in edges)
    if "T" in edges:
        bg = f"M0 {h}V{r}Q0 0 {r} 0H{w-r}Q{w} 0 {w} {r}V{h}z"
    elif "B" in edges:
        bg = f"M0 0H{w}V{h-r}Q{w} {h} {w-r} {h}H{r}Q0 {h} 0 {h-r}z"
    else:
        bg = f"M0 0H{w}V{h}H0z"
    line = f'<path d="M24 .5H{w-24}" stroke="{t["line"]}"/>' if rule else ""
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
           f'role="img" aria-label="{escape(label, quote=True)}" font-family="{MONO}">'
           f"<title>{escape(label)}</title><style>{css}"
           "@media (prefers-reduced-motion:reduce){*{animation:none!important}}</style>"
           f'<path d="{bg}" fill="{t["bg"]}"/>{line}<path d="{frame}" fill="none" stroke="{t["line"]}"/>'
           f"{body}</svg>\n")
    (OUT / f"{name}-{mode}.svg").write_text(svg, "utf-8")


def header(t, title, cmd):
    return (f'<rect x="24" y="22" width="11" height="11" rx="2" fill="{t["acc"]}"/>'
            + text(44, 32, title, t["text"], 14, 'font-weight="700"')
            + text(44 + len(title) * 8.5 + 12, 32, cmd, t["dim"], 13))


def hero(mode):
    t, h = theme(mode), 304
    rows = (DATA / "portrait.txt").read_text().split()
    n, cell, px, py = len(rows), 4.7, 22, 20
    out = []
    # one group per row, so rows can build up, slide and catch the scan line
    for y, row in enumerate(rows):
        shades_in_row = {}
        for x, c in enumerate(row):
            if c != ".":
                shades_in_row.setdefault(int(c), []).append(sq(px + x * cell, py + y * cell, 4))
        if not shades_in_row:
            continue
        paths = "".join(f'<path fill="{t["portrait"][c]}" d="{"".join(v)}"/>' for c, v in sorted(shades_in_row.items()))
        every = "".join("".join(v) for v in shades_in_row.values())
        band = "abcab"[int(noise(y // 4, 7) * 4.99)]
        out.append(f'<g class="p" style="animation-delay:{(n - y) / n * 1.4 + noise(y) * .25:.2f}s">'
                   f'<g class="r{band}"><g class="v" style="animation-delay:{y * .035 - 6:.2f}s">{paths}'
                   f'<path class="s" style="animation-delay:{y * .045 + 2.2:.2f}s" fill="{t["text"]}" d="{every}"/></g></g></g>')

    # name on an empty contribution graph
    name = P["pixel_name"].upper()
    cols = len(name) * 6 + 1
    left, avail = 312, W - 312 - 24
    s = min(12.4, avail / cols)
    top, r = 40, round(s * .82, 1)
    lit = {(1 + i * 6 + x, 1 + y) for i, ch in enumerate(name)
           for y, bits in enumerate(FONT[ch].split()) for x, b in enumerate(bits) if b == "1"}
    out.append(f'<path fill="{t["empty"]}" d="' + "".join(
        sq(left + x * s, top + y * s, r) for x in range(cols) for y in range(9)) + '"/>')
    letters = {}
    shades = [t["acc"], mix(t["acc"], t["portrait"][4], .5), t["portrait"][4]]
    for x, y in sorted(lit):
        b = min(11, int(x / cols * 9 + noise(y, x) * 3))
        letters.setdefault((int(noise(x, y, 1) * 2.99), b), []).append(sq(left + x * s, top + y * s, r))
    out += [f'<path class="p n{b}" fill="{shades[c]}" d="{"".join(v)}"/>' for (c, b), v in sorted(letters.items())]

    y = top + 9 * s + 40
    out.append(text(left, y, P["full_name"], t["text"], 20, 'font-weight="700"'))
    out.append(text(left, y + 28, P["title"], t["acc"], 16, 'font-weight="700"'))
    out.append(text(left, y + 52, P["focus"], t["dim"], 14))
    out.append(text(left, y + 76, P["location"], t["dim"], 14))
    # 18s loop: build, hold, scatter. Base state is fully visible.
    css = ("@keyframes b{0%{opacity:0}4%,95%{opacity:1}100%{opacity:0}}.p{animation:b 18s linear infinite both}"
           # gentle wave through the rows
           "@keyframes v{0%,100%{transform:translateX(-1.6px)}50%{transform:translateX(1.6px)}}.v{animation:v 3s ease-in-out infinite}"
           # scan line
           "@keyframes s{0%,9%,100%{opacity:0}3%{opacity:.6}}.s{opacity:0;animation:s 4.5s linear infinite both}"
           # glitch: bands of rows jump sideways
           "@keyframes ga{0%,30%,33%,71%,74%,100%{transform:none}30.4%{transform:translateX(13px)}31.4%{transform:translateX(-8px)}32.4%{transform:translateX(4px)}71.4%{transform:translateX(-14px)}72.8%{transform:translateX(7px)}}"
           "@keyframes gb{0%,30%,33%,71%,74%,100%{transform:none}30.4%{transform:translateX(-11px)}31.6%{transform:translateX(9px)}71.6%{transform:translateX(12px)}73%{transform:translateX(-5px)}}"
           "@keyframes gc{0%,30.6%,32.6%,100%{transform:none}31.2%{transform:translateX(6px)}}"
           ".ra{animation:ga 9s steps(1) infinite}.rb{animation:gb 9s steps(1) infinite}.rc{animation:gc 9s steps(1) infinite}"
           + "".join(f".n{i}{{animation-delay:{.5+i*.13:.2f}s}}" for i in range(12)))
    card("hero", mode, W, h, f'{P["full_name"]}, {P["title"]}, {P["location"]}', "".join(out), css, "TLR")


def about(mode):
    t, step = theme(mode), 34
    log = P["log"]
    h = 62 + len(log) * step + 6
    out = [header(t, "about", "git log --graph")]
    y0 = 72
    out.append(f'<path class="g" d="M36 {y0}V{y0+(len(log)-1)*step}" stroke="{t["acc"]}" stroke-width="2" pathLength="1"/>')
    for i, (when, msg) in enumerate(log):
        y = y0 + i * step
        sha = hashlib.sha1(msg.encode()).hexdigest()[:7]
        x = 128
        row = f'<rect x="31" y="{y-5}" width="10" height="10" rx="2" fill="{t["acc"] if i == 0 else t["bg"]}" stroke="{t["acc"]}" stroke-width="2"/>'
        row += text(56, y + 5, sha, t["dim"], 13)
        if i == 0:
            row += text(x, y + 5, "(HEAD -> main)", t["acc"], 14, 'font-weight="700"')
            x += 126
        row += text(x, y + 5, msg, t["text"], 14)
        row += text(W - 24, y + 5, when, t["dim"], 13, 'text-anchor="end"')
        out.append(f'<g class="r" style="animation-delay:{.2+i*.22:.2f}s">{row}</g>')
    css = ("@keyframes r{from{opacity:0;transform:translateX(-8px)}to{opacity:1;transform:none}}.r{animation:r .45s ease-out both}"
           "@keyframes g{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}.g{stroke-dasharray:1;animation:g 1.5s ease-out both}")
    card("about", mode, W, h, "About: " + "; ".join(f"{a}: {b}" for a, b in log), "".join(out), css, rule=True)


def stack(mode):
    t = theme(mode)
    items = json.loads((DATA / "stack.json").read_text("utf-8"))
    per, gap = 7, 10
    tw = (W - 48 - gap * (per - 1)) / per
    th, out = 84, [header(t, "stack", f"ls tools | wc -l  # {len(items)}")]
    for i, it in enumerate(items):
        x, y = 24 + i % per * (tw + gap), 52 + i // per * (th + gap)
        out.append(f'<g class="r" style="animation-delay:{i*.07:.2f}s"><rect x="{x:.1f}" y="{y}" width="{tw:.1f}" height="{th}" rx="6" fill="{t["empty"]}"/>'
                   f'<path transform="translate({x+tw/2-15:.1f} {y+14}) scale(1.25)" fill="{t["acc"]}" d="{it["path"]}"/>'
                   + text(f"{x+tw/2:.1f}", y + 68, it["name"], t["text"], 13, 'text-anchor="middle"') + "</g>")
    rows = -(-len(items) // per)
    css = "@keyframes r{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}.r{animation:r .4s ease-out both}"
    card("stack", mode, W, 52 + rows * (th + gap) + 14, "Stack: " + ", ".join(i["name"] for i in items), "".join(out), css, rule=True)


def projects(mode):
    t = theme(mode)
    card("projects", mode, W, 46, "Projects", header(t, "projects", "ls ~/work"), rule=True)
    for i, p in enumerate(P["projects"]):
        left = i % 2 == 0
        x = 24 if left else 5
        bottom = 24 if i >= len(P["projects"]) - 2 else 10
        out = [f'<rect x="{x}" y="0" width="394" height="124" rx="6" fill="{t["empty"]}"/>',
               text(x + 18, 31, p["name"], t["text"], 16, 'font-weight="700"')]
        out += [text(x + 18, 58 + k * 20, l, t["dim"], 14) for k, l in enumerate(p["lines"])]
        out.append(text(x + 18, 107, p["tags"], t["acc"], 13))
        card("project-" + p["file"], mode, 423, 124 + bottom, f'{p["name"]}: {" ".join(p["lines"])}',
             "".join(out), edges="L" if left else "R")


def links(mode):
    t = theme(mode)
    items = json.loads((DATA / "links.json").read_text("utf-8"))
    tw, h = 259, 80
    for i, it in enumerate(items):
        first, last = i == 0, i == len(items) - 1
        w = 288.5 if first or last else 269
        x = 24 if first else 5
        body = (f'<rect x="{x}" y="4" width="{tw}" height="56" rx="6" fill="{t["empty"]}"/>'
                f'<rect x="{x+1}" y="5" width="{tw-2}" height="54" rx="6" fill="none" stroke="{t["acc"]}" stroke-width="2" '
                'pathLength="100" stroke-dasharray="14 86" class="e"/>'
                f'<path transform="translate({x+18} 20)" fill="{t["acc"]}" d="{it["path"]}"/>'
                + text(x + 58, 28, it["name"], t["text"], 14, 'font-weight="700"')
                + text(x + 58, 46, it["label"], t["dim"], 12))
        css = "@keyframes e{to{stroke-dashoffset:-100}}.e{animation:e 6s linear infinite}"
        card("link-" + it["file"], mode, w, h, f'{it["name"]}: {it["label"]}', body, css,
             "L" if first else "R" if last else "")


def level(n, top):
    return 0 if n == 0 else 1 if n <= top * .15 else 2 if n <= top * .35 else 3 if n <= top * .6 else 4


def stats(mode):
    t = theme(mode)
    s = json.loads((DATA / "stats.json").read_text("utf-8"))
    days = [(datetime.date.fromisoformat(d), n) for d, n in s["days"]]
    best = run = 0
    for _, n in days:
        run = run + 1 if n else 0
        best = max(best, run)
    top = max(1, max(n for _, n in days))
    out = [header(t, "activity", "last 12 months")]
    nums = [(s["total"], "contributions"), (sum(1 for _, n in days if n), "active days"),
            (best, "day best streak"), (s["repos"], "public repos"), (s["stars"], "stars")]
    for i, (v, l) in enumerate(nums):
        x = 24 + i * 163
        out += [text(x, 84, f"{v:,}", t["text"], 28, 'font-weight="700"'), text(x, 106, l, t["dim"], 13)]
    start = days[0][0] - datetime.timedelta((days[0][0].weekday() + 1) % 7)
    weeks = (days[-1][0] - start).days // 7 + 1
    c = (W - 48) / weeks
    r, gy, cells, month = round(c * .8, 1), 148, {}, None
    for d, n in days:
        k = (d - start).days
        cells.setdefault((k // 7, level(n, top)), []).append(sq(24 + k // 7 * c, gy + k % 7 * c, r))
        if d.weekday() == 6 and d.month != month:
            if month is not None and k // 7 < weeks - 1:
                out.append(text(f"{24 + k//7*c:.1f}", gy - 9, d.strftime("%b"), t["dim"], 12))
            month = d.month
    out += [f'<path class="w" style="animation-delay:{w*.05:.2f}s" fill="{t["heat"][l]}" d="{"".join(v)}"/>'
            for (w, l), v in sorted(cells.items())]
    css = "@keyframes w{0%,6%,100%{opacity:1}3%{opacity:.35}}.w{animation:w 9s ease-in-out infinite}"
    card("stats", mode, W, round(gy + 7 * c + 20), "Activity: " + ", ".join(f"{v} {l}" for v, l in nums), "".join(out), css, "LRB", rule=True)


def fetch():
    q = """query($u:String!){user(login:$u){repositories(first:100,ownerAffiliations:OWNER,privacy:PUBLIC){totalCount nodes{stargazerCount}}
      contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""
    req = urllib.request.Request("https://api.github.com/graphql",
        json.dumps({"query": q, "variables": {"u": P["username"]}}).encode(),
        {"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"], "Content-Type": "application/json"})
    res = json.load(urllib.request.urlopen(req, timeout=30))
    if res.get("errors") or not res.get("data", {}).get("user"):
        sys.exit(f"GitHub API error: {res}")
    u = res["data"]["user"]
    cal = u["contributionsCollection"]["contributionCalendar"]
    (DATA / "stats.json").write_text(json.dumps({
        "total": cal["totalContributions"], "repos": u["repositories"]["totalCount"],
        "stars": sum(n["stargazerCount"] for n in u["repositories"]["nodes"]),
        "days": [[d["date"], d["contributionCount"]] for w in cal["weeks"] for d in w["contributionDays"]]}))


if __name__ == "__main__":
    if "--fetch" in sys.argv:
        fetch()
    OUT.mkdir(exist_ok=True)
    for f in (hero, links, about, stack, projects, stats):
        f("dark")
    used = (ROOT / "README.md").read_text("utf-8")
    fresh = {p["file"] for p in P["projects"]}
    for svg in OUT.glob("*.svg"):  # tidy images nothing uses any more
        if svg.name not in used and svg.stem.removeprefix("project-").removesuffix("-dark") not in fresh | {"projects"}:
            svg.unlink()
