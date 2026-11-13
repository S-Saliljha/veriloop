# Baseline qualification

Kill rates of the hand-written verification environment on every valid mutant (dev + held-out). 95% Wilson confidence intervals.

| Design | Valid mutants | Equivalent (excluded) | Stillborn | Testbench | Reference properties (formal) | Ablated properties |
|---|---|---|---|---|---|---|
| fifo | 33 | 0 | 2 | 33/33 = 100% [95% CI 90-100%] | 33/33 = 100% [95% CI 90-100%] | control_only: 20/33 = 61% [95% CI 44-75%] |
| rr_arbiter | 24 | 2 | 2 | 24/24 = 100% [95% CI 86-100%] | 24/24 = 100% [95% CI 86-100%] | safety_only: 8/24 = 33% [95% CI 18-53%] |
| uart_tx | 44 | 4 | 2 | 43/44 = 98% [95% CI 88-100%] | 43/44 = 98% [95% CI 88-100%] | no_data: 37/44 = 84% [95% CI 71-92%] |
