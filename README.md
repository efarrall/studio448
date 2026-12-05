# Studio 448

A six-agent game studio that designs, playtests and balances a **three-wave
Pig vs Wolf incremental**. You are one of the three little pigs: build the straw
house, survive the wolf, then the wood house, then the brick house. The wolf
timer is a hard six-minute deadline per wave.

The project asks a simple question: **does a multi-agent studio with a playtest
loop ship a more playable game than a solo designer?**

## Play the games

No API key or server is needed. Every build is a single self-contained HTML file:

```
games/storybook_studio.html
games/arcade_studio.html
games/diorama_studio.html
games/storybook_solo.html
games/arcade_solo.html
games/diorama_solo.html
games/storybook_solo_loop.html
games/arcade_solo_loop.html
games/diorama_solo_loop.html
```

Open any file in a browser. Click or hold **GATHER**; buy generators and
upgrades; fill the house bar before the wolf bar fills. Clearing a wave starts
the next pig.

## Results

Three art directions × three conditions, 120 headless bot runs per game
(1,080 full runs):

| Condition | Completion | Median | Balance error | Design | Visual | Calls |
|---|---:|---:|---:|---:|---:|---:|
| **Studio 448** (6 roles: 4 generative + advisory Balancer + deterministic playtester) | **96%** | 336s | **0.03** | 4.00 | **0.91** | 5 |
| Solo + playtest tool | 91% | 355s | 0.12 | 4.00 | 0.87 | 2 |
| Solo one-shot | 0% | 495s | 1.80 | 4.00 | 0.90 | 2 |

- One-shot designs are creative but **not playable**: the wolf always wins.
- The playtest/balance loop is the main driver (0% → 91%).
- The full studio adds a **small and fragile** edge: +5 points completion in the
  original grid, 4× lower balance error, at 2.5× the calls.
- A five-run repeat of the Diorama cell gave 98.8% studio vs 92.7% solo+tool.
  The original 73% solo run was an outlier; averaging that cell over repeats cuts
  the overall completion advantage to under one point.
- A five-call solo self-refine baseline reached 92.1%, close to the studio's
  96.4%, so much of the remaining gain is call budget rather than role count.
- Blind design scores tie. The honest story is “the loop makes it playable; the
  studio adds a small completion/balance edge, not better design.”

Full tables: `results/eval.md` · report: `report/Studio448_report.docx` (6 pages).

## How it works

```
Brief → Director → Mechanics → (Narrative ∥ UI/Pixel Artist)
      → structured spec → Playtester (120 runs) → Balancer → ship
```

| Agent | Job |
|---|---|
| **Director** | art direction, title, tagline, fable, antagonist |
| **Mechanics** | 3 waves × 3 generators, 2 upgrades, goals, wolf clocks |
| **Narrative** | pig voices, milestone beats, wave win lines |
| **UI / Pixel Artist** | 6-color palette, 8×8 sprites, HUD notes |
| **Playtester** | 120 headless runs, 3 policies, survival/pace/spread |
| **Balancer** | binary-searches each wave to 100/115/130s inside the wolf clock |

The game engine is fixed; agents generate a typed spec, not arbitrary code.
The UI uses canonical, readable silhouettes for the pig, wolf and houses, with
the UI designer owning palette and icon art. Every build is self-contained.

## Reproduce

```bash
cd studio448
python3 -m studio.eval        # regenerate 9 games, playtests, blind judge
python3 -m studio.figures     # rebuild report figures
```

`studio.eval` uses a DeepSeek API key from `STUDIO_API_KEY`, or reuses the local
OpenCode DeepSeek credential if present. If no key is available it falls back to
the deterministic content, which is not a meaningful generation run.

## Files

```
studio/schema.py     typed three-wave spec + fallback content
studio/engine.py     incremental simulator, 3 bot policies, calibrator
studio/agents.py     six agents + solo and solo+tool baselines
studio/render.py     self-contained playable HTML + report previews
studio/eval.py       generation, blind judge, metrics, eval.md
studio/figures.py    architecture/results/stage figures
games/               9 playable HTML builds
results/             eval.json, eval.md, previews, transcripts, repeat_diorama.json, solo_refine.json
report/              Studio448_report.docx (6 pages) + PDF preview and HTML source
```

## Limitations

Three art directions, LLM stochasticity, bot-only playtests, and an LLM design
judge. The report discusses these; human playtests are the next step.
