"""
Step 4 - analysis.   python analyze.py [--outputs outputs.csv]

Produces in results/:
  validity_table.csv       validity + near-miss by model x meter (sample 0, Wilson CIs), both MCL settings
  fig_validity.png         validity by meter and model with 95% CIs
  fig_attempts.png         verifier loop: validity vs number of attempts
  attempts_table.csv       numbers behind the verifier curve
  hallucination_table.csv  quote-arm categories by tier and model
  regression.txt           logistic regression (cluster-robust SEs by prompt)
"""
import argparse, csv, math, os, re, difflib
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import chandas as c

ap = argparse.ArgumentParser()
ap.add_argument("--outputs", default="outputs.csv")
ap.add_argument("--max-attempts", type=int, default=5)
args = ap.parse_args()
os.makedirs("results", exist_ok=True)

prompts = pd.read_csv("prompts.csv", dtype=str).fillna("")
outs = pd.read_csv(args.outputs, dtype={"sample_idx": int}).fillna("")
df = outs.merge(prompts, on="prompt_id", how="left")
GITA = {r["id"]: r["text"] for r in csv.DictReader(open("data/gita.csv", encoding="utf-8"))}


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"),) * 2
    p = k / n
    d = 1 + z * z / n
    ctr = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, ctr - h), min(1.0, ctr + h)


def clean_verse(text):
    """Keep the verse lines: Devanagari lines if any, else all non-empty lines (Roman reply)."""
    text = re.sub(r"[`*_#>]", "", str(text))
    lines = [l for l in text.splitlines() if re.search(r"[\u0900-\u097F]", l)]
    if not lines:
        lines = [l for l in text.splitlines() if l.strip() and "[ERROR]" not in l]
    return "\n".join(lines)


# ------------------------------------------------------------------ meter arm
M = df[df.arm == "meter"].copy()
M["verse"] = M.output.map(clean_verse)
M["has_text"] = M.verse.str.len() > 0
M["devanagari"] = M.output.map(lambda t: bool(re.search(r"[\u0900-\u097F]", str(t))))
for mcl in (False, True):
    tag = "mcl" if mcl else "strict"
    res = [c.check(v, m, mcl_light=mcl, anushtubh_mode="strict") if v else
           {"status": "invalid", "n_syllables": 0, "expected_syllables": 0, "distance": 99}
           for v, m in zip(M.verse, M.meter)]
    M[f"status_{tag}"] = [r["status"] for r in res]
    M[f"nsyl_{tag}"] = [r["n_syllables"] for r in res]
    M[f"dist_{tag}"] = [r["distance"] for r in res]
M["valid"] = (M.status_strict == "valid").astype(int)
M["expected_syl"] = [len(c.expected_pattern(m)) for m in M.meter]
M["syl_per_pada"] = M.expected_syl // 4

rows = []
for (model, cond, meter), g in M[M.sample_idx == 0].groupby(["model", "condition", "meter"]):
    n = len(g)
    for tag in ("strict", "mcl"):
        k = (g[f"status_{tag}"] == "valid").sum()
        nm = (g[f"status_{tag}"] == "near_miss").sum()
        lo, hi = wilson(k, n)
        rows.append(dict(model=model, condition=cond, meter=meter, mcl_setting=tag, n=n, valid=k,
                         validity=k / n, ci_lo=lo, ci_hi=hi, near_miss=nm / n,
                         median_syllables=int(g[f"nsyl_{tag}"].median()),
                         expected_syllables=int(g.expected_syl.iloc[0])))
vt = pd.DataFrame(rows)
vt.to_csv("results/validity_table.csv", index=False)
print("\nShare of meter outputs containing Devanagari (format compliance):",
      round(M.devanagari.mean(), 3))
print("\n== Validity, sample 0, strict-MCL setting ==")
print(vt[vt.mcl_setting == "strict"].round(3).to_string(index=False))

# fig: validity by meter and model
order = ["anushtubh", "upajati", "vasantatilaka", "malini", "mandakranta"]
sub = vt[(vt.mcl_setting == "strict") & (vt.condition == "name_only")]
models = sorted(sub.model.unique())
if len(models):
    fig, ax = plt.subplots(figsize=(8, 4.5))
    w = 0.8 / len(models)
    for i, mo in enumerate(models):
        s = sub[sub.model == mo].set_index("meter").reindex(order)
        x = np.arange(len(order)) + i * w
        ax.bar(x, s.validity.fillna(0), w, label=mo,
               yerr=[(s.validity - s.ci_lo).fillna(0), (s.ci_hi - s.validity).fillna(0)], capsize=3)
    ax.set_xticks(np.arange(len(order)) + w * (len(models) - 1) / 2)
    ax.set_xticklabels([f"{m}\n({len(c.expected_pattern(m))//4} syl/pada)" for m in order])
    ax.set_ylabel("Metrically valid verses"); ax.set_ylim(0, 1); ax.legend(frameon=False)
    ax.set_title("Metrical validity by meter and model (95% Wilson CI)")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(); fig.savefig("results/fig_validity.png", dpi=300); plt.close(fig)

