"""Train on 2023 fire events, test on 2024: will a new fire become large?"""
import json
from pathlib import Path

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, precision_recall_curve
from sklearn.model_selection import GridSearchCV, GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler

from events import FEATURES, build
from weather import WEATHER, add_weather
from wildfires import INK, PINK, style

X_COLS = FEATURES + WEATHER
NO_PLACE = [c for c in X_COLS if c not in ("abs_lat", "month")]
SKEWED = ["n_hot", "frp_sum", "frp_max", "frp_mean", "hull_km2", "precip", "precip30"]
THRESHOLDS = [5, 10, 15, 20, 25, 30, 40, 50]
BUDGET = 0.10
MIN_POSITIVES = 30
GREY = "#9a8a92"
LABELS = {"n_hot": "Hotspot count", "frp_sum": "Total FRP", "frp_max": "Max FRP", "frp_mean": "Mean FRP",
          "hull_km2": "Hull area", "n_passes": "Overpasses", "night_share": "Night share",
          "bt4_max": "Max brightness (I4)", "abs_lat": "Latitude (absolute)", "month": "Month",
          "tmax": "Max temperature", "rh": "Relative humidity", "wind_max": "Max wind", "precip": "Rain that day",
          "precip30": "Rain, previous 30 days"}
OUT = Path("results")


def recall_at_budget(y, score, frac=BUDGET):
    """Share of all large fires that land in the top `frac` of fires ranked by score."""
    y = np.asarray(y)
    k = int(np.ceil(frac * len(y)))
    top = np.argsort(-np.asarray(score), kind="stable")[:k]
    return y[top].sum() / y.sum()


def events_with_weather(year):
    path = Path("data") / f"events_wx_{year}.csv"
    if path.exists():
        return pd.read_csv(path, parse_dates=["day1", "last_day"])
    t = add_weather(build(year))
    t.to_csv(path, index=False)
    return t


def pick_threshold(train):
    rates = {t: (train.footprint_km2 >= t).mean() for t in THRESHOLDS}
    for t, r in rates.items():
        print(f"  footprint >= {t} km2: {r:.1%} of 2023 events")
    ok = [t for t, r in rates.items() if 0.03 <= r <= 0.10]
    return ok[-1] if ok else min(rates, key=lambda t: abs(rates[t] - 0.05))


def log_skewed(X, cols):
    X = X.copy()
    X[cols] = np.log1p(X[cols].clip(lower=0))
    return X


def logistic(cols):
    skewed = [c for c in SKEWED if c in cols]
    return make_pipeline(FunctionTransformer(log_skewed, kw_args={"cols": skewed}), SimpleImputer(strategy="median"),
                         StandardScaler(),
                         LogisticRegression(class_weight="balanced", max_iter=5000))


def boosted(X, y, groups):
    grid = GridSearchCV(HistGradientBoostingClassifier(class_weight="balanced", random_state=0),
                        {"learning_rate": [0.05, 0.1], "max_leaf_nodes": [15, 31], "min_samples_leaf": [20, 100]},
                        scoring="average_precision", cv=GroupKFold(n_splits=4), n_jobs=-1)
    grid.fit(X, y, groups=groups)
    print(f"  best HGB {grid.best_params_}, CV PR-AUC {grid.best_score_:.3f}")
    return grid.best_estimator_


def scores(row):
    return {"pr_auc": round(float(average_precision_score(row[0], row[1])), 3),
            "recall_at_10pct": round(float(recall_at_budget(row[0], row[1])), 3),
            "base_rate": round(float(np.mean(row[0])), 3), "positives": int(np.sum(row[0])), "n": len(row[0])}


def run_label(train, test, y_name, cols):
    ytr, yte = train[y_name].to_numpy(), test[y_name].to_numpy()
    lr = logistic(cols).fit(train[cols], ytr)
    hgb = boosted(train[cols], ytr, train.month)
    preds = {"Day-one size rule": test.n_hot.to_numpy(),
             "Logistic regression": lr.predict_proba(test[cols])[:, 1],
             "Gradient boosting": hgb.predict_proba(test[cols])[:, 1]}
    return hgb, preds, {k: scores((yte, p)) for k, p in preds.items()}


