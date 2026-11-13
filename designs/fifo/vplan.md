# FIFO verification plan

A verification plan (vplan) lists every requirement and says how each one is
checked, and how we know the check was exercised. Columns:

* **TB**: checked by the self-checking testbench's reference model (simulation)
* **Prop**: checked by a property, in simulation *and* formally
* **Cover**: evidence that the relevant behaviour actually happened

| Req | What | TB | Prop | Formal status | Cover |
|---|---|---|---|---|---|
| R1 | Reset values | count/flag compare after reset | — (properties are disabled during reset) | — | — |
| R2 | Write accepted iff `wr_en && !full` | model acceptance rule | `a_count_up`, `a_count_range` | PROVEN | `c_full` |
| R3 | Read accepted iff `rd_en && !empty` | model acceptance rule | `a_count_down` | PROVEN | `c_full_then_drain` |
| R4 | Simultaneous access | model; `simul_seen` counter | `a_count_hold` | PROVEN | `c_simultaneous` |
| R5 | Count bookkeeping, never above DEPTH | count compare every cycle | `a_count_up/down/hold`, `a_count_range` | PROVEN | `c_empty_after_full` |
| R6 | `full`/`empty` definitions | flag compare every cycle | `a_full_def`, `a_empty_def` | PROVEN | `c_full` |
| R7 | Order preserved, data unchanged | head compared to model every cycle | `a_write_empty_visible` (partial) | BOUNDED (12) | — |
| R8 | First-word fall-through | head compared to model every cycle | `a_write_empty_visible` | BOUNDED (12) | — |
| R9 | Head stable without a read | (implied by head compare) | `a_head_stable` | BOUNDED (12) | — |

## Known gaps (honest list)

1. **R7 is only partly covered by properties.** Full ordering needs a
   reference model or the formal "tracked word" technique: let the solver pick
   one arbitrary word, follow it through the FIFO, and check it comes out
   unchanged and in order. That needs internal visibility or a larger monitor.
   Planned for M2. The testbench covers R7 fully in simulation.
2. **Data properties are BOUNDED, not PROVEN.** Induction needs the internal
   invariant `cnt == wptr - rptr`. Ports cannot express it. The fix is a
   white-box lemma inside the design under `` `ifdef FORMAL ``, deliberately
   left out of M1 to keep properties port-only.
3. **R1 is checked by the testbench only.** The subset's `disable iff` turns
   checks off during reset by design.
4. Simulation uses one parameter set (DATA_W=8, DEPTH=8). Other sizes are untested.