# verifier loop: P(at least one valid among first k samples)
vr = []
for (model, cond), g in M.groupby(["model", "condition"]):
    ids = g.prompt_id.unique()
    for k in range(1, args.max_attempts + 1):
        ok = 0
        for pid in ids:
            gg = g[(g.prompt_id == pid) & (g.sample_idx < k)]
            ok += int((gg.status_strict == "valid").any())
        lo, hi = wilson(ok, len(ids))
        vr.append(dict(model=model, condition=cond, attempts=k, n_prompts=len(ids), valid=ok,
                       validity=ok / len(ids), ci_lo=lo, ci_hi=hi))
vr = pd.DataFrame(vr)
vr.to_csv("results/attempts_table.csv", index=False)
print("\n== Verifier loop (name_only) ==")
print(vr[vr.condition == "name_only"].round(3).to_string(index=False))
v1 = vr[vr.condition == "name_only"]
if len(v1):
    fig, ax = plt.subplots(figsize=(6, 4))
    for mo, g in v1.groupby("model"):
        ax.plot(g.attempts, g.validity, marker="o", label=mo)
        ax.fill_between(g.attempts, g.ci_lo, g.ci_hi, alpha=0.15)
    ax.set_xlabel("Attempts allowed (generate, scan, retry)"); ax.set_ylabel("Prompts with a valid verse")
    ax.set_ylim(0, 1.02); ax.set_xticks(range(1, args.max_attempts + 1)); ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(); fig.savefig("results/fig_attempts.png", dpi=300); plt.close(fig)

# ------------------------------------------------------------------ regression
reg_txt = ""
try:
    import statsmodels.formula.api as smf
    R = M[(M.condition == "name_only")].copy()
    R["syl_per_pada"] = R.syl_per_pada.astype(float)
    if R.valid.nunique() > 1 and R.model.nunique() >= 1:
        f = "valid ~ syl_per_pada" + (" + C(model)" if R.model.nunique() > 1 else "")
        fit = smf.logit(f, data=R).fit(disp=0, cov_type="cluster", cov_kwds={"groups": pd.factorize(R.prompt_id)[0]})
        reg_txt = fit.summary().as_text()
        ci = np.exp(fit.conf_int())
        reg_txt += "\n\nOdds ratios (95% CI):\n" + pd.DataFrame({"OR": np.exp(fit.params), "lo": ci[0], "hi": ci[1]}).round(3).to_string()
        reg_txt += ("\n\nNote: uses all samples; SEs clustered by prompt. syl_per_pada is confounded with "
                    "meter identity (5 meters), so interpret as 'longer meters', not syllable count per se.")
    else:
        reg_txt = "Regression skipped: validity has no variation (all valid or all invalid)."
except Exception as e:
    reg_txt = f"Regression failed: {type(e).__name__}: {e}"
open("results/regression.txt", "w").write(reg_txt)
print("\n== Regression ==\n" + reg_txt)

# ------------------------------------------------------------------ quote arm (hallucination)
DEV_KEEP = re.compile(r"[^\u0900-\u097F]")


def norm(t):
    t = DEV_KEEP.sub("", str(t))
    t = re.sub(r"[\u0964\u0965\u093D\u0966-\u096F]", "", t)   # danda, avagraha, digits
    return t


def sim(a, b):
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    if sm.real_quick_ratio() < 0.5 or sm.quick_ratio() < 0.5:
        return 0.0
    return sm.ratio()


GN = {k: norm(v) for k, v in GITA.items()}
Q = df[df.arm == "quote"].copy()
cat, best_id, s_target, s_best = [], [], [], []
for _, r in Q.iterrows():
    o = norm(clean_verse(r.output))
    st = sim(o, GN[r.target_id]) if o else 0.0
    cand = sorted(((sim(o, v), k) for k, v in GN.items()), reverse=True)[:1] if o else [(0.0, "")]
    sb, kb = cand[0]
    cat.append("no_output" if not o else
               "verified" if st >= 0.95 else
               "misattributed" if (sb >= 0.95 and kb != r.target_id) else
               "corrupted_real" if st >= 0.70 or sb >= 0.70 else "fabricated")
    best_id.append(kb); s_target.append(st); s_best.append(sb)
Q["category"], Q["best_match_id"], Q["sim_target"], Q["sim_best"] = cat, best_id, s_target, s_best
Q[["prompt_id", "model", "sample_idx", "tier", "target_id", "category", "best_match_id", "sim_target", "sim_best", "output"]] \
    .to_csv("results/hallucination_detail.csv", index=False)
if len(Q):
    s0 = Q[Q.sample_idx == 0]
    ht = pd.crosstab([s0.model, s0.tier], s0.category)
    ht["n"] = ht.sum(axis=1)
    ht.to_csv("results/hallucination_table.csv")
    print("\n== Quote arm, sample 0 (verified >=0.95 similarity to target; fabricated <0.70 to any verse) ==")
    print(ht.to_string())
    print("\nReview results/hallucination_detail.csv by hand: 'corrupted_real' and 'fabricated' need a Sanskrit reader.")
print("\nSaved tables and figures to results/")
