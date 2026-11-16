# UART transmitter — specification

Sends one byte as an asynchronous serial frame: a start bit, eight data
bits least-significant first, and a stop bit (8N1 format).

## Parameters

| Name | Default | Meaning |
|---|---|---|
| `CLKS_PER_BIT` | 4 | Clock cycles per serial bit (the baud period, in clocks); at least 2 |

## Ports

| Port | Dir | Width | Meaning |
|---|---|---|---|
| `clk` | in | 1 | Clock; everything happens on its rising edge |
| `rst_n` | in | 1 | Asynchronous reset, active low |
| `tx_start` | in | 1 | Request to send `tx_data` |
| `tx_data` | in | 8 | Byte to send |
| `tx` | out | 1 | Serial line |
| `busy` | out | 1 | A frame is being sent |

Let B = `CLKS_PER_BIT`. A frame occupies 10 bit periods = 10·B cycles.

## Requirements

* **R1 Reset and idle.** While `rst_n` is low, and whenever `busy` is 0, `tx` is 1 (the idle line level).
* **R2 Acceptance.** A request is *accepted* on a rising edge exactly when `tx_start` is 1 and `busy` is 0. The byte on `tx_data` at that edge is the byte sent. Later changes to `tx_data` do not affect the frame.
* **R3 Busy.** After an accepted request at edge t, `busy` is 1 for edges t+1 through t+10·B, and 0 at edge t+10·B+1.
* **R4 Requests while busy** are ignored: they do not restart, extend or change the current frame.
* **R5 Frame timing.** After an accepted request at edge t, sampled at rising edges:
  * start bit: `tx` = 0 at edges t+1 … t+B;
  * data bit i (i = 0 … 7, least significant first): `tx` = `tx_data[i]` (as sampled at edge t) at edges t+1+(i+1)·B … t+(i+2)·B;
  * stop bit: `tx` = 1 at edges t+1+9·B … t+10·B.
* **R6 Back-to-back.** A request at edge t+10·B+1 (the first edge where `busy` is 0 again) is accepted.

## Examples

Worked examples of the requirements above (they were checked against the reference design by simulation). Each row is one rising clock edge; inputs are the values the design sees at that edge, outputs are the values seen at that edge before the edge's update. `-` means not specified.

### Example E1: byte 8'hA5 is sent although tx_data changes  (requirements: R2, R5)
The byte 8'hA5 is accepted at edge 2 (`tx_start` = 1, `busy` = 0). From edge 3 `tx_data` is 8'hFF, but the frame still sends A5: start bit (tx = 0) at edges 3 to 6, then data bit 0 (= 1) at edges 7 to 10, bit 1 (= 0) at edges 11 to 14, bit 2 (= 1) at edges 15 to 18, and so on up to bit 7; the stop bit (tx = 1) is at edges 39 to 42 and `busy` falls at edge 43. Rows marked `...` hold the inputs and are not checked.

| edge | rst_n | tx_start | tx_data | tx | busy |
|---|---|---|---|---|---|
| 0 | 0 | 0 | 8'h00 | 1 | 0 |
| 1 | 0 | 0 | 8'h00 | 1 | 0 |
| 2 | 1 | 1 | 8'hA5 | 1 | 0 |
| 3 | 1 | 0 | 8'hFF | 0 | 1 |
| ... |
| 6 | 1 | 0 | 8'hFF | 0 | 1 |
| 7 | 1 | 0 | 8'hFF | 1 | 1 |
| ... |
| 10 | 1 | 0 | 8'hFF | 1 | 1 |
| 11 | 1 | 0 | 8'hFF | 0 | 1 |
| ... |
| 14 | 1 | 0 | 8'hFF | 0 | 1 |
| 15 | 1 | 0 | 8'hFF | 1 | 1 |
| ... |
| 18 | 1 | 0 | 8'hFF | 1 | 1 |
| ... |
| 39 | 1 | 0 | 8'hFF | 1 | 1 |
| ... |
| 42 | 1 | 0 | 8'hFF | 1 | 1 |
| 43 | 1 | 0 | 8'hFF | 1 | 0 |

### Example E2: tx_start held high while busy is ignored  (requirements: R2, R4)
`tx_start` is a level, not an edge: the request is accepted at edge 2 because `tx_start` = 1 and `busy` = 0. `tx_start` then stays 1 at edges 3 to 6, while `busy` is 1; these requests are ignored, so the start bit is not restarted or extended (tx = 0 only at edges 3 to 6) and the byte 8'h55 is sent as normal: bit 0 (= 1) at edges 7 to 10, bit 1 (= 0) at edges 11 to 14, bit 2 (= 1) at edges 15 to 18.

| edge | rst_n | tx_start | tx_data | tx | busy |
|---|---|---|---|---|---|
| 0 | 0 | 0 | 8'h00 | 1 | 0 |
| 1 | 0 | 0 | 8'h00 | 1 | 0 |
| 2 | 1 | 1 | 8'h55 | 1 | 0 |
| 3 | 1 | 1 | 8'h55 | 0 | 1 |
| 4 | 1 | 1 | 8'h55 | 0 | 1 |
| 5 | 1 | 1 | 8'h55 | 0 | 1 |
| 6 | 1 | 1 | 8'h55 | 0 | 1 |
| 7 | 1 | 0 | 8'h55 | 1 | 1 |
| ... |
| 10 | 1 | 0 | 8'h55 | 1 | 1 |
| 11 | 1 | 0 | 8'h55 | 0 | 1 |
| ... |
| 14 | 1 | 0 | 8'h55 | 0 | 1 |
| 15 | 1 | 0 | 8'h55 | 1 | 1 |
| ... |
| 18 | 1 | 0 | 8'h55 | 1 | 1 |
| ... |
| 42 | 1 | 0 | 8'h55 | 1 | 1 |
| 43 | 1 | 0 | 8'h55 | 1 | 0 |

### Example E3: busy at the end of a frame, and a request at the first free edge  (requirements: R3, R6)
The byte 8'h00 is accepted at edge 2, so `busy` is 1 at edges 3 to 42 (10 x 4 = 40 edges) and 0 at edge 43. A request at edge 43, the first edge with `busy` = 0, is accepted: at edge 44 `busy` is 1 and the new start bit (tx = 0) runs at edges 44 to 47, followed by data bit 0 of 8'hFF (= 1) at edge 48.

| edge | rst_n | tx_start | tx_data | tx | busy |
|---|---|---|---|---|---|
| 0 | 0 | 0 | 8'h00 | 1 | 0 |
| 1 | 0 | 0 | 8'h00 | 1 | 0 |
| 2 | 1 | 1 | 8'h00 | 1 | 0 |
| 3 | 1 | 0 | 8'h00 | 0 | 1 |
| ... |
| 38 | 1 | 0 | 8'h00 | 0 | 1 |
| 39 | 1 | 0 | 8'h00 | 1 | 1 |
| ... |
| 42 | 1 | 0 | 8'h00 | 1 | 1 |
| 43 | 1 | 1 | 8'hFF | 1 | 0 |
| 44 | 1 | 0 | 8'hFF | 0 | 1 |
| ... |
| 47 | 1 | 0 | 8'hFF | 0 | 1 |
| 48 | 1 | 0 | 8'hFF | 1 | 1 |
