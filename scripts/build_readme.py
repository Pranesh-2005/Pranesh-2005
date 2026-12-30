"""Draws the animated 3D SVGs used by README.md. Standard library only.

GitHub shows README images without JavaScript, so the 3D is plain CSS inside the
SVG. The camera is orthographic, which makes every wall a simple 2D matrix:
    ground point (x, y) at height z  ->  (x cos t - y sin t,  P (x sin t + y cos t) - Q z)
Only four keyframe sets (ground, upright, wall along x, wall along y) move the
whole scene, and they share one clock, so faces never drift apart.

    python scripts/build_readme.py            refresh live numbers, then draw
    python scripts/build_readme.py --offline  draw from scripts/data.json
    python scripts/build_readme.py --check    self-check the projection
"""
import base64, json, math, os, random, sys, urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "scripts/data.json"
USER, OWN = "Pranesh-2005", "Pranesh-2005/github-readme-stats-fast"
PACKAGES = "turnloop ragobserve guardix doctok txtemo pyagentlens pg-infra redis-infra pycalgo".split()
DOWNLOADS = "3,900+"  # PyPI total across all packages, updated by hand
PITCH = math.radians(33)
P, Q = math.sin(PITCH), math.cos(PITCH)
YAW, SWAY, PERIOD, STEPS = 25, 12, 18, 36

# repo, label, merged PRs, (x, y) on desktop, (x, y) on phone, footprint
REPOS = [
    ("home-assistant/core", "Home Assistant", 1, (-400, -165), (-85, -365), 84),
    ("Significant-Gravitas/AutoGPT", "AutoGPT", 1, (-240, -165), (85, -365), 84),
    ("huggingface/transformers", "Transformers", 1, (-80, -165), (-165, -230), 84),
    ("ggml-org/llama.cpp", "llama.cpp", 1, (80, -165), (0, -230), 84),
    ("docling-project/docling", "Docling", 1, (240, -165), (165, -230), 78),
    ("assafelovic/gpt-researcher", "GPT Researcher", 1, (400, -165), (-165, -95), 76),
    ("google/adk-python", "Google ADK", 1, (-320, 0), (0, -95), 72),
    ("pipecat-ai/pipecat", "Pipecat", 2, (-160, 0), (165, -95), 72),
    ("neuml/txtai", "txtai", 2, (0, 0), (-165, 40), 72),
    ("StarTrail-org/PixelRAG", "PixelRAG", 1, (160, 0), (0, 40), 72),
    ("Arize-ai/openinference", "OpenInference", 2, (320, 0), (165, 40), 72),
]

THEMES = {
    "dark": dict(top="#13294b", edge_y="#0c1c36", edge_x="#081427", grid="#24426e", wy="#1f4272", wx="#14305a",
                 roof="#2d5a94", win="#0e2344", lit="#64ffda", warm="#ffb454", ink="#e6f1ff", sub="#a8b2d1",
                 pill="#0a192f", line="#35588a", face="#e6fff8", side="#1c8f79", side2="#0f5a4e", road="#2b5080"),
    "light": dict(top="#dfe9f5", edge_y="#bccde2", edge_x="#a3b8d2", grid="#c3d3e6", wy="#ffffff", wx="#d3dfee",
                  roof="#f4f8fd", win="#c5d5e8", lit="#12b095", warm="#f08c1a", ink="#0a192f", sub="#48587a",
                  pill="#ffffff", line="#a9bdd8", face="#0a192f", side="#12a088", side2="#0b7564", road="#a9bfdb"),
}


