"""Animated figures for the README, written to docs/media/*.gif (GitHub gives GIFs a play/pause button). Run from the repository root after model.py."""
import io
import sys
from pathlib import Path

import joblib
from sklearn.metrics import average_precision_score, precision_recall_curve
import matplotlib
matplotlib.use("Agg")  # no window; the Tk backend crashed on exit
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image

sys.path.insert(0, ".")
from events import CELL_KM, clean, load_year, track  # noqa: E402
from model import GREY, X_COLS, events_with_weather, logistic, recall_at_budget  # noqa: E402
from wildfires import INK, PINK, style, to_km  # noqa: E402

OUT = Path("docs/media")
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]
# Two 2024 US fires that both grew past 10 km²: one ranked near the top on day one, one ranked low.
CAUGHT, MISSED = "United_States-2024-12606", "United_States-2024-10443"


def frame(fig, bg="white"):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=100, facecolor=bg)
    buf.seek(0)
    return Image.open(buf).convert("RGB")


def save(frames, name, ms, hold=6):
    frames = frames + [frames[-1]] * hold  # pause on the last frame before looping
    frames[0].save(OUT / name, save_all=True, append_images=frames[1:], duration=ms, loop=0, optimize=True)
    print("wrote", OUT / name, len(frames), "frames")


def scored_2024():
    bundle = joblib.load("results/model.joblib")
    t = pd.read_csv("data/events_wx_2024.csv", parse_dates=["day1", "last_day"])
    t["risk"] = bundle["model"].predict_proba(t[bundle["columns"]])[:, 1]
    t["large"] = t.footprint_km2 >= bundle["threshold_km2"]
    return t, bundle["threshold_km2"]


def budget_sweep(t):
    """Recall as the alert budget grows from 1% to 30% of new fires."""
    budgets = np.arange(1, 31)
    model = [100 * recall_at_budget(t.large, t.risk, b / 100) for b in budgets]
    size = [100 * recall_at_budget(t.large, t.n_hot, b / 100) for b in budgets]
    frames = []
    for i in range(len(budgets)):
        fig, ax = plt.subplots(figsize=(7, 4.4))
        ax.plot(budgets, budgets, color=GREY, ls=":", lw=1)
        ax.text(30.5, 34, "random ranking", color=GREY, fontsize=8, ha="right")
        ax.plot(budgets[:i + 1], size[:i + 1], color=GREY, lw=2, label="Hotspot count")
        ax.plot(budgets[:i + 1], model[:i + 1], color=PINK, lw=2.6, label="Gradient boosting")
        ax.scatter([budgets[i]] * 2, [size[i], model[i]], color=[GREY, PINK], zorder=3, s=30)
        ax.axvline(10, ymax=0.88, color=INK, lw=0.6, alpha=0.3)
        ax.set(xlim=(0, 31), ylim=(0, 100))
        ax.set_xlabel("List size (% of new fires)", color=INK)
        ax.set_ylabel("Large fires on the list (%)", color=INK)
        ax.set_title(f"Top {budgets[i]}% of new fires, 2024", color=INK, fontweight="bold", loc="left")
        ax.text(1, 92, f"gradient boosting {model[i]:.0f}%   hotspot count {size[i]:.0f}%", color=INK, fontsize=10)
        ax.legend(frameon=False, loc="lower right", labelcolor=INK, fontsize=9)
        style(ax)
        fig.tight_layout()
        frames.append(frame(fig))
        plt.close(fig)
    save(frames, "budget.gif", 160, hold=12)


