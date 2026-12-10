# Pending human validation

Decisions the computations cannot make. Each item should be marked RESOLVED
(with its evidence) or kept PENDING before resubmission.

## HIGH PRIORITY — the headline results depend on these

### PV-01 — Is C_q (global phase monotonicity) ethnographically justified?
Under C_q, R = 0.395 (L = 15). Under the lexicographic alternative C_lex (the phase
index may restart when the frame advances), R = 1: no contraction at all.
**Needed:** ethnographic grounds for treating `tieneOrdenEvento` as a global
index that never goes backwards across frames, rather than a within-frame index.

### PV-03 — Lomada_2025 and the cycle
`Lomada_2025` is declared in two frames (`Dia4_MartesDescensoYLomada`, q = 5, and
`NocheMartesMiercoles_Lomada`, q = 5). This creates the only cycle in the temporal
graph, and one of three edges must be dropped:

| Drop | |Ω₀| | |Ω_phase| | R (L = 15) | ℓ_on |
|---|---|---|---|---|
| Lomada_2025 → CantoQespiCruz_2025 (frame 5 → 6 transition) | 50 | 19 | 0.380 | 3 |
| CantoQespiCruz_2025 → Escalerachayoq (frame 6) | 50 | 18 | 0.360 | 2 |
| Escalerachayoq → Lomada_2025 (frame 6) — **article** | 43 | 17 | 0.395 | 8 |

The original code made this choice depending on Python's hash seed.
**Needed:** in which frame(s) does the lomada take place, and in what order
relative to the Qespi Cruz chant and Escalerachayoq? Alternatively, correct the
TTL so the cycle does not arise. (That would be a new graph version and would
have to be declared as such.)

### PV-02 — Calibration of λ_q
β* ≈ 1.04 for λ_q = 2, and β* scales roughly as 1/λ_q (4.45 at λ_q = 0.5, 0.37 at 5).
λ_f has no effect. **Needed:** a justification for λ_q = 2, or a manuscript that
reports β* as conditional on λ_q.

## MEDIUM PRIORITY

### PV-04 — Dual event + place nodes
Five nodes are typed both `EventoRitual` and `Lugar`: Lomada_2025, IntiAlabado_2025,
Pachakunapata, Escalerachayoq and ViajeVehicular_Paucartambo_Mahuayani_2025. The dual
bonus (0.5) moves β* by 0.18. **Needed:** confirm the dual typing is intended.

### PV-05 — VisitaIglesiaCcatcca_2025
This event belongs to no frame. It enters the DAG only through two `antesDe` edges
(ParadaHuancarani_2025 → it → ComidaCcatcca_2025). It has q = 5, which C_q compares
with neighbouring events. **Needed:** confirm whether it should belong to a frame.

## Resolved computationally (no action needed)
- Individuals: 74 `owl:NamedIndividual` declarations, as in the article.
- Events: 28 = 35 `EventoRitual` − 7 frames (also typed `EventoRitual`), as in the article.
- β* = 1.03: reproduced once the original energy function is used.
