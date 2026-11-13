# VeriLoop: status

| Milestone | What it delivers | Status |
|---|---|---|
| M1 Judge core | SVA-subset gate and compiler; nonce-bound simulation judge; formal judge with vacuity checks and lemma reuse; FIFO benchmark | Done |
| M2 Mutation qualification | Syntax-tree mutants; stillborn and equivalent-mutant filtering (PDR equivalence); sealed dev/held-out manifest; kill matrix with Wilson intervals; ablations | Done |
| M3 LLM assertion generator | OpenAI-compatible client (Groq, Gemini/Gemma, Ollama, OpenRouter) with cassettes and typed errors; spec-only prompts; gate fix rounds; golden formal filter; held-out scoring | Code done and tested offline; **live campaign to be run by the owner** (`docs/RUNNING_CAMPAIGNS.md`) |
| M4 Repair loop | Localisation (failing properties, testbench errors, counterexample table); whole-module rewrite; guards; visible judge; hidden equivalence grade | Code done and tested offline; **live campaign to be run by the owner** |
| M5 More designs | Round-robin arbiter, UART transmitter; baseline across all three | Done |
| M6 Write-up | Study guide, interview drill, history of environment changes | Done; résumé lines to be finalised with campaign numbers |

## Possible next steps (not started)

* AXI4-Lite slave from the earlier project, with `assume` properties for the protocol environment.
* White-box helper assertions, to compare against PDR's automatic invariants.
* A second simulator (Verilator) for cross-simulator agreement.
* Independent samples for repair (true pass@k) in addition to the feedback loop.