def pr_sweep(t):
    """Precision-recall curves drawn left to right, with each ranking's precision at the current recall."""
    train = events_with_weather(2023)
    _, thr = scored_2024()
    train["large"] = train.footprint_km2 >= thr
    lr = logistic(X_COLS).fit(train[X_COLS], train.large)
    preds = {"Hotspot count": (t.n_hot, GREY, 1.6), "Logistic regression": (lr.predict_proba(t[X_COLS])[:, 1], INK, 1.6),
             "Gradient boosting": (t.risk, PINK, 2.4)}
    curves = {k: precision_recall_curve(t.large, p)[:2] for k, (p, _, _) in preds.items()}
    frames = []
    for r in np.linspace(0.05, 1, 20):
        fig, ax = plt.subplots(figsize=(6.5, 5))
        ax.axhline(t.large.mean(), color=GREY, ls=":", lw=1)
        ax.text(0.01, t.large.mean() + 0.01, f"random ranking ({t.large.mean():.1%} of fires are large)", color=GREY,
                fontsize=8, va="bottom")
        lines = []
        for k, (p, c, w) in preds.items():
            prec, rec = curves[k]
            keep = rec <= r
            at = np.interp(r, rec[::-1], prec[::-1])  # precision at the current recall
            ax.plot([r, *rec[keep]], [at, *prec[keep]], color=c, lw=w, label=f"{k} (PR-AUC {average_precision_score(t.large, p):.2f})")
            ax.scatter([r], [at], color=c, s=28, zorder=3)
            lines.append(f"{k.lower()}: {at:.0%}")
        ax.axvline(r, color=INK, lw=0.6, alpha=0.3)
        ax.set(xlim=(0, 1), ylim=(0, 1))
        ax.set_xlabel("Recall (share of large fires on the list)", color=INK)
        ax.set_ylabel("Precision (share of the list that grew large)", color=INK)
        ax.set_title(f"Precision at {r:.0%} recall, 2024", color=INK, fontweight="bold", loc="left")
        ax.text(0.98, 0.62, "precision\n" + "\n".join(lines), color=INK, fontsize=9, ha="right", va="top",
                bbox={"facecolor": "white", "edgecolor": "none", "pad": 3})
        ax.legend(labelcolor=INK, fontsize=9, facecolor="white", edgecolor="none", framealpha=1)
        style(ax)
        fig.tight_layout()
        frames.append(frame(fig))
        plt.close(fig)
    save(frames, "pr_curves.gif", 350, hold=8)


def fire_points(row):
    """Re-track the hotspots around one event and return that event's detections with a day number."""
    df = clean(load_year("United_States", 2024))
    d = pd.to_datetime(df.acq_date)
    box = (df.latitude.between(row.lat - 0.6, row.lat + 0.6) & df.longitude.between(row.lon - 0.8, row.lon + 0.8)
           & d.between(row.day1 - pd.Timedelta(days=3), row.last_day + pd.Timedelta(days=3)))
    sub = track(df[box])
    sub["day"] = (pd.to_datetime(sub.acq_date) - row.day1).dt.days + 1
    first = sub[(sub.day == 1) & (sub.event >= 0)]
    eid = first.loc[((first.latitude - row.lat) ** 2 + (first.longitude - row.lon) ** 2).idxmin(), "event"]
    return sub[sub.event == eid]


def km_axes(pts, row):
    x = (pts.longitude - row.lon) * 111.32 * np.cos(np.radians(row.lat))
    y = (pts.latitude - row.lat) * 110.57
    return x.to_numpy(), y.to_numpy()


