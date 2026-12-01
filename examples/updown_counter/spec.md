# Up/down counter: specification

An 8-bit counter that counts up or down by one per clock when enabled, can be loaded with any value, and pulses `wrap`
for one cycle when it passes from 255 to 0 (counting up) or from 0 to 255 (counting down).

## Ports

| Port | Dir | Width | Meaning |
|---|---|---|---|
| `clk` | in | 1 | Clock; everything happens on its rising edge |
| `rst_n` | in | 1 | Asynchronous reset, active low |
| `en` | in | 1 | Count enable |
| `up` | in | 1 | Direction: 1 = count up, 0 = count down (used only when counting) |
| `load` | in | 1 | Load `load_val` into the count |
| `load_val` | in | 8 | Value to load |
| `count` | out | 8 | Current count |
| `wrap` | out | 1 | Wrap-around pulse |

There are no parameters.

## How to read this specification

* Everything is sampled at rising clock edges. The value of an output "at an edge" is the value the design shows at that
  edge **before** the edge's update. An update made at edge t is visible at edge t+1.
* Arithmetic on `count` is modulo 256: 255 + 1 = 0 and 0 - 1 = 255.
* **Priority:** reset, then `load`, then `en`. A lower-priority input has no effect at an edge where a higher one is active.

## Requirements

* **R1 Reset.** While `rst_n` is low, `count` is 0 and `wrap` is 0.
* **R2 Load.** At an edge where `rst_n` is high and `load` is 1, `count` at the next edge is `load_val` (whatever `en` and
  `up` are), and `wrap` at the next edge is 0.
* **R3 Counting.** At an edge where `rst_n` is high, `load` is 0 and `en` is 1, `count` at the next edge is `count` + 1 if
  `up` is 1, and `count` - 1 if `up` is 0.
* **R4 Hold.** At an edge where `rst_n` is high, `load` is 0 and `en` is 0, `count` does not change and `wrap` at the next
  edge is 0.
* **R5 Wrap.** `wrap` is 1 at an edge exactly when, at the previous edge, `rst_n` was high, `load` was 0, `en` was 1, and
  either `up` was 1 and `count` was 255, or `up` was 0 and `count` was 0. At every other edge `wrap` is 0 (so it is a
  one-cycle pulse).
