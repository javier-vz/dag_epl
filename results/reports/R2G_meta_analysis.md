# R2.G — Empirical grounding: what the computations can and cannot establish
*Generated 2026-12-10 from `results/tables/`.*

## Established computationally
1. In the article configuration the path space contracts from |Ω₀| = 43
   to |Ω_phase| = 17 at L = 15 (R = 0.3953).
2. The contraction is far stronger than under attribute permutations (Null A
   z = 11.20, Null B z = 10.48), and
   stays significant under all three cycle resolutions and at full path length.
3. C_q is the only active constraint; C_f and C_lex exclude nothing.
4. No admitted path is longer than 8 edges (ℓ_abs = 9) in any configuration.

## Not robust, and must be qualified in the manuscript
1. The numerical value of R depends on the truncation length
   (0.3953 at L = 15, 0.2099 at L = 25) and on
   single edges (max |ΔR| = 0.1431).
2. |Ω₀|, |Ω_phase|, R and the onset ℓ_on = 8 depend on which cycle edge is removed;
   the original code made this choice depending on the hash seed.
3. β* is fixed by λ_q; λ_f has no effect by construction.

## Requires ethnographic or ontological judgement
| Item | Question | Ref. |
|---|---|---|
| C_q | Does the global phase index never go backwards across frames? | PV-01 |
| λ_q = 2 | What justifies the size of the phase-reset penalty? | PV-02 |
| Lomada_2025 | In which frame(s) does the lomada take place, and which edge breaks the cycle? | PV-03 |
| Dual nodes | Are the 5 event + place nodes intentionally dual? | PV-04 |

The computations cannot answer these questions, and this repository does not answer them.
