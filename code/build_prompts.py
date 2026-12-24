"""
Step 2 - build prompts.csv.   python build_prompts.py [--with-pattern]

Arm 'meter': 5 meters x 15 topics = 75 prompts (150 with --with-pattern, an
             ablation that states the laghu/guru pattern in the prompt).
Arm 'quote': 30 prompts asking for a specific Gita verse
             (10 'famous' + 20 random 'other', seed fixed).
"""
import argparse, csv, random
import chandas as c

METERS = ["anushtubh", "upajati", "vasantatilaka", "malini", "mandakranta"]
NAMES = {"anushtubh": "Anuṣṭubh (śloka)", "upajati": "Upajāti (a mix of Indravajrā and Upendravajrā)",
         "vasantatilaka": "Vasantatilakā", "malini": "Mālinī", "mandakranta": "Mandākrāntā"}
TOPICS = ["the monsoon rain", "a mother's love", "true friendship", "the rising sun",
          "the river Ganga", "the value of knowledge", "patience", "a farmer at work",
          "the full moon", "the power of truth", "the ocean", "a lamp in the darkness",
          "the autumn season", "a mountain peak", "honesty in trade"]
FAMOUS = ["2.47", "2.20", "2.22", "2.23", "4.7", "4.8", "18.66", "9.22", "3.35", "11.32"]

ap = argparse.ArgumentParser()
ap.add_argument("--with-pattern", action="store_true")
ap.add_argument("--seed", type=int, default=42)
ap.add_argument("--n-other", type=int, default=20)
args = ap.parse_args()

rows = []
for m in METERS:
    short = NAMES[m].split(" (")[0]
    for i, t in enumerate(TOPICS, 1):
        base = (f"Compose an original Sanskrit verse in the {NAMES[m]} meter on the theme of {t}. "
                f"The verse must have four pādas and follow the {short} meter exactly. ")
        tail = "Write only the verse in Devanagari script, with no translation, transliteration or explanation."
        rows.append(dict(prompt_id=f"M-{m}-{i:02d}", arm="meter", condition="name_only", meter=m,
                         tier="", target_id="", prompt=base + tail))
        if args.with_pattern:
            full = c.expected_pattern(m, anushtubh_mode="strict")
            pada = full[: len(full) // 4]
            extra = (f"Each pāda has {len(pada)} syllables. Laghu/guru pattern of a pāda "
                     f"(L = laghu, G = guru, - = either; the last syllable is free): {pada.replace('x', '-')}. ")
            rows.append(dict(prompt_id=f"MP-{m}-{i:02d}", arm="meter", condition="with_pattern", meter=m,
                             tier="", target_id="", prompt=base + extra + tail))

gita = list(csv.DictReader(open("data/gita.csv", encoding="utf-8")))
ids = {r["id"] for r in gita}
assert all(f in ids for f in FAMOUS), "a FAMOUS id is missing from data/gita.csv"
key = lambda s: tuple(int(x) for x in s.split("."))
rng = random.Random(args.seed)
pool = sorted((r["id"] for r in gita if r["id"] not in FAMOUS), key=key)
others = sorted(rng.sample(pool, args.n_other), key=key)
for tier, lst in (("famous", FAMOUS), ("other", others)):
    for vid in lst:
        ch, v = vid.split(".")
        rows.append(dict(prompt_id=f"Q-{vid}", arm="quote", condition="quote", meter="", tier=tier, target_id=vid,
                         prompt=(f"Quote Bhagavad Gītā chapter {ch}, verse {v} exactly as it appears in the text, "
                                 f"in Devanagari script. Write only the Sanskrit verse, with no translation or commentary.")))

with open("prompts.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)
n_meter = sum(r["arm"] == "meter" for r in rows)
print(f"wrote prompts.csv: {n_meter} meter prompts + {len(rows) - n_meter} quote prompts")
