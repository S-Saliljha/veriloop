# Post-hoc full-judge check of the PLAUSIBLE_INCORRECT candidates in `p5_nvidia`

A check after the campaign, not part of it. Full judge = the testbench (no properties) plus every reference property checked formally. `formal ran` is true only if no property check errored.

| Design | Case | Equivalence | Testbench | Properties checked | Properties failed | Formal ran | Full judge |
|---|---|---|---|---|---|---|---|
| uart_tx | AOR_004_L62 | DIFFERENT | FAIL | 13 | a_data_bit0 | True | rejects |
| uart_tx | AOR_005_L70 | DIFFERENT | FAIL | 13 | a_data_bit0 | True | rejects |
| uart_tx | RB_UART_7 | DIFFERENT | FAIL | 13 | a_data_bit0 | True | rejects |
| uart_tx | ROR_004_L54 | DIFFERENT | FAIL | 13 | a_data_bit0 | True | rejects |

The full judge rejects 4 of 4 candidates.
