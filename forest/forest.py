"""Draws a forest from the last year of GitHub contributions: one tree per week."""
import json
import math
import os
import random
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

W, H, GROUND = 1200, 430, 388
QUERY = """query($login: String!) { user(login: $login) { contributionsCollection {
  contributionCalendar { weeks { firstDay contributionDays { contributionCount } } } } } }"""

DAY = dict(
    sky=("#1b6cc6", "#5cb0ec", "#d6f0f7"), title="#ffffff",
    hills=("#8fc4d6", "#5fa3a4"), trees=(("#1d6b4f", "#2f8a57"), ("#17604d", "#277d52"), ("#25774f", "#41995a")),
    trunk="#3d3a34", meadow="#5fae4e", grass="#3f9148",
)
NIGHT = dict(
    sky=("#0e1a47", "#1e4380", "#4b93a6"), title="#f4f6e6",
    hills=("#2f6687", "#1d4a68"), trees=(("#0c2b40", "#15415a"), ("#0a2539", "#123a52"), ("#0f3147", "#1b4c62")),
    trunk="#081c2c", meadow="#0d2f3f", grass="#08222f",
)

STYLE = """
.t{transform-box:fill-box;transform-origin:50% 100%;animation:grow 1.1s cubic-bezier(.2,.9,.3,1.12) backwards}
.c{animation:drift 90s ease-in-out infinite alternate}
.r{transform-box:fill-box;transform-origin:50% 50%;animation:spin 120s linear infinite}
.f{animation:fly 9s ease-in-out infinite alternate}
.f use{animation:glow 3.4s ease-in-out infinite}
@keyframes grow{from{transform:scaleY(0)}}
@keyframes drift{to{transform:translateX(-46px)}}
@keyframes spin{to{transform:rotate(360deg)}}
@keyframes fly{33%{transform:translate(14px,-18px)}66%{transform:translate(-10px,-30px)}to{transform:translate(20px,-44px)}}
@keyframes glow{50%{opacity:.12}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
"""


def fetch_weeks(login, token):
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        {"Authorization": f"Bearer {token}"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        user = json.load(response)["data"]["user"]
    weeks = user["contributionsCollection"]["contributionCalendar"]["weeks"]
    return [(w["firstDay"], [d["contributionCount"] for d in w["contributionDays"]]) for w in weeks]


def points(pairs):
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in pairs)


def ground(x):
    return GROUND + 7 * math.sin(x / 170) + 4 * math.sin(x / 61)


def cedar_side(rng, x, base, height, side):
    """Outline of one half of a cedar, from the tip down to the trunk."""
    tiers = max(3, round(height / 17))
    half = 7 + height * 0.105
    outline = [(x, base - height)]
    for i in range(1, tiers + 1):
        y = base - height + height * 0.96 * i / tiers
        reach = half * (i / tiers) ** 0.75 * rng.uniform(0.84, 1.1)
        outline += [(x + side * reach, y + rng.uniform(0, 3)), (x + side * reach * 0.5, y - 1.5)]
    return outline + [(x, base - height * 0.05)]


def tree(rng, x, height, colors, trunk, delay):
    base = ground(x) + 4
    dark, light = rng.choice(colors)
    return (
        f'<g class="t" style="animation-delay:{delay:.2f}s">'
        f'<path d="M{x - 2:.1f} {base:.1f}v-{height * .12:.1f}h4v{height * .12:.1f}z" fill="{trunk}"/>'
        f'<polygon points="{points(cedar_side(rng, x, base, height, -1))}" fill="{dark}"/>'
        f'<polygon points="{points(cedar_side(rng, x, base, height, 1))}" fill="{light}"/></g>'
    )


def hills(rng, y, swell, size, color):
    outline, x = [(0, H)], -10.0
    while x < W + 10:
        top = y - swell * math.sin(x / 210 + swell) - swell * 0.5 * math.sin(x / 83)
        outline += [(x, top), (x + size / 2, top - size * rng.uniform(1, 2.3))]
        x += size
    return f'<polygon points="{points(outline + [(W, H)])}" fill="{color}"/>'


def cloud(rng):
    """A summer thunderhead: the same puffs drawn three times, from shade to light."""
    puffs = []
    for level in range(9):  # rows from the wide base to the narrow top
        spread = (225, 205, 170, 128, 104, 98, 88, 62, 28)[level]
        count = 3 + spread // 34
        for i in range(count):
            x = 1000 + 5 * level + spread * (2 * i / (count - 1) - 1) + rng.uniform(-9, 9)
            puffs.append((x, 318 - 29 * level + rng.uniform(-9, 9), rng.uniform(31, 45) - level))
    layers = (("#a5d0ea", 0, 0, 1), ("#d9eef8", 7, -7, 0.94), ("#ffffff", 14, -14, 0.82))
    return '<g class="c">' + "".join(
        f'<g fill="{color}">' + "".join(
            f'<circle cx="{x + dx:.0f}" cy="{y + dy:.0f}" r="{r * k:.0f}"/>' for x, y, r in puffs) + "</g>"
        for color, dx, dy, k in layers) + "</g>"