def by_country(test, y, preds):
    rows = []
    for c, idx in test.groupby("country").groups.items():
        yc = y[test.index.get_indexer(idx)]
        row = {"country": c.replace("_", " "), "events": len(yc), "large_fires": int(yc.sum())}
        for name, p in preds.items():
            pc = p[test.index.get_indexer(idx)]
            if yc.sum() < MIN_POSITIVES:
                row[f"{name}: recall at 10%"] = row[f"{name}: PR-AUC"] = "too few to score"
            else:
                row[f"{name}: recall at 10%"] = round(float(recall_at_budget(yc, pc)), 3)
                row[f"{name}: PR-AUC"] = round(float(average_precision_score(yc, pc)), 3)
        rows.append(row)
    return pd.DataFrame(rows)


def pr_chart(y, preds, threshold, path):
    colours = {"Day-one size rule": GREY, "Logistic regression": INK, "Gradient boosting": PINK}
    fig, ax = plt.subplots(figsize=(6.5, 5))
    for name, p in preds.items():
        prec, rec, _ = precision_recall_curve(y, p)
        ax.plot(rec, prec, color=colours[name], lw=2.2 if name == "Gradient boosting" else 1.6,
                label=f"{name} (PR-AUC {average_precision_score(y, p):.2f})")
    ax.axhline(y.mean(), color=GREY, ls=":", lw=1)
    ax.text(0.01, y.mean() + 0.01, f"random ranking ({y.mean():.1%} of fires are large)", color=GREY, ha="left",
            va="bottom", fontsize=8)
    ax.set_xlabel("Recall (share of large fires caught)", color=INK)
    ax.set_ylabel("Precision (share of alerts that were large)", color=INK)
    ax.set_title(f"2024 test year: fires that grew past {threshold} km²", color=INK, fontweight="bold")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.legend(frameon=False, labelcolor=INK, fontsize=9)
    style(ax)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def importance_chart(model, test, y, cols, path):
    r = permutation_importance(model, test[cols], y, scoring="average_precision", n_repeats=5, random_state=0,
                               n_jobs=-1)
    imp = pd.Series(r.importances_mean, index=[LABELS.get(c, c) for c in cols]).sort_values()
    fig, ax = plt.subplots(figsize=(6.5, 5))
    ax.barh(imp.index, imp.values, color=[PINK if v == imp.max() else INK for v in imp.values])
    ax.set_xlabel("Drop in PR-AUC when the feature is shuffled (2024)", color=INK)
    ax.set_title("What the model leans on (all day-one values)", color=INK, fontweight="bold")
    style(ax)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return imp.sort_values(ascending=False).round(4).to_dict()


def main():
    OUT.mkdir(exist_ok=True)
    train, test = events_with_weather(2023), events_with_weather(2024)
    print(f"{len(train)} events in 2023, {len(test)} in 2024")
    threshold = pick_threshold(train)
    for t in (train, test):
        t["large"] = (t.footprint_km2 >= threshold).astype(int)
        t["long"] = (t.days_active >= 4).astype(int)
    m = {"threshold_km2": threshold, "events_2023": len(train), "events_2024": len(test),
         "weather_missing_share": round(float(test[WEATHER].isna().any(axis=1).mean()), 3)}

    print("Main label: large footprint")
    hgb, preds, m["large"] = run_label(train, test, "large", X_COLS)
    y = test.large.to_numpy()
    pr_chart(y, preds, threshold, OUT / "pr_curves.png")
    by_country(test, y, preds).to_csv(OUT / "by_country.csv", index=False)
    m["importance"] = importance_chart(hgb, test, y, X_COLS, OUT / "importance.png")
    # The live map's "top 10%" band uses the 2024 cut, so its meaning matches the test result.
    cut = float(np.quantile(preds["Gradient boosting"], 1 - BUDGET))
    joblib.dump({"model": hgb, "columns": X_COLS, "threshold_km2": threshold, "alert_cut": cut},
                OUT / "model.joblib")

    print("Ablation: without latitude and month")
    _, _, m["large_no_lat_month"] = run_label(train, test, "large", NO_PLACE)
    print("Ablation: without weather")
    _, _, m["large_no_weather"] = run_label(train, test, "large", FEATURES)
    print("Second label: lasts 4 days or more")
    _, _, m["long"] = run_label(train, test, "long", X_COLS)

    # Where the main model misses: large 2024 fires it ranked outside the top 10%.
    p = preds["Gradient boosting"]
    missed = test[(y == 1) & (p < cut)]
    m["missed_by_country"] = missed.country.value_counts().to_dict()
    m["missed_by_month"] = missed.month.value_counts().sort_index().to_dict()

    (OUT / "metrics.json").write_text(json.dumps(m, indent=2, default=str))
    print(json.dumps({k: m[k] for k in ("threshold_km2", "large", "large_no_lat_month", "long")}, indent=2))


if __name__ == "__main__":
    main()
