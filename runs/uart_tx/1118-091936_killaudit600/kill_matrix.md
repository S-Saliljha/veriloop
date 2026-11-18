# Kill matrix: uart_tx (heldout)

Mutant set: {'VALID': 44, 'EQUIVALENT': 4, 'LIKELY_EQUIVALENT': 0, 'STILLBORN': 2, 'EQUIV_ERROR': 0}  
Held-out seal: `553e38db6a225471...`

## Split: heldout

| Detector | Kill rate (95% CI) | Invalid runs |
|---|---|---|
| llm::cerebras:gpt-oss-120b::s0 | 21/25 = 84% [95% CI 65-94%] | 0 |
| combined | 21/25 = 84% [95% CI 65-94%] | - |

## Split: all

| Detector | Kill rate (95% CI) | Invalid runs |
|---|---|---|
| llm::cerebras:gpt-oss-120b::s0 | 21/25 = 84% [95% CI 65-94%] | 0 |
| combined | 21/25 = 84% [95% CI 65-94%] | - |

## Timing (formal kill checks)

Kill mode falls back from PDR to bounded checking when PDR hits its time limit; a mutant that survives after a fall-back might be a kill on a quieter machine.

| Detector | Checks within 2x of their limit | PDR fell back to bounded | Survived after fall-back | Slowest check (s) |
|---|---|---|---|---|
| llm::cerebras:gpt-oss-120b::s0 | 0 | 0 | none | 79.5 |

## Per mutant

| Mutant | Split | Change | llm::cerebras:gpt-oss-120b::s0 |
|---|---|---|---|
| SAC_001_L21 | heldout | L21: right-hand side stuck at '0 | KILLED (a_r1_idle) |
| ROR_001_L21 | heldout | L21: operator != -> == | KILLED (a_r1_idle) |
| CRP_001_L26 | heldout | L26: constant 1'b1 -> 1'b0 | KILLED (a_r1_idle, a_r1_reset) |
| CNI_002_L34 | heldout | L34: negate condition (tx_start) | KILLED (a_r2_accept, a_r3_busy_len) |
| SAH_003_L36 | heldout | L36: state keeps its old value (missing update) | KILLED (a_r1_idle) |
| SAH_004_L44 | heldout | L44: state keeps its old value (missing update) | KILLED (a_r3_busy_len) |
| SAH_005_L46 | heldout | L46: tx keeps its old value (missing update) | SURVIVED |
| CRP_010_L46 | heldout | L46: constant 0 -> 1 | SURVIVED |
| SAH_006_L48 | heldout | L48: tick keeps its old value (missing update) | KILLED (a_r3_busy_len) |
| AOR_001_L48 | heldout | L48: operator + -> - | KILLED (a_r3_busy_len) |
| CRP_012_L53 | heldout | L53: constant '0 -> '1 | KILLED (a_r3_busy_len) |
| CRP_013_L54 | heldout | L54: constant 3'd7 -> 3'd0 | KILLED (a_r3_busy_len) |
| CRP_014_L54 | heldout | L54: constant 3'd7 -> 3'd6 | KILLED (a_r3_busy_len) |
| SAH_007_L55 | heldout | L55: state keeps its old value (missing update) | KILLED (a_r3_busy_len) |
| CRP_015_L56 | heldout | L56: constant 1'b1 -> 1'b0 | KILLED (a_r1_idle) |
| AOR_002_L58 | heldout | L58: operator + -> - | KILLED (a_r3_busy_len) |
| CRP_016_L58 | heldout | L58: constant 1'b1 -> 1'b0 | KILLED (a_r3_busy_len) |
| AOR_003_L59 | heldout | L59: operator + -> - | SURVIVED |
| CRP_017_L59 | heldout | L59: constant 1'b1 -> 1'b0 | SURVIVED |
| SAH_010_L62 | heldout | L62: tick keeps its old value (missing update) | KILLED (a_r3_busy_len) |
| CRP_018_L62 | heldout | L62: constant 1'b1 -> 1'b0 | KILLED (a_r3_busy_len) |
| CNI_006_L66 | heldout | L66: negate condition (tick == LAST_TICK) | KILLED (a_r3_busy_len) |
| ROR_005_L66 | heldout | L66: operator == -> != | KILLED (a_r3_busy_len) |
| SAH_012_L70 | heldout | L70: tick keeps its old value (missing update) | KILLED (a_r3_busy_len) |
| CRP_020_L70 | heldout | L70: constant 1'b1 -> 1'b0 | KILLED (a_r3_busy_len) |