def two_fires(t, name="two_fires.gif", bg="white", ink=INK, grey=GREY):
    rows = {k: t[t.event_id == k].iloc[0] for k in (CAUGHT, MISSED)}
    pts = {k: fire_points(r) for k, r in rows.items()}
    xy = {k: km_axes(pts[k], rows[k]) for k in rows}
    pct = t.risk.rank(pct=True)
    # one grid per fire, so the running footprint can only grow and ends at the published value
    cells = {k: pd.Series(map(tuple, np.floor(to_km(p.latitude, p.longitude, p.latitude.mean(), p.longitude.mean()) / CELL_KM)),
                          index=p.index) for k, p in pts.items()}
    for k, r in rows.items():
        assert abs(cells[k].nunique() * CELL_KM ** 2 - r.footprint_km2) < 0.01, k
    days = max(int(p.day.max()) for p in pts.values())
    span = max(np.ptp(v) for pair in xy.values() for v in pair) + 4  # km; one scale for both panels
    frames = []
    for d in range(1, days + 1):
        fig, axes = plt.subplots(1, 2, figsize=(9, 4.6))
        for ax, k in zip(axes, (CAUGHT, MISSED)):
            p, (x, y), r = pts[k], xy[k], rows[k]
            seen = (p.day <= d).to_numpy()
            today = (p.day == d).to_numpy()
            day1 = (p.day == 1).to_numpy()
            ax.scatter(x[seen & ~today], y[seen & ~today], s=6, color=grey, alpha=0.5, lw=0)
            ax.scatter(x[today], y[today], s=10, color=ink, lw=0)
            ax.scatter(x[day1], y[day1], s=18, color=PINK, lw=0, zorder=3)
            area = cells[k][seen].nunique() * CELL_KM ** 2
            rank = 100 * (1 - pct[t.event_id == k].iloc[0])
            caught = r.risk >= t.risk.quantile(0.9)
            ax.set_title(f"Ranked in the top {rank:.0f}% on day 1",
                         color=PINK if caught else ink, fontsize=10, fontweight="bold", loc="left")
            ax.text(0.02, 0.02, f"day {min(d, int(p.day.max()))}   footprint {area:.0f} km²", transform=ax.transAxes,
                    color=ink, fontsize=9)
            cx, cy = (x.min() + x.max()) / 2, (y.min() + y.max()) / 2
            ax.set(xlim=(cx - span / 2, cx + span / 2), ylim=(cy - span / 2, cy + span / 2), aspect="equal")
            ax.set_xlabel("km east", color=ink, fontsize=8)
            ax.set_ylabel("km north", color=ink, fontsize=8)
            style(ax)
            ax.set_facecolor(bg)
            ax.tick_params(colors=ink)
            for spine in ax.spines.values():
                spine.set_color(ink)
        fig.suptitle("Two United States fires, 2024. Pink: detections on day 1", color=ink, fontsize=11, x=0.02,
                     ha="left")
        fig.tight_layout()
        frames.append(frame(fig, bg))
        plt.close(fig)
    save(frames, name, 700, hold=4)


def season(t):
    """New fires by month across 2024, large fires in pink."""
    regions = {"Americas": (-170, -30, -35, 72), "Australia": (112, 155, -44, -9)}
    frames = []
    for m in range(1, 13):
        fig, axes = plt.subplots(1, 2, figsize=(9.5, 4.6), gridspec_kw={"width_ratios": [1.15, 1]})
        g = t[t.month == m]
        for ax, (name, (w, e, s, n)) in zip(axes, regions.items()):
            bg = t[t.lon.between(w, e) & t.lat.between(s, n)]
            ax.scatter(bg.lon, bg.lat, s=1, color="#eee6ea", lw=0)
            here = g[g.lon.between(w, e) & g.lat.between(s, n)]
            small, big = here[~here.large], here[here.large]
            ax.scatter(small.lon, small.lat, s=2, color=INK, alpha=0.35, lw=0)
            ax.scatter(big.lon, big.lat, s=14, color=PINK, lw=0)
            ax.set(xlim=(w, e), ylim=(s, n), aspect="equal", xticks=[], yticks=[])
            ax.set_anchor("N")  # panel titles level
            ax.set_title(f"{name}: {len(here):,} new fires, {len(big):,} large", color=INK, fontsize=9,
                         loc="left")
            for sp in ax.spines.values():
                sp.set_visible(False)
        fig.suptitle(f"{MONTHS[m - 1]} 2024", color=INK, fontsize=13, fontweight="bold", x=0.02, ha="left")
        fig.tight_layout()
        frames.append(frame(fig))
        plt.close(fig)
    save(frames, "season.gif", 900, hold=2)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    t, _ = scored_2024()
    budget_sweep(t)
    pr_sweep(t)
    season(t)
    two_fires(t)
    two_fires(t, "two_fires-dark.gif", "#131314", "#e8e6e3", "#9a9a9a")


if __name__ == "__main__":
    main()
