"""Draw every chart in RESULTS.md from the saved result files.  python3 charts.py"""
import json, re
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, numpy as np
H = Path(__file__).parent; OUT = H / "charts"; BLUE, ORANGE, GREY, INK, INK2, GRID, AXIS = "#257de0", "#f47230", "#b5b5b5", "#191919", "#666666", "#e7e7e7", "#c2c2c2"
plt.rcParams.update({"font.size": 10, "text.color": INK, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK, "axes.edgecolor": AXIS, "font.family": "DejaVu Sans"}); J = lambda p: json.loads((H / p).read_text())


def frame(ax, title, sub):
    ax.spines[["top", "right", "left"]].set_visible(False); ax.tick_params(length=0); ax.grid(axis="x", color=GRID, lw=0.8); ax.set_axisbelow(True); ax.figure.text(0.02, 0.97, title, fontsize=13, weight="bold", va="top"); ax.figure.text(0.02, 0.905, sub, fontsize=9.5, color=INK2, va="top")


def save(fig, name):
    OUT.mkdir(exist_ok=True); fig.savefig(OUT / name, dpi=170, facecolor="white"); plt.close(fig); print(name)


def table2():
    """Test 2's result table, read from its protocol: method -> top-10 hit rate."""
    t = (H / "PROTOCOL_2.md").read_text(); return {k.strip("* ").lower(): float(v) for k, v in re.findall(r"^\| ([^|]+) \| \**([\d.]+)%", t, re.M)}


def top10():
    a = table2(); L2 = a.pop("learned model"); b = [float(x) for x in re.search(r"1\. Average \|[^|]*\| ([\d.]+)% against ([\d.]+)%", (H / "PROTOCOL_3.md").read_text()).groups()]; t4 = (H / "PROTOCOL_4.md").read_text(); c = [float(re.search(p, t4).group(1)) for p in (r"\*\*Learned model\*\* \| \*\*([\d.]+)%", r"shared neighbours \(best simple rule\) \| ([\d.]+)%")]
    R = [("Test 2 · 2 fields, 2020–24", L2, max(a.values())), ("Test 3 · 25 new fields, 2020–24", *b), ("Test 4 · from 2008, to 2020", *c)]
    for t, y in ((5, "from 2008, to 2020"), (6, "from 2015, to 2020"), (7, "from 2015, to 2020")):
        s = J(f"test{t}/final.json")["summary"]; f = lambda k: 100 * s[k]["forward_top10"]; R.append((f"Test {t} · {y}", f("both_logistic"), max(f(k) for k in s if isinstance(s[k], dict) and k not in ("both_logistic", "merged", "titles_logistic"))))
    s = J("test8/final.json")["top10"]; R.append(("Test 8 · 2,000 random topics", 100 * s["both_logistic"], 100 * max(v for k, v in s.items() if k not in ("both_logistic", "merged")))); return R


def chart1():
    R = top10()[::-1]; fig, ax = plt.subplots(figsize=(8.6, 4.8)); fig.subplots_adjust(left=0.32, right=0.95, top=0.80, bottom=0.12); y = np.arange(len(R))
    for i, (n, l, b) in enumerate(R):
        ax.plot([b, l], [i, i], color=AXIS, lw=2, zorder=2); ax.text(l + 1.2, i, f"{l:.1f}", va="center", fontsize=9.5); ax.text(b - 1.2, i, f"{b:.1f}", va="center", ha="right", fontsize=9.5, color=INK2)
    ax.scatter([r[2] for r in R], y, s=70, color=GREY, zorder=3, label="Best simple rule", edgecolor="white", lw=1.5); ax.scatter([r[1] for r in R], y, s=70, color=BLUE, zorder=4, label="Learned method", edgecolor="white", lw=1.5); ax.set_yticks(y, [r[0] for r in R]); ax.set_xlim(0, 65); ax.set_xlabel("Top 10 ideas that were really combined later, %")
    frame(ax, "Tests 2–8: the learned method's top 10 beats the best simple rule", "Years and topics differ between tests, so compare within a row, not between rows"); ax.legend(loc="lower right", frameon=False, bbox_to_anchor=(1.0, 1.0), ncol=2, fontsize=9.5, handletextpad=0.3); save(fig, "1_top10_by_test.png")


