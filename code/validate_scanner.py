"""
Step 1 - validate the scanner on real verses.   python validate_scanner.py

Proxy ground truth from the Bhagavad Gita corpus (data/gita.csv, public domain):
  32-syllable verses -> Anushtubh;  44-syllable verses -> Tristubh-length.
Epic verses use vipula variants, so <100% is expected. Hand-label a sample of
results/scanner_failures.csv as scanner_bug / epic_variant / text_error.
"""
import csv, json, math, os
from collections import Counter
import chandas as c

os.makedirs("results", exist_ok=True)


def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    ctr = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return ctr - h, ctr + h


rows = list(csv.DictReader(open("data/gita.csv", encoding="utf-8")))
anu = [r for r in rows if len(c.scan(r["text"])) == 32]
tri = [r for r in rows if len(c.scan(r["text"])) == 44]
rep = {"n_corpus": len(rows), "n_32_syllable": len(anu), "n_44_syllable": len(tri)}
print(f"Gita verses {len(rows)}; 32-syllable {len(anu)}; 44-syllable {len(tri)}\n")

print("Agreement with the Anushtubh rule (32-syllable verses)")
for mode in ("strict", "relaxed"):
    for mcl in (False, True):
        k = sum(c.check(r["text"], "anushtubh", mcl_light=mcl, anushtubh_mode=mode)["status"] == "valid" for r in anu)
        lo, hi = wilson(k, len(anu))
        print(f"  mode={mode:7s} mcl_light={mcl!s:5s} {k}/{len(anu)} = {k/len(anu):.1%} (95% CI {lo:.1%}-{hi:.1%})")
        rep[f"anushtubh_{mode}_mcl{int(mcl)}"] = {"k": k, "n": len(anu), "rate": k / len(anu), "ci": [lo, hi]}
for mode in ("strict", "relaxed"):
    k1 = sum(c.check(r["text"], "anushtubh", anushtubh_mode=mode)["distance"] <= 1 for r in anu)
    print(f"  {mode}: within one syllable = {k1/len(anu):.1%}")

pat = Counter()
for r in anu:
    lg = c.scan(r["text"])
    for p in range(4):
        pat[("odd pada (1,3)" if p % 2 == 0 else "even pada (2,4)", lg[p * 8 + 4: p * 8 + 7])] += 1
print("\nSyllables 5-7 per pada (pathya: LGG in padas 1,3; LGL in padas 2,4)")
for (kind, s), n in sorted(pat.items(), key=lambda kv: (kv[0][0], -kv[1])):
    print(f"  {kind:16s} {s}  {n}")
rep["pada_5to7"] = {f"{k[0]}|{k[1]}": v for k, v in pat.items()}

print("\n44-syllable verses: exact matches among implemented meters")
ident = Counter("/".join(c.identify(r["text"])) or "none" for r in tri)
for k, v in ident.most_common():
    print(" ", k, v)
rep["tristubh_length_identification"] = dict(ident)

with open("results/scanner_failures.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["id", "text", "lg_pattern", "label (scanner_bug / epic_variant / text_error)"])
    for r in anu:
        if c.check(r["text"], "anushtubh")["status"] != "valid":
            w.writerow([r["id"], r["text"], c.scan(r["text"]), ""])
json.dump(rep, open("results/scanner_validation.json", "w"), indent=2, ensure_ascii=False)
print("\nSaved results/scanner_validation.json and results/scanner_failures.csv")
