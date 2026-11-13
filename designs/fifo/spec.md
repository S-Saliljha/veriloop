# Synchronous FIFO — specification

A first-in, first-out buffer with one clock, an asynchronous active-low reset,
and first-word-fall-through output.

## Parameters

| Name | Default | Meaning |
|---|---|---|
| `DATA_W` | 8 | Width of each stored word, in bits |
| `DEPTH` | 8 | Number of words the FIFO can hold; a power of two, at least 2 |

## Ports

| Port | Dir | Width | Meaning |
|---|---|---|---|
| `clk` | in | 1 | Clock; everything happens on its rising edge |
| `rst_n` | in | 1 | Asynchronous reset, active low |
| `wr_en` | in | 1 | Request to write `wr_data` |
| `wr_data` | in | `DATA_W` | Word to write |
| `rd_en` | in | 1 | Request to remove the oldest word |
| `rd_data` | out | `DATA_W` | The oldest stored word |
| `full` | out | 1 | FIFO holds `DEPTH` words |
| `empty` | out | 1 | FIFO holds no words |
| `count` | out | `$clog2(DEPTH)+1` | Number of words stored |

## Requirements

* **R1 Reset.** While `rst_n` is low: `count` is 0, `empty` is 1, `full` is 0. Stored data is not cleared.
* **R2 Write acceptance.** A write is *accepted* on a rising edge exactly when `wr_en` is 1 and `full` is 0. A write request while full is ignored and stores nothing.
* **R3 Read acceptance.** A read is *accepted* on a rising edge exactly when `rd_en` is 1 and `empty` is 0. A read request while empty is ignored.
* **R4 Simultaneous access.** A write and a read may both be accepted on the same edge. A write while full is not accepted even if a read is also requested.
* **R5 Count.** `count` increases by 1 after an edge with only a write accepted, decreases by 1 after an edge with only a read accepted, and is unchanged otherwise. `count` never exceeds `DEPTH`.
* **R6 Flags.** `full` is 1 exactly when `count == DEPTH`; `empty` is 1 exactly when `count == 0`.
* **R7 Ordering.** Accepted words are read out in the order they were accepted, each exactly once, unchanged.
* **R8 First-word fall-through.** Whenever `empty` is 0, `rd_data` shows the oldest stored word, without waiting for a read. When `empty` is 1, `rd_data` is unspecified.
* **R9 Head stability.** If the FIFO is not empty and no read is accepted, `rd_data` does not change on the next edge (a write behind the head does not disturb it).
