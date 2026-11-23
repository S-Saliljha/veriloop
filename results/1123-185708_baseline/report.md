# Baseline qualification

Kill rates of the hand-written verification environment on every valid mutant (dev + held-out). 95% Wilson confidence intervals.

| Design | Valid mutants | Equivalent (excluded) | Stillborn | Testbench | Reference properties (formal) | Ablated properties |
|---|---|---|---|---|---|---|
| apb_timer | 86 | 2 | 2 | 86/86 = 100% [95% CI 96-100%] | 83/86 = 97% [95% CI 90-99%] | no_counting: 56/86 = 65% [95% CI 55-74%] |
