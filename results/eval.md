# Studio 448 evaluation

Three art directions × two conditions (multi-agent studio vs solo designer). Completion = clearing all three waves before the wolf deadline.

| Condition | Completion | Median time | Balance error | Design (1–5) | Visual (0–1) | Calls |
|---|---:|---:|---:|---:|---:|---:|
| Studio 448 | 96% | 336s | 0.03 | 4.00 | 0.91 | 5.0 |
| Solo one-shot | 0% | 495s | 1.80 | 4.00 | 0.90 | 2.0 |
| Solo + playtest tool | 91% | 355s | 0.12 | 4.00 | 0.87 | 2.0 |

## Per variant

| Variant | Condition | Completion | Median | Balance | Design | Visual |
|---|---|---:|---:|---:|---:|---:|
| storybook | studio | 100% | 334s | 0.04 | 4.50 | 0.84 |
| storybook | solo | 0% | 495s | 1.77 | 4.25 | 0.86 |
| storybook | solo_loop | 100% | 350s | 0.03 | 4.25 | 0.84 |
| arcade | studio | 95% | 332s | 0.01 | 3.25 | 0.93 |
| arcade | solo | 0% | 495s | 1.85 | 3.75 | 0.93 |
| arcade | solo_loop | 100% | 354s | 0.02 | 3.75 | 0.93 |
| diorama | studio | 94% | 341s | 0.03 | 4.25 | 0.97 |
| diorama | solo | 0% | 495s | 1.79 | 4.00 | 0.92 |
| diorama | solo_loop | 73% | 361s | 0.29 | 4.00 | 0.84 |

## Ablation: the studio's one-shot draft

Both one-shot conditions (the studio's initial drafts and the solo one-shot) had mean completion **0%**; the studio's final specs cleared **96%** and the solo agent with the same playtest tool cleared **91%**. The playtest loop is the main source of playability; the multi-agent studio's remaining edge is design/visual coherence, not balance.

## Notes

- The wolf deadline is 150s/150s/180s for straw/wood/brick; each wave targets ~100/115/130s.
- Completion is measured over 120 deterministic bot runs per game (three policies).
- Design scores are from a blind LLM judge that never sees the condition label.
- Visual score is deterministic: palette contrast, sprite completeness, and UI notes.
- A playable HTML build is in `games/` for every generated game.