def call(url, body=None):
    headers = {"User-Agent": "readme-builder"}
    if os.getenv("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    req = urllib.request.Request(url, body and json.dumps(body).encode(), headers)
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def load(offline):
    """Live numbers. Anything that fails to load keeps its last saved value."""
    data = json.loads(DATA.read_text()) if DATA.exists() else {"stars": {}, "weeks": []}
    if offline:
        return data
    for repo in [r[0] for r in REPOS] + [OWN]:
        try:
            data["stars"][repo] = int(call(f"https://api.github.com/repos/{repo}")["stargazers_count"])
        except Exception as e:
            print(f"kept saved stars for {repo}: {e}", file=sys.stderr)
    try:
        q = "{user(login:\"%s\"){contributionsCollection{contributionCalendar{weeks{contributionDays{contributionCount weekday}}}}}}" % USER
        weeks = call("https://api.github.com/graphql", {"query": q})["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
        data["weeks"] = [[[d["weekday"], d["contributionCount"]] for d in w["contributionDays"]] for w in weeks]
    except Exception as e:
        print(f"kept saved contributions: {e}", file=sys.stderr)
    DATA.write_text(json.dumps(data) + "\n")
    return data


def n(v):
    return f"{v:.2f}".rstrip("0").rstrip(".") if abs(v) > .004 else "0"


def matrices(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return {
        "g": f"rotate({n(deg)}deg)",
        "u": f"rotate({n(-deg)}deg)",
        "a": f"matrix({c:.5f},{P * s:.5f},0,1,0,0)",
        "b": f"matrix({s:.5f},{-P * c:.5f},0,1,0,0)",
    }


def still_css():
    return "".join(f".{k}{{transform:{v}}}" for k, v in matrices(YAW).items())


def motion_css():
    out = [f".{k}{{transform:{v};animation:{k} {PERIOD}s linear infinite}}" for k, v in matrices(YAW).items()]
    frames = [(i / STEPS, matrices(YAW + SWAY * math.sin(math.tau * i / STEPS))) for i in range(STEPS + 1)]
    for k in "guab":
        out.append(f"@keyframes {k}{{" + "".join(f"{n(t * 100)}%{{transform:{m[k]}}}" for t, m in frames) + "}")
    return "".join(out)


def ground(body):
    return f'<g transform="scale(1 {P:.5f})"><g class="g">{body}</g></g>'


def upright(x, y, body, z=0):
    """A screen-aligned frame standing on ground point (x, y). Goes inside one shared ground()."""
    return (f'<g transform="translate({n(x)} {n(y)})"><g class="u"><g transform="scale(1 {1 / P:.5f})">'
                  f'<g transform="translate(0 {n(-z * Q)})">{body}</g></g></g></g>')


def windows(width, h, rng, chance):
    dim, lit = [], []
    cols = max(2, int(width // 15))
    gap = width / cols
    for r in range(int((h - 16) // 17)):
        for c in range(cols):
            d = f"M{n(c * gap + gap / 2 - 3.5)} {n(-h + 11 + r * 17)}h7v9h-7z"
            (lit if rng.random() < chance else dim).append(d)
    return "".join(dim), "".join(lit)


def box(x, y, w, d, z, h, t, rng, col=None, chance=.2):
    """Box centred on (x, y). Drawn from its front corner, so three faces share one frame."""
    wy, wx, roof = col or (t["wy"], t["wx"], t["roof"])
    walls = ""
    for cls, x0, width, fill in (("a", -w, w, wy), ("b", 0, d, wx)):
        inner = f'<path fill="{fill}" stroke="{fill}" stroke-width=".7" d="M0 0h{n(width)}v{n(-h)}h{n(-width)}z"/>'
        if chance:
            dim, lit = windows(width, h, rng, chance)
            inner += f'<path fill="{t["win"]}" d="{dim}"/><path fill="{t["lit"]}" d="{lit}"/>'
        walls += f'<g class="{cls}"><g transform="scale(1 {Q:.5f}) translate({n(x0)} 0)">{inner}</g></g>'
    top = (f'<g transform="translate(0 {n(-h * Q)})">'
           + ground(f'<path fill="{roof}" stroke="{roof}" stroke-width=".7" d="M0 0h{n(-w)}v{n(-d)}h{n(w)}z"/>') + "</g>")
    return upright(x + w / 2, y + d / 2, walls + top, z)


def height(count):
    return 50 + max(0, math.log10(max(count, 1)) - 3) * 66


def short(count):
    return f"{count / 1000:.0f}k" if count >= 10000 else f"{count / 1000:.1f}k" if count >= 1000 else str(count)


def font(name, file):
    data = base64.b64encode((ROOT / "scripts/fonts" / file).read_bytes()).decode()
    return f'@font-face{{font-family:{name};src:url(data:font/woff2;base64,{data}) format("woff2")}}'


def hero(theme, phone, count):
    t, rng = THEMES[theme], random.Random(7)
    W, H, cx, cy = (640, 748, 318, 491) if phone else (1200, 750, 590, 428)
    hx, y0, y1 = (245, -435, 225) if phone else (440, -235, 205)
    name_y, size, name_w = (170, 71, 440) if phone else (145, 122, 780)
    fs = 19
    total = sum(r[2] for r in REPOS)

    grid = "".join(f"M{x} {y0}V{y1}" for x in range(-hx + 35, hx, 35))
    grid += "".join(f"M{-hx} {y}H{hx}" for y in range(y0 + 35, y1, 35))
    slab = box(0, (y0 + y1) / 2, 2 * hx, y1 - y0, -30, 30, t, rng, (t["edge_y"], t["edge_x"], t["top"]), 0)
    # nudge labels that would touch a neighbour at the end of the sway
    lift = {"Home Assistant": 30, "AutoGPT": 22, "Transformers": 11, "Google ADK": 11, "PixelRAG": 11} if phone else {"Transformers": 9}
    roads, towers, labels = "", [], ""
    for i, (repo, label, prs, desk, mob, foot) in enumerate(REPOS):
        x, y = mob if phone else desk
        foot *= .92 if phone else 1
        h = height(count[repo]) * (.8 if phone else 1)
        # the beam leaves the name, runs up the street, then turns in to the tower's front door
        lane = x + (foot / 2 + 18 if y < y_front(phone) else 0)
        path = f"M{n(lane)} {name_y - 20}V{n(y + foot / 2 + 14)}H{n(x)}V{n(y + foot / 2)}"
        delay = f"animation-delay:-{i * .62:.2f}s"
        roads += (f'<path d="{path}" stroke="{t["road"]}" stroke-width="5"/>'
                  f'<path class="beam" pathLength="100" style="{delay}" d="{path}" stroke="{t["lit"]}" stroke-width="5"/>')
        body = ""
        if h > 170:
            low = wall = h * .66
            body += box(x, y, foot, foot, 0, low, t, rng) + box(x, y, foot * .66, foot * .66, low, h - low, t, rng)
        else:
            wall = h
            body += box(x, y, foot, foot, 0, h, t, rng)
        # the beam finishes by climbing the corner of the tower
        body += upright(x + foot / 2, y + foot / 2, f'<path class="beam" pathLength="100" style="{delay}" '
                        f'd="M0 0V{n(-wall * Q)}" stroke="{t["lit"]}" stroke-width="3.5"/>')
        # one amber beacon on the roof per merged PR
        for k in range(prs):
            body += box(x + (k - (prs - 1) / 2) * 26, y, 15, 15, h, 11, t, rng, (t["warm"],) * 3, 0)
        towers.append((y, x, body))
        text = f"{label} {short(count[repo])}"
        pw = len(text) * fs * .54 + 20
        ly = -(h + 11) * Q - 25 - lift.get(label, 0)
        labels += upright(x, y, f'<rect x="{n(-pw / 2)}" y="{n(ly - 16)}" width="{n(pw)}" height="31" rx="6" fill="{t["pill"]}" stroke="{t["line"]}"/>'
                          f'<text y="{n(ly + 6.5)}" text-anchor="middle" font-size="{fs}" fill="{t["ink"]}">{escape(label)}'
                          f'<tspan fill="{t["warm"] if theme == "dark" else "#a85a00"}"> {short(count[repo])}</tspan></text>')
    towers.sort(key=lambda b: (b[0], b[1]))

    # letters are extruded by stacking slices along the ground, back to front
    depth, letters = 10, ""
    for j in range(depth + 1):
        fill = t["face"] if j == depth else t["side2"] if j < 2 else t["side"]
        letters += upright(0, name_y + (j - depth) * 3.1,
                           f'<g class="a"><text transform="scale(1 {Q:.5f})" class="n" font-size="{size}" '
                           f'text-anchor="middle" textLength="{name_w}" fill="{fill}">PRANESH</text></g>')

    if phone:
        copy = (f'<text x="28" y="50" font-size="31" fill="{t["ink"]}">AI engineer building LLM agents</text>'
                f'<text x="28" y="84" font-size="22" fill="{t["sub"]}">{total} pull requests merged into {len(REPOS)} AI projects</text>'
                f'<text x="28" y="726" font-size="21" fill="{t["sub"]}">Taller tower, more stars. One amber light per merged PR.</text>')
    else:
        copy = (f'<text x="1170" y="58" text-anchor="end" font-size="34" fill="{t["ink"]}">AI engineer building LLM agents</text>'
                f'<text x="1170" y="92" text-anchor="end" font-size="22" fill="{t["sub"]}">{total} pull requests merged into {len(REPOS)} AI projects</text>'
                f'<text x="30" y="700" font-size="19" fill="{t["sub"]}">Taller tower, more stars.</text>'
                f'<text x="30" y="726" font-size="19" fill="{t["sub"]}">One amber light per merged PR.</text>')

    names = ", ".join(r[1] for r in REPOS)
    return page(W, H, f"Pranesh: AI engineer building LLM agents. {total} pull requests merged into {names}.",
                f'<g transform="translate({cx} {cy}) scale({.85 if phone else 1})">{ground(slab)}'
                + ground(f'<path d="{grid}" stroke="{t["grid"]}" fill="none"/><g fill="none" stroke-linejoin="round">{roads}</g>'
                         + "".join(b[2] for b in towers) + letters + labels) + f"</g>{copy}", motion_css())


def page(w, h, title, body, css=""):
    css = (font("U", "name.woff2") + font("A", "text.woff2") + "text{font-family:A,Arial,sans-serif}.n{font-family:U,Arial Black,sans-serif}"
           + css + ".beam{stroke-dasharray:16 104;animation:beam 5.6s linear infinite}@keyframes beam{from{stroke-dashoffset:16}to{stroke-dashoffset:-104}}"
           "@media (prefers-reduced-motion:reduce){*{animation:none!important}}")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img">'
            f"<title>{escape(title)}</title><style>{css}</style>{body}</svg>")


def plain(theme):
    """Neutral block colours. White city walls would vanish on GitHub's white page."""
    t = THEMES[theme]
    return ("#b9cbe2", "#94abc9", "#d9e4f1") if theme == "light" else (t["wy"], t["wx"], t["roof"])


def numbers(theme, phone, data):
    """Three 3D blocks with a number on the front wall. Still, so the hero keeps the attention."""
    t, body = THEMES[theme], ""
    items = [(str(len(PACKAGES)), ("Python packages", "on PyPI"), "lit"), (DOWNLOADS, ("PyPI downloads", "in total"), "lit"),
             (f'{data["stars"][OWN]:,}', ("stars on my GitHub", "stats generator"), "warm")]
    W, H, gap, scale, y, fs = (640, 250, 208, .56, 92, 23) if phone else (1200, 340, 400, 1, 172, 25)
    for i, (num, label, accent) in enumerate(items):
        w, h, d, x = 300, 105, 70, W / 2 + (i - 1) * gap
        face = (f'<g class="a"><text transform="scale(1 {Q:.5f}) translate({-w / 2} -36)" class="n" font-size="{66 if len(num) < 5 else 56}" '
                f'text-anchor="middle" fill="{t[accent] if theme == "dark" else t["face"]}">{num}</text></g>')
        body += (f'<g transform="translate({n(x)} {y}) scale({scale})">'
                 + ground(box(0, 0, w + 24, d + 24, -14, 14, t, random, (t[accent],) * 3, 0)
                 + box(0, 0, w, d, 0, h, t, random, plain(theme), 0)
                 + upright(w / 2, d / 2, face)) + "</g>"
                 + "".join(f'<text x="{n(x)}" y="{H - 40 + k * 29}" font-size="{fs}" text-anchor="middle" fill="{t["ink"]}">{part}</text>'
                           for k, part in enumerate(label)))
    return page(W, H, "; ".join(f"{a} {' '.join(b)}" for a, b, _ in items), body, still_css())


GLOBE = [  # one list per ring, top to bottom
    "docker linux git pypi".split(),
    "langgraph postgresql fastapi redis react githubactions supabase".split(),
    "python huggingface pytorch langchain modelcontextprotocol ollama crewai vllm claude modal".split(),
    "tensorflow numpy pandas scikitlearn onnx opencv jupyter".split(),
    "go openjdk n8n gradio".split(),
]


def tint(color, theme):
    """Lift brand colours that would vanish on this background."""
    rgb = [int(color[i:i + 2], 16) for i in (1, 3, 5)]
    lum = (.299 * rgb[0] + .587 * rgb[1] + .114 * rgb[2]) / 255
    if theme == "dark" and lum < .36:
        return "#e6f1ff" if lum < .12 else "#" + "".join(f"{int(c + (255 - c) * .4):02x}" for c in rgb)
    if theme == "light" and lum > .62:
        return "#" + "".join(f"{int(c * .68):02x}" for c in rgb)
    return color


def globe(theme):
    """Icons orbit on five rings. Each icon has a far copy and a near copy, so near ones always cover far ones."""
    t, icons = THEMES[theme], json.loads((ROOT / "scripts/icons.json").read_text())
    R, tilt, period, far, near, css, rings = 235, math.radians(18), 20, "", "", "", ""
    ct, st, steps = math.cos(tilt), math.sin(tilt), 36
    for k, names in enumerate(GLOBE):
        lat = math.radians(56 - 28 * k)
        cl, sl = math.cos(lat), math.sin(lat)
        rings += f'<ellipse cy="{n(-R * sl * ct)}" rx="{n(R * cl)}" ry="{n(R * cl * st)}"/>'
        frames = {"f": "", "b": ""}
        for i in range(steps + 1):
            a = math.tau * i / steps
            depth = cl * math.cos(a) * ct + sl * st
            pos = (f"transform:translate({n(R * cl * math.sin(a))}px,{n(-R * sl * ct + R * cl * math.cos(a) * st)}px) "
                   f"scale({.86 + .34 * depth:.3f})")
            frames["f"] += f"{n(100 * i / steps)}%{{{pos};opacity:{n(.55 + .45 * depth) if depth >= 0 else 0}}}"
            frames["b"] += f"{n(100 * i / steps)}%{{{pos};opacity:{n(.5 + .32 * depth) if depth < 0 else 0}}}"
        for c, body in frames.items():
            css += f"@keyframes {c}{k}{{{body}}}.{c}{k}{{animation:{c}{k} {period}s linear infinite}}"
        for j, name in enumerate(names):
            color, d = icons[name]
            tile = (f'<circle r="31" fill="{t["pill"]}" stroke="{t["line"]}"/>'
                    f'<path transform="translate(-18 -18) scale(1.5)" fill="{tint(color, theme)}" d="{d}"/>')
            # a negative delay places the icon on its ring; paused frames keep the layout for reduced motion
            style = f'style="animation-delay:-{period * (j / len(names) + k * .07):.2f}s"'
            far += f'<g class="b{k}" {style}>{tile}</g>'
            near += f'<g class="f{k}" {style}>{tile}</g>'
    glow = (f'<radialGradient id="s" cx=".38" cy=".3"><stop stop-color="{t["roof"]}"/>'
            f'<stop offset="1" stop-color="{t["top"]}" stop-opacity=".35"/></radialGradient>')
    svg = page(600, 580, "Rotating globe of the tools I use, listed in text below",
               f'<g transform="translate(300 285)">{far}{glow}<circle r="{R - 34}" fill="url(#s)" opacity=".75"/>'
               f'<g fill="none" stroke="{t["line"]}" stroke-dasharray="2 7">{rings}</g>{near}</g>', css)
    return svg.replace("*{animation:none!important}", "*{animation-play-state:paused!important}")


PROJECTS = [
    ("turnloop", "turnloop", ["Agentic coding harness", "built from scratch.", "Context compaction cuts", "input tokens by 28%."]),
    ("ragobserve", "RagObserve", ["Local-first tracing and", "evaluation for RAG.", "Tracing overhead cut", "136x, to 2.8 ms."]),
    ("cloudlens", "CloudLens", ["AWS operations run by", "a supervisor and five", "specialist agents, with", "human approval."]),
    ("stats-fast", "readme-stats-fast", ["GitHub stats cards and", "a GitHub Action, used on", "this very page.", ""]),
]


def project(key, title, lines, theme, data):
    t, rng, boxes, extra = THEMES[theme], random.Random(4), [], ""
    mint, warm = (t["side"], t["side2"], t["lit"]), (t["warm"],) * 3
    if theme == "dark":
        warm = ("#d98f35", "#a86a20", t["warm"])
    else:
        warm = ("#e08417", "#b96a0d", "#ffab4a")
    if key == "turnloop":  # the agent loop: a light runs around the ring
        for i in range(10):
            a = math.tau * i / 10
            x, y = 82 * math.cos(a), 82 * math.sin(a)
            lit = f'<g class="chase" style="animation-delay:{i * .3 - 3:.1f}s">{box(x, y, 32, 32, 0, 34, t, rng, mint, 0)}</g>'
            boxes.append((x, y, box(x, y, 32, 32, 0, 34, t, rng, plain(theme), 0) + lit))
    elif key == "ragobserve":  # to scale: 379.8 ms against 2.8 ms
        for x, h, c, label in ((-48, 150, plain(theme), "379.8 ms"), (52, 150 * 2.8 / 379.8, mint, "2.8 ms")):
            boxes.append((x, 0, box(x, 0, 60, 60, 0, h, t, rng, c, 0)))
            extra += upright(x, 0, f'<text y="{n(-h * Q - 26)}" text-anchor="middle" font-size="19" fill="{t["ink"]}">{label}</text>')
    elif key == "cloudlens":  # one supervisor, five specialists
        for i in range(5):
            a = math.tau * i / 5 + .3
            x, y = 92 * math.cos(a), 92 * math.sin(a)
            line = f'd="M0 0L{n(x)} {n(y)}" stroke-width="5"'
            boxes.append((-999, i, f'<path {line} stroke="{t["lit"]}"/>'))
            boxes.append((x, y, box(x, y, 34, 34, 0, 42, t, rng, plain(theme), 0)))
        boxes.append((0, 0, box(0, 0, 46, 46, 0, 92, t, rng, mint, 0)))
    else:  # the last 30 days of real contributions
        days = [c for w in data["weeks"] for _, c in w][-30:]
        for i, c in enumerate(days):
            x, y = (i % 6) * 32 - 80, (i // 6) * 32 - 64
            h = 5 + min(math.sqrt(c), 7) * 13
            boxes.append((x, y, box(x, y, 26, 26, 0, h, t, rng, warm if c >= 10 else mint if c else plain(theme), 0)))
        lines = [*lines[:3], f'{data["stars"][OWN]} stars.']
    yaw = math.radians(YAW)
    boxes.sort(key=lambda b: -9999 if b[0] == -999 else b[0] * math.sin(yaw) + b[1] * math.cos(yaw))
    text = "".join(f'<text x="34" y="{128 + i * 33}" font-size="23" fill="{t["sub"]}">{escape(l)}</text>' for i, l in enumerate(lines))
    body = (f'<rect x="2" y="2" width="586" height="286" rx="14" fill="{t["pill"]}" stroke="{t["line"]}"/>'
            f'<text x="34" y="74" font-size="36" fill="{t["ink"]}">{title}</text>{text}'
            f'<g transform="translate(448 {212 if key == "ragobserve" else 185})">{ground("".join(b[2] for b in boxes) + extra)}</g>')
    css = still_css() + ".chase{opacity:0;animation:chase 3s linear infinite}@keyframes chase{0%{opacity:1}45%{opacity:0}}"
    return page(590, 290, f"{title}: {' '.join(lines)}", body, css)


def calendar(theme, phone, data):
    """A year of contributions as solid blocks. Phones show the latest half so the blocks stay readable."""
    t = THEMES[theme]
    c, s = math.cos(math.radians(14)), math.sin(math.radians(14))
    cell, size = 19.5, 16.5
    ramp = ([t["roof"], "#1c6f73", "#23a08c", "#3fd0b0", t["lit"]] if theme == "dark"
            else ["#c3d3e6", "#a5dccf", "#62c5b1", "#25a890", "#0b7564"])

    def shade(color, k):
        return "#" + "".join(f"{int(int(color[i:i + 2], 16) * k):02x}" for i in (1, 3, 5))

    def pt(x, y, z):
        return f"{x * c - y * s:.1f} {P * (x * s + y * c) - z * Q:.1f}"

    out, total, best = "", 0, 0
    skip = max(0, len(data["weeks"]) - 26) if phone else 0
    for i, week in enumerate(data["weeks"], -skip):
        for day, count in week:
            total, best = total + count, max(best, count)
            if i < 0:
                continue
            level = 0 if not count else 1 if count < 3 else 2 if count < 6 else 3 if count < 12 else 4
            x, y, h = i * cell, day * cell, 4 + min(math.sqrt(count), 7.5) * 17
            x2, y2, col = x + size, y + size, ramp[level]
            out += (f'<path fill="{shade(col, .74)}" d="M{pt(x, y2, 0)}L{pt(x2, y2, 0)}L{pt(x2, y2, h)}L{pt(x, y2, h)}z"/>'
                  f'<path fill="{shade(col, .54)}" d="M{pt(x2, y2, 0)}L{pt(x2, y, 0)}L{pt(x2, y, h)}L{pt(x2, y2, h)}z"/>'
                  f'<path fill="{col}" d="M{pt(x, y, h)}L{pt(x2, y, h)}L{pt(x2, y2, h)}L{pt(x, y2, h)}z"/>')
    if phone:
        body = (f'<g transform="translate(70 190)">{out}</g>'
                f'<text x="24" y="46" font-size="38" fill="{t["ink"]}">{total:,} contributions</text>'
                f'<text x="24" y="80" font-size="24" fill="{t["sub"]}">in the last year. Latest six months shown.</text>')
    else:
        body = (f'<g transform="translate(100 165)">{out}</g>'
                f'<text x="1160" y="60" font-size="40" text-anchor="end" fill="{t["ink"]}">{total:,} contributions</text>'
                f'<text x="1160" y="94" font-size="24" text-anchor="end" fill="{t["sub"]}">in the last year, best day {best}</text>')
    return page(640 if phone else 1200, 380 if phone else 420, f"{total:,} contributions in the last year, best day {best}", body)


BUTTONS = [("portfolio", "pranesh.site"), ("linkedin", "LinkedIn"), ("huggingface", "Hugging Face"), ("pypi", "PyPI"), ("email", "Email me")]


def button(label, theme, main):
    """The portfolio is the one raised, solid key. The others are quiet outlines."""
    t = THEMES[theme]
    if main:
        shape = "".join(f'<rect x="4" y="{12 - j}" width="172" height="46" rx="10" fill="{"#0b7564" if j < 8 else "#64ffda"}"/>' for j in range(9))
    else:
        shape = f'<rect x="4" y="6" width="172" height="46" rx="10" fill="none" stroke="{t["sub"]}" stroke-width="1.5"/>'
    return page(180, 62, label, f'{shape}<text x="90" y="{34 if main else 36}" font-size="20" text-anchor="middle" '
                                f'fill="{"#0a192f" if main else t["ink"]}">{label}</text>')


def y_front(phone):
    """Towers behind this line need a side lane, because another tower stands in front."""
    return 20 if phone else -50


def check():
    """The nested frames must land where the projection formula says."""
    for deg in (YAW - SWAY, YAW, YAW + SWAY):
        a = math.radians(deg)
        c, s = math.cos(a), math.sin(a)
        x, y, length = 120, -80, 50
        base = (x * c - y * s, P * (x * s + y * c))
        ma = [float(v) for v in matrices(deg)["a"][7:-1].split(",")]
        want = ((x + length) * c - y * s, P * ((x + length) * s + y * c))
        got = (base[0] + ma[0] * length, base[1] + ma[1] * length)
        assert max(abs(p - q) for p, q in zip(want, got)) < .01
        mb = [float(v) for v in matrices(deg)["b"][7:-1].split(",")]
        want = (x * c - (y - length) * s, P * (x * s + (y - length) * c))
        got = (base[0] + mb[0] * length, base[1] + mb[1] * length)
        assert max(abs(p - q) for p, q in zip(want, got)) < .01
        assert c > 0 and s > 0, "a hidden wall would become visible"
    print("projection ok")


if __name__ == "__main__":
    if "--check" in sys.argv:
        check()
        sys.exit()
    data = load("--offline" in sys.argv)
    files = {}
    for th in THEMES:
        files |= {f"hero-{th}": hero(th, False, data["stars"]), f"hero-phone-{th}": hero(th, True, data["stars"]),
                  f"globe-{th}": globe(th),
                  f"numbers-{th}": numbers(th, False, data), f"numbers-phone-{th}": numbers(th, True, data),
                  f"calendar-{th}": calendar(th, False, data), f"calendar-phone-{th}": calendar(th, True, data)}
        files |= {f"button-{key}-{th}": button(label, th, key == "portfolio") for key, label in BUTTONS}
        files |= {f"project-{key}-{th}": project(key, title, lines, th, data) for key, title, lines in PROJECTS}
    (ROOT / "assets").mkdir(exist_ok=True)
    for name, svg in files.items():
        (ROOT / "assets" / f"{name}.svg").write_text(svg, encoding="utf-8", newline="\n")
    print(len(files), "files,", sum(len(v) for v in files.values()) // 1024, "KB")
