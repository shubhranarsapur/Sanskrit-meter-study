"""Run: python test_chandas.py"""
import chandas as c

fails = 0


def expect(name, got, want):
    global fails
    ok = got == want
    fails += not ok
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  got={got!r} want={want!r}"))


expect("short open vowel", c.scan("ka"), "L")
expect("long vowel", c.scan("kā"), "G")
expect("e/o are long", c.scan("ke ko kai kau"), "GGGG")
expect("before conjunct", c.scan("kakta"), "GL")
expect("anusvara", c.scan("kaṃ"), "G")
expect("visarga", c.scan("kaḥ"), "G")
expect("cluster across word boundary", c.scan("ka kta"), "GL")
expect("single consonant stays light", c.scan("kata"), "LL")
expect("aspirate is one consonant", c.scan("kakhā"), "LG")
expect("devanagari = iast", c.scan("धर्मक्षेत्रे"), c.scan("dharmakṣetre"))
expect("MCL strict default is guru", c.scan("kapra"), "GL")
expect("MCL light flag", c.scan("kapra", mcl_light=True), "LL")
expect("MCL flag leaves other clusters", c.scan("kakta", mcl_light=True), "GL")
expect("avagraha adds no syllable", c.scan("so'pi"), c.scan("sopi"))


def synth(meter, free_val="G"):
    pat = c.expected_pattern(meter, anushtubh_mode="strict")
    return "".join({"L": "ka", "G": "kā", "x": "kā" if free_val == "G" else "ka"}[ch] for ch in pat)


for m in ["anushtubh", "indravajra", "upendravajra", "upajati", "vasantatilaka",
          "malini", "mandakranta", "shardulavikridita"]:
    for fv in ("G", "L"):
        expect(f"synthetic {m} (free={fv})", c.check(synth(m, fv), m)["status"], "valid")

v = list(c.expected_pattern("mandakranta").replace("x", "G"))
v[5] = "G" if v[5] == "L" else "L"
broken = "".join({"L": "ka", "G": "kā"}[ch] for ch in v)
expect("one wrong syllable -> near_miss", c.check(broken, "mandakranta")["status"], "near_miss")
expect("wrong meter is invalid", c.check(synth("malini"), "mandakranta")["status"], "invalid")

# Real verses typed from memory: smoke test only. Verify against a printed source.
REAL = {
    "meghaduta_1.1 (mandakranta)": ("mandakranta", """
        kaścit kāntāvirahaguruṇā svādhikārāt pramattaḥ
        śāpenāstaṅgamitamahimā varṣabhogyeṇa bhartuḥ
        yakṣaś cakre janakatanayāsnānapuṇyodakeṣu
        snigdhacchāyātaruṣu vasatiṃ rāmagiryāśrameṣu"""),
    "bhartrhari (upajati)": ("upajati", """
        bhogā na bhuktā vayam eva bhuktās
        tapo na taptaṃ vayam eva taptāḥ
        kālo na yāto vayam eva yātās
        tṛṣṇā na jīrṇā vayam eva jīrṇāḥ"""),
    "sarasvati_vandana (shardulavikridita)": ("shardulavikridita", """
        yā kundendutuṣārahāradhavalā yā śubhravastrāvṛtā
        yā vīṇāvaradaṇḍamaṇḍitakarā yā śvetapadmāsanā
        yā brahmācyutaśaṅkaraprabhṛtibhir devaiḥ sadā pūjitā
        sā māṃ pātu sarasvatī bhagavatī niḥśeṣajāḍyāpahā"""),
}
for name, (meter, verse) in REAL.items():
    r = c.check(verse, meter)
    expect(name, r["status"], "valid")

print("\nALL PASSED" if not fails else f"\n{fails} FAILED")
raise SystemExit(1 if fails else 0)
