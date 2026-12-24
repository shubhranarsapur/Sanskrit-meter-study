"""
Step 3 - collect model outputs.  RUN THIS ON YOUR OWN MACHINE (needs API keys).

  pip install anthropic openai google-genai
  export ANTHROPIC_API_KEY=...  OPENAI_API_KEY=...  GOOGLE_API_KEY=...
  python run_models.py --models anthropic:<model-id> openai:<model-id> google:<model-id> --samples 5

Use the exact model IDs from each provider's current docs. Each prompt is sampled
`--samples` times at a fixed temperature. Sample 0 is used for the main validity
rates (independent prompts); samples 0..k-1 give the verifier-loop curve offline.
Results append to outputs.csv and the run resumes if interrupted.
"""
import argparse, csv, os, time

ap = argparse.ArgumentParser()
ap.add_argument("--models", nargs="+", required=True, help="provider:model-id")
ap.add_argument("--samples", type=int, default=5, help="samples per METER prompt")
ap.add_argument("--quote-samples", type=int, default=1, help="samples per QUOTE prompt (1 is enough)")
ap.add_argument("--sleep", type=float, default=0.0, help="seconds to pause after each call (rate limits)")
ap.add_argument("--temperature", type=float, default=1.0)
ap.add_argument("--max-tokens", type=int, default=4096)
ap.add_argument("--prompts", default="prompts.csv")
ap.add_argument("--out", default="outputs.csv")
args = ap.parse_args()


_TEMP_OK = {}          # provider -> whether the installed SDK accepts a temperature setting
_CLIENTS = {}          # provider -> client, created once and kept alive (a discarded client is closed)


def _client(provider):
    if provider not in _CLIENTS:
        if provider == "anthropic":
            import anthropic
            _CLIENTS[provider] = anthropic.Anthropic()
        elif provider == "openai":
            from openai import OpenAI
            _CLIENTS[provider] = OpenAI()
        elif provider == "google":
            from google import genai
            _CLIENTS[provider] = genai.Client()
    return _CLIENTS[provider]


def call(provider, model, prompt):
    if provider == "anthropic":
        client = _client("anthropic")
        kw = dict(model=model, max_tokens=args.max_tokens,
                  messages=[{"role": "user", "content": prompt}])
        if _TEMP_OK.get("anthropic", True):
            try:
                r = client.messages.create(temperature=args.temperature, **kw)
            except TypeError:
                _TEMP_OK["anthropic"] = False
                print("  NOTE: this Anthropic SDK/model rejects 'temperature'; using the default. "
                      "Report this in the paper (default sampling temperature).")
                r = client.messages.create(**kw)
        else:
            r = client.messages.create(**kw)
        text = "".join(b.text for b in r.content if getattr(b, "type", "") == "text")
        if not text.strip():
            raise RuntimeError(f"empty text (stop_reason={getattr(r, 'stop_reason', '?')}); raise --max-tokens")
        return text
    if provider == "openai":
        client = _client("openai")
        kw = dict(model=model, messages=[{"role": "user", "content": prompt}])
        if _TEMP_OK.get("openai", True):
            try:
                r = client.chat.completions.create(temperature=args.temperature, **kw)
            except Exception as e:
                if "temperature" not in str(e).lower():
                    raise
                _TEMP_OK["openai"] = False
                print("  NOTE: this OpenAI model rejects 'temperature'; using the default.")
                r = client.chat.completions.create(**kw)
        else:
            r = client.chat.completions.create(**kw)
        text = r.choices[0].message.content or ""
        if not text.strip():
            raise RuntimeError("empty text; raise --max-tokens")
        return text
    if provider == "google":
        from google.genai import types
        r = _client("google").models.generate_content(
            model=model, contents=prompt,
            config=types.GenerateContentConfig(temperature=args.temperature,
                                               max_output_tokens=args.max_tokens))
        text = r.text or ""
        if not text.strip():
            raise RuntimeError("empty text (thinking may have used the token limit); raise --max-tokens")
        return text
    raise SystemExit(f"unknown provider {provider!r}")


prompts = list(csv.DictReader(open(args.prompts, encoding="utf-8")))
done = set()
if os.path.exists(args.out):
    existing = list(csv.DictReader(open(args.out, encoding="utf-8")))
    good = [r for r in existing if r["output"].strip() and r["output"] != "[ERROR]"]
    if len(good) < len(existing):
        print(f"Removing {len(existing) - len(good)} failed/empty rows from {args.out} so they are retried.")
        with open(args.out, "w", newline="", encoding="utf-8") as f:
            w0 = csv.DictWriter(f, fieldnames=["prompt_id", "model", "sample_idx", "temperature", "output", "timestamp"])
            w0.writeheader()
            w0.writerows(good)
    done = {(r["prompt_id"], r["model"], int(r["sample_idx"])) for r in good}
new_file = not os.path.exists(args.out)
fields = ["prompt_id", "model", "sample_idx", "temperature", "output", "timestamp"]
with open(args.out, "a", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=fields)
    if new_file:
        w.writeheader()
    def n_samples(p):
        return args.quote_samples if p["arm"] == "quote" else args.samples

    total = sum(n_samples(p) for p in prompts) * len(args.models)
    todo = sum(1 for spec in args.models for p in prompts for s in range(n_samples(p))
               if (p["prompt_id"], spec.split(":", 1)[1], s) not in done)
    print(f"{total} calls planned, {todo} still to do. Free-tier Gemini allows ~500 requests/day.")
    n = 0
    for spec in args.models:
        provider, model = spec.split(":", 1)
        for p in prompts:
            for s in range(n_samples(p)):
                n += 1
                if (p["prompt_id"], model, s) in done:
                    continue
                for attempt in range(5):
                    try:
                        out = call(provider, model, p["prompt"])
                        break
                    except Exception as e:           # rate limits, transient errors
                        msg = str(e)
                        print(f"  retry {attempt+1}: {type(e).__name__}: {msg[:160]}")
                        if "per day" in msg or "PerDay" in msg:
                            raise SystemExit("Daily quota used up. Re-run the same command after it resets; finished rows are kept.")
                        time.sleep(4 * 2 ** attempt)
                else:
                    out = "[ERROR]"
                if args.sleep:
                    time.sleep(args.sleep)
                w.writerow(dict(prompt_id=p["prompt_id"], model=model, sample_idx=s,
                                temperature=("default" if not _TEMP_OK.get(provider, True) else args.temperature), output=out,
                                timestamp=time.strftime("%Y-%m-%dT%H:%M:%S")))
                f.flush()
                if n % 25 == 0:
                    print(f"{n}/{total}")
print("done ->", args.out)
