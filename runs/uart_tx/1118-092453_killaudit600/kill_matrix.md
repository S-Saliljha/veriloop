# Kill matrix: uart_tx (dev)

Mutant set: {'VALID': 44, 'EQUIVALENT': 4, 'LIKELY_EQUIVALENT': 0, 'STILLBORN': 2, 'EQUIV_ERROR': 0}  
Held-out seal: `553e38db6a225471...`

## Split: dev

| Detector | Kill rate (95% CI) | Invalid runs |
|---|---|---|
| ref_props | 18/19 = 95% [95% CI 75-99%] | 0 |
| combined | 18/19 = 95% [95% CI 75-99%] | - |

## Split: all

| Detector | Kill rate (95% CI) | Invalid runs |
|---|---|---|
| ref_props | 18/19 = 95% [95% CI 75-99%] | 0 |
| combined | 18/19 = 95% [95% CI 75-99%] | - |

## Timing (formal kill checks)

Kill mode falls back from PDR to bounded checking when PDR hits its time limit; a mutant that survives after a fall-back might be a kill on a quieter machine.

| Detector | Checks within 2x of their limit | PDR fell back to bounded | Survived after fall-back | Slowest check (s) |
|---|---|---|---|---|
| ref_props | 0 | 0 | none | 107.0 |

## Per mutant

| Mutant | Split | Change | ref_props |
|---|---|---|---|
| SAH_001_L25 | dev | L25: state keeps its old value (missing update) | SURVIVED |
| CRP_005_L33 | dev | L33: constant 1'b1 -> 1'b0 | KILLED (a_idle_high) |
| SAH_002_L35 | dev | L35: shreg keeps its old value (missing update) | KILLED (a_data_bit0) |
| CRP_006_L37 | dev | L37: constant 1'b0 -> 1'b1 | KILLED (a_accept) |
| CRP_007_L38 | dev | L38: constant '0 -> '1 | KILLED (a_data_bit0, a_start_bit) |
| CNI_003_L42 | dev | L42: negate condition (tick == LAST_TICK) | KILLED (a_data_bit0, a_start_bit) |
| ROR_002_L42 | dev | L42: operator == -> != | KILLED (a_data_bit0, a_start_bit) |
| CRP_008_L43 | dev | L43: constant '0 -> '1 | KILLED (a_data_bit0) |
| CRP_009_L45 | dev | L45: constant '0 -> '1 | KILLED (a_data_bit1, a_data_bit2) |
| CRP_011_L48 | dev | L48: constant 1'b1 -> 1'b0 | KILLED (a_data_bit0) |
| CNI_004_L52 | dev | L52: negate condition (tick == LAST_TICK) | KILLED (a_data_bit0) |
| ROR_003_L52 | dev | L52: operator == -> != | KILLED (a_data_bit0) |
| CNI_005_L54 | dev | L54: negate condition (bit_idx == 3'd7) | KILLED (a_data_bit1, a_data_bit2) |
| ROR_004_L54 | dev | L54: operator == -> != | KILLED (a_data_bit1, a_data_bit2) |
| SAH_008_L58 | dev | L58: bit_idx keeps its old value (missing update) | KILLED (a_data_bit2) |
| SAH_009_L59 | dev | L59: tx keeps its old value (missing update) | KILLED (a_data_bit1, a_data_bit2) |
| AOR_004_L62 | dev | L62: operator + -> - | KILLED (a_data_bit0) |
| SAH_011_L68 | dev | L68: state keeps its old value (missing update) | KILLED (a_stop_bit) |
| AOR_005_L70 | dev | L70: operator + -> - | KILLED (a_stop_bit) |
