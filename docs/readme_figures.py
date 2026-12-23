"""Draw the README's watch list (large fires caught at a 10% budget) and its 2024 season strips."""
import json
from pathlib import Path

HERE = Path(__file__).parent
THEMES = {
    "dark": dict(bg="#121214", ink="#f2eef0", soft="#b0a9ad", line="#37343a", hot="#ff5c9a"),
    "light": dict(bg="#faf6f7", ink="#1d181b", soft="#665d62", line="#ddd3d7", hot="#d1206a"),
}


def svg(height, c, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 {height}" font-family="-apple-system,\'Segoe UI\',Helvetica,Arial,sans-serif" font-size="21">'
            f'<rect width="1200" height="{height}" rx="6" fill="{c["bg"]}"/>{"".join(body)}</svg>')


def watch_list(c):
    scores = json.loads((HERE.parent / "results/metrics.json").read_text())["large"]
    out = [f'<text x="40" y="50" fill="{c["soft"]}">Each dot is 1% of the fires that grew large in 2024. Pink ones were on the list.</text>']
    for x0, name, key in ((40, "Pick the most hotspots", "Day-one size rule"), (640, "Pick with my model", "Gradient boosting")):
        caught = round(scores[key]["recall_at_10pct"] * 100)
        out.append(f'<text x="{x0}" y="104" font-size="28" fill="{c["ink"]}">{name}</text>')
        for i in range(100):
            x, y = x0 + 12 + i % 20 * 26, 140 + i // 20 * 30
            on = i < caught
            out.append(f'<circle cx="{x}" cy="{y}" r="9" fill="{c["hot"] if on else "none"}" stroke="{c["hot"] if on else c["soft"]}" stroke-width="1.5"/>')
        out.append(f'<text x="{x0}" y="326" font-size="40" fill="{c["ink"]}">{caught} caught<tspan font-size="21" fill="{c["soft"]}" dx="14">{100 - caught} missed</tspan></text>')
    return svg(356, c, out)


def seasons(c):
    places = json.loads((HERE / "days_2024.json").read_text())["places"]
    x = lambda day: 200 + day * 960 / 366
    out = [f'<text x="40" y="44" fill="{c["soft"]}">Fires that grew large, by the day they started</text>']
    for m, (name, day) in enumerate(zip("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), (0, 31, 60, 91, 121, 152, 182, 213, 244, 274, 305, 335))):
        out.append(f'<text x="{x(day):.0f}" y="84" font-size="17" fill="{c["soft"]}">{name}</text><path d="M{x(day):.0f} 94V480" stroke="{c["line"]}"/>')
    fires = places["All four"]["fires"]
    gaps = [d for d in range(2, 352) if not fires[d]]  # no fires in any country; the ends of the year are excluded on purpose
    assert len(gaps) == 19
    out += [f'<rect x="{x(d):.1f}" y="94" width="{960 / 366 + .2:.1f}" height="386" fill="{c["soft"]}" opacity=".35"/>' for d in gaps]
    for i, place in enumerate(("Australia", "Brazil", "Canada", "United States")):
        base, large = 188 + i * 95, places[place]["large"]
        bars = "".join(f"M{x(d + .5):.1f} {base}v-{n * 0.95:.1f}" for d, n in enumerate(large) if n)  # one scale for all four
        out.append(f'<text x="40" y="{base - 22}" fill="{c["ink"]}">{place}</text><text x="40" y="{base + 2}" font-size="18" fill="{c["soft"]}">{sum(large):,}</text>'
                   f'<path d="M200 {base}H1160" stroke="{c["line"]}"/><path d="{bars}" stroke="{c["hot"]}" stroke-width="2.3"/>')
    out.append(f'<rect x="200" y="492" width="14" height="16" fill="{c["soft"]}" opacity=".35"/>'
               f'<text x="224" y="506" font-size="17" fill="{c["soft"]}">no detections in any of the four countries</text>')
    out.append(f'<text x="1160" y="506" text-anchor="end" font-size="17" fill="{c["soft"]}">busiest day: 88 in Canada</text>')
    assert max(max(p["large"]) for n, p in places.items() if n != "All four") == max(places["Canada"]["large"]) == 88
    return svg(524, c, out)


if __name__ == "__main__":
    for theme, colours in THEMES.items():
        (HERE / f"media/watch-{theme}.svg").write_text(watch_list(colours), encoding="utf-8")
        (HERE / f"media/seasons-{theme}.svg").write_text(seasons(colours), encoding="utf-8")