def night_sky(rng):
    stars = []
    while len(stars) < 130:
        x, y = rng.uniform(0, W), 300 * rng.random() ** 1.3
        if not (40 < x < 800 and 45 < y < 165):  # keep the title clean
            stars.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{rng.choice((.8, 1, 1.2, 1.9)):.1f}" opacity="{rng.uniform(.4, 1):.2f}"/>')
    star = points((1030 + 80 * math.sin(k * 2 * math.tau / 7), 118 - 80 * math.cos(k * 2 * math.tau / 7)) for k in range(7))
    return (
        f'<g fill="#eaf4ff">{"".join(stars)}</g>'
        '<circle cx="1030" cy="118" r="150" fill="url(#halo)"/>'
        '<g class="r" fill="none" stroke="#f7f3cf" stroke-opacity=".5" stroke-width="1.5">'
        f'<circle cx="1030" cy="118" r="90"/><circle cx="1030" cy="118" r="80"/><polygon points="{star}"/></g>'
        '<circle cx="1030" cy="118" r="38" fill="#fbf7dc"/>'
    )


def fireflies(rng, count):
    return "".join(
        f'<g class="f" style="animation-delay:-{rng.uniform(0, 9):.1f}s"><use href="#fly" x="{rng.uniform(20, W - 20):.0f}" '
        f'y="{rng.uniform(270, 415):.0f}" style="animation-delay:-{rng.uniform(0, 3.4):.1f}s"/></g>'
        for _ in range(count))


def render(weeks, palette, night):
    rng = random.Random(7)
    totals = [sum(days) for _, days in weeks]
    peak = max(totals) or 1
    step = W / len(weeks)
    trees = []
    for i, ((first_day, _), total) in enumerate(zip(weeks, totals)):
        if total:  # a week without contributions stays a clearing
            height = 34 + 172 * math.sqrt(total / peak)
            # seeded by date, so a tree keeps its shape between runs
            tree_rng = random.Random(first_day)
            x = step * (i + 0.5) + tree_rng.uniform(-5, 5)
            trees.append((height, tree(tree_rng, x, height, palette["trees"], palette["trunk"], i * 0.025)))
    trees.sort(key=lambda t: -t[0])

    meadow = points([(0, H)] + [(x, ground(x)) for x in range(0, W + 1, 20)] + [(W, H)])
    grass = [(0, H)]
    for x in range(0, W + 1, 6):
        grass += [(x, ground(x) + 27), (x + 3, ground(x) + 27 - rng.uniform(5, 17))]
    # shortcut: at most 80 fireflies so the animation stays light, raise it if busy weeks should look busier
    firefly_count = min(80, sum([n for _, days in weeks for n in days][-7:]))
    sky = "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in zip((0, 0.5, 0.92), palette["sky"]))
    title = Path(__file__).with_name("title-path.txt").read_text().strip()

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="morisummer: a forest grown from a year of GitHub contributions">
<style>{STYLE}</style>
<defs>
<linearGradient id="sky" x2="0" y2="1">{sky}</linearGradient>
<radialGradient id="halo"><stop stop-color="#f7f3cf" stop-opacity=".45"/><stop offset="1" stop-color="#f7f3cf" stop-opacity="0"/></radialGradient>
<radialGradient id="lamp"><stop stop-color="#fdffd0"/><stop offset=".22" stop-color="#e6f56a"/><stop offset=".3" stop-color="#d3ec4f" stop-opacity=".45"/><stop offset="1" stop-color="#c8e84a" stop-opacity="0"/></radialGradient>
<circle id="fly" r="11" fill="url(#lamp)"/>
<clipPath id="frame"><rect width="{W}" height="{H}" rx="18"/></clipPath>
</defs>
<g clip-path="url(#frame)">
<rect width="{W}" height="{H}" fill="url(#sky)"/>
{night_sky(rng) if night else cloud(rng)}
{hills(rng, 318, 16, 9, palette["hills"][0])}
{hills(rng, 352, 11, 14, palette["hills"][1])}
<path d="{title}" fill="{palette["title"]}"/>
<polygon points="{meadow}" fill="{palette["meadow"]}"/>
<g id="trees">{"".join(t for _, t in trees)}</g>
<polygon points="{points(grass + [(W, H)])}" fill="{palette["grass"]}"/>
{fireflies(rng, firefly_count) if night else ""}
</g>
</svg>
"""
    drawn = ET.fromstring(svg).find(".//*[@id='trees']")
    assert len(drawn) == sum(t > 0 for t in totals), "every active week must have a tree"
    return svg


if __name__ == "__main__":
    out = Path(sys.argv[1])
    weeks = fetch_weeks(os.environ["GITHUB_REPOSITORY_OWNER"], os.environ["GITHUB_TOKEN"])
    out.mkdir(parents=True, exist_ok=True)
    (out / "forest-day.svg").write_text(render(weeks, DAY, night=False))
    (out / "forest-night.svg").write_text(render(weeks, NIGHT, night=True))
