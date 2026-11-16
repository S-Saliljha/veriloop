# Pooled-sample (union) scoring: route A, held-out mutants

Source: `1115-091512_rescore`. A set of properties kills a mutant if any property in it fails; every kept property was proven on the reference, so the union of the samples' kept properties is sound and its kill set is the OR of the samples' kill sets. All samples with status OK are included (nothing is selected using held-out information); route-B detectors are never read. Pooled samples share the same mutants, so the trials are not independent and the Wilson 95% intervals are **narrower than the real uncertainty**.

## rr_arbiter (12 valid held-out mutants)

| Group | Samples | Single sample: each (mean) | Union of every 2 samples (mean) | Union of all samples |
|---|---|---|---|---|
| groq:openai/gpt-oss-120b | 3 | 9/12, 3/12, 9/12 (58% (about 7.0/12)) | 75% (about 9.0/12) over 3 pairs | 9/12 = 75% [95% CI 47-91%] |
| nvidia:google/gemma-4-31b-it | 3 | 7/12, 7/12, 7/12 (58% (about 7.0/12)) | 58% (about 7.0/12) over 3 pairs | 7/12 = 58% [95% CI 32-81%] |
| both models | 6 | 9/12, 3/12, 9/12, 7/12, 7/12, 7/12 (58% (about 7.0/12)) | 68% (about 8.2/12) over 15 pairs | 9/12 = 75% [95% CI 47-91%] |

Extra: one sample from each model (cross-model pairs): 69% (about 8.3/12) over 9 pairs.

Excluded samples (not status OK): none.

Held-out mutants killed by NO sample of either model: **3** (`AOR_004_L34` (operator - -> +), `CRP_008_L34` (constant 1 -> 0), `CRP_009_L34` (constant 1 -> 2)).

Mutants not killed by every OK sample (out of 6 samples), and how many kill each:

| Mutant | Killed by n samples |
|---|---|
| `AOR_004_L34` | 0 |
| `CRP_008_L34` | 0 |
| `CRP_009_L34` | 0 |
| `CNI_003_L37` | 2 |
| `CRP_003_L22` | 2 |
| `CRP_002_L21` | 5 |
| `CRP_004_L22` | 5 |
| `SAC_003_L24` | 5 |
| `SAH_002_L36` | 5 |

## uart_tx (25 valid held-out mutants)

| Group | Samples | Single sample: each (mean) | Union of every 2 samples (mean) | Union of all samples |
|---|---|---|---|---|
| groq:openai/gpt-oss-120b | 2 | 21/25, 21/25 (84% (about 21.0/25)) | 84% (about 21.0/25) over 1 pair | 21/25 = 84% [95% CI 65-94%] |
| nvidia:google/gemma-4-31b-it | 3 | 7/25, 21/25, 21/25 (65% (about 16.3/25)) | 84% (about 21.0/25) over 3 pairs | 21/25 = 84% [95% CI 65-94%] |
| both models | 5 | 21/25, 21/25, 7/25, 21/25, 21/25 (73% (about 18.2/25)) | 84% (about 21.0/25) over 10 pairs | 21/25 = 84% [95% CI 65-94%] |

Extra: one sample from each model (cross-model pairs): 84% (about 21.0/25) over 6 pairs.

Excluded samples (not status OK): groq:openai/gpt-oss-120b s0 (TRUNCATED).

Held-out mutants killed by NO sample of either model: **4** (`SAH_005_L46` (tx keeps its old value (missing update)), `CRP_010_L46` (constant 0 -> 1), `AOR_003_L59` (operator + -> -), `CRP_017_L59` (constant 1'b1 -> 1'b0)).

Mutants not killed by every OK sample (out of 5 samples), and how many kill each:

| Mutant | Killed by n samples |
|---|---|
| `AOR_003_L59` | 0 |
| `CRP_010_L46` | 0 |
| `CRP_017_L59` | 0 |
| `SAH_005_L46` | 0 |
| `AOR_002_L58` | 4 |
| `CNI_006_L66` | 4 |
| `CRP_012_L53` | 4 |
| `CRP_013_L54` | 4 |
| `CRP_014_L54` | 4 |
| `CRP_016_L58` | 4 |
| `CRP_018_L62` | 4 |
| `CRP_020_L70` | 4 |
| `ROR_005_L66` | 4 |
| `SAH_004_L44` | 4 |
| `SAH_006_L48` | 4 |
| `SAH_007_L55` | 4 |
| `SAH_010_L62` | 4 |
| `SAH_012_L70` | 4 |

## Sanity check: the union is really the OR (one real formal run)

* rr_arbiter / groq:openai/gpt-oss-120b: properties concatenated (labels renamed `<label>__s<k>`, exact duplicate bodies dropped): 32 kept of 34; formal kill matrix killed **9/12**; OR of the samples' kill sets **9/12**; EQUAL.
* rr_arbiter / nvidia:google/gemma-4-31b-it: properties concatenated (labels renamed `<label>__s<k>`, exact duplicate bodies dropped): 18 kept of 45; formal kill matrix killed **7/12**; OR of the samples' kill sets **7/12**; EQUAL.

