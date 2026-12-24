# Can generative AI follow formal rules? Sanskrit verse meter as a checkable test

Research paper and poster for QuantFusion-2027 / REL Symposium 2026 (NMIMS Mumbai), Track 3 Generative AI.

One model (`gemini-3.5-flash-lite`, temperature 1.0) is asked for Sanskrit verses in five metres
(300 samples) and for 30 Bhagavad Gita verses quoted by id. A rule-based scanner (`code/chandas.py`)
scores each verse; up to four attempts are allowed.

## Layout
- `code/` scanner, tests, prompt builder, model runner, analysis
- `data/` Gita corpus (public domain, from github.com/gita/gita) and the model outputs
- `results/` tables and figures produced by `analyze.py`
- `poster/` A1 poster (PPTX, PDF) and the scripts that draw its figures

## Run
    pip install pandas numpy scipy statsmodels matplotlib google-genai
    cd code
    python test_chandas.py
    python build_prompts.py
    # set your own key in the terminal only, never in a file:
    #   PowerShell:  $env:GOOGLE_API_KEY="..."
    python run_models.py --models google:gemini-3.5-flash-lite --samples 4 --sleep 4
    python analyze.py --max-attempts 4

## Limits
One model, one text (Gita), 15 prompts per metre, wide intervals; the retry loop is simulated from stored samples.
Scanner agrees with strict Anushtubh on 78.6% of 611 Gita verses.