def chart2():
    d = J("test8/final.json"); K = [("both_logistic", "Learned method"), ("merged", "Merged"), ("title_path", "Path, titles"), ("title_spread", "Spread, titles"), ("title_shared", "Shared neighbours, titles"), ("shared", "Shared neighbours, tags"), ("similarity", "Similarity, tags"), ("popularity", "Popularity, tags")]; K = sorted(K, key=lambda k: d["shuffled"][k[0]])
    fig, ax = plt.subplots(figsize=(8.6, 4.6)); fig.subplots_adjust(left=0.27, right=0.95, top=0.82, bottom=0.13); v = [100 * d["shuffled"][k] for k, _ in K]; ax.barh(range(len(K)), v, height=0.58, color=[BLUE if k in ("both_logistic", "merged") else GREY for k, _ in K]); [ax.text(x + 0.8, i, f"{x:.1f}", va="center", fontsize=9.5) for i, x in enumerate(v)]
    ax.axvline(50, color=INK2, lw=1, ls=(0, (4, 3))); ax.text(50.6, len(K) - 0.45, "guessing = 50", fontsize=9, color=INK2, va="bottom"); ax.set_ylim(-0.6, len(K) - 0.1); ax.set_yticks(range(len(K)), [n for _, n in K]); ax.set_xlim(0, 100); ax.set_xlabel("Real partner chosen over a partner from another random paper, %"); frame(ax, "Test 8: picking the real partner on 10,000 random papers", "Blue: our methods. Grey: simple rules. The learned method leads, by 1 point over the closest rule"); save(fig, "2_real_partner_test8.png")


def chart3():
    P = J("test9/published.json")["auc"]; o = J("test9/final.json"); fig, axs = plt.subplots(1, 2, figsize=(10.4, 5.4)); fig.subplots_adjust(left=0.21, right=0.96, top=0.80, bottom=0.11, wspace=0.72); ours = {"learned": "OURS: learned", "boosted": "OURS: boosted trees", "merged": "OURS: merged"}
    for ax, e, t in zip(axs, ("1", "3"), ("Linked by at least 1 paper", "Linked by at least 3 papers")):
        r = [(np.mean([v for k, v in x.items() if k.endswith("_" + e)]), n, False) for n, x in P.items() if sum(k.endswith("_" + e) for k in x) == 9] + [(o[k]["mean_link" + e], n, True) for k, n in ours.items()]; r.sort(); ax.barh(range(len(r)), [x[0] for x in r], height=0.6, color=[BLUE if x[2] else GREY for x in r]); [ax.text(x[0] + 0.006, i, f"{x[0]:.3f}", va="center", fontsize=9) for i, x in enumerate(r)]
        ax.set_yticks(range(len(r)), [x[1] for x in r], fontsize=9); ax.set_xlim(0.5, 1.07); ax.set_xticks([0.5, 0.6, 0.7, 0.8, 0.9, 1.0]); frame(ax, "", ""); ax.set_title(t, fontsize=10.5, loc="left"); ax.set_xlabel("Mean AUC over 9 versions (0.5 = guessing)")
    fig.text(0.02, 0.97, "Test 9: our methods against published ones on the public Science4Cast benchmark", fontsize=13, weight="bold", va="top"); fig.text(0.02, 0.915, "Blue: ours. Grey: scores published by others. Axis starts at 0.5. M5 left out: it reports only 13 of 18 versions", fontsize=9.5, color=INK2, va="top"); save(fig, "3_public_benchmark.png")


def chart4():
    o = J("test10/final.json"); x = [1, 2, 3, 5, 7, 10, 15, 20]; r = o["top10"]; fig, ax = plt.subplots(figsize=(8.6, 4.9)); fig.subplots_adjust(left=0.08, right=0.77, top=0.82, bottom=0.12)
    for v, c, n in (([100 * r[str(h)]["learned"] for h in x], BLUE, "Learned method"), ([100 * r[str(h)]["best"] for h in x], "#8a8a8a", "Best simple rule"), ([100 * o["random"][str(h)] for h in x], AXIS, "Random choice")):
        ax.plot(x, v, color=c, lw=2, marker="o", ms=7, mec="white", mew=1.5, zorder=3); ax.text(20.6, v[-1], f"{n}, {v[-1]:.0f}%", va="center", fontsize=9.5)
        for h in (5, 10, 15):
            j = x.index(h); up = c == BLUE; ax.text(h, v[j] + (3.5 if up or c == AXIS else -4.5), f"{v[j]:.0f}", ha="center", va="bottom" if up or c == AXIS else "top", fontsize=9, color=INK2)
    frame(ax, "Test 10: the lead holds from 1 to 20 years ahead", "Share of a topic's 10 best partners first linked within the given years. Six starting years, 1994 to 2019"); ax.grid(axis="x", visible=False); ax.grid(axis="y", color=GRID, lw=0.8); ax.set_xticks(x); ax.set_xlim(0, 20.3); ax.set_ylim(0, 100); ax.set_xlabel("Years ahead (20 years is exploratory: three starting years)"); ax.set_ylabel("Top 10, %"); save(fig, "4_years_ahead.png")


if __name__ == "__main__":
    print(top10()); chart1(); chart2()
    if (H / "test9/final.json").exists():
        chart3()
    if (H / "test10/final.json").exists():
        chart4()
