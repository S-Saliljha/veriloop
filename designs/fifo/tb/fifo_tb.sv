// Self-checking random testbench for the FIFO.
//
// Harness contract with the VeriLoop judge:
//   * the design instance is named `dut`;
//   * +NONCE=<hex> and +SEED=<int> arrive as plusargs;
//   * every failed check prints "VL_ERROR nonce=<nonce> ...";
//   * the run ends with exactly one "VL_RESULT nonce=<nonce> checks=<n> errors=<n>";
//   * judge-generated property monitors are included when VL_PROPS is defined.
//
// Inputs are driven on the FALLING edge, so the design and the monitors
// sample stable values on the rising edge (no race).
`timescale 1ns/1ps
module fifo_tb;
    localparam int DATA_W = 8;
    localparam int DEPTH  = 8;
    localparam int CYCLES = 3000;

    logic clk = 0;
    logic rst_n = 1;      // driven to 0 at 1 ns; see the initial block
    logic wr_en = 0, rd_en = 0;
    logic [DATA_W-1:0] wr_data = '0;
    wire  [DATA_W-1:0] rd_data;
    wire  full, empty;
    wire  [$clog2(DEPTH):0] count;

    fifo #(.DATA_W(DATA_W), .DEPTH(DEPTH)) dut (
        .clk(clk), .rst_n(rst_n), .wr_en(wr_en), .wr_data(wr_data),
        .rd_en(rd_en), .rd_data(rd_data), .full(full), .empty(empty), .count(count));

`ifdef VL_PROPS
    `include "vl_props_inst.svh"
`endif

    always #5 clk = ~clk;

    // ---- reference model: a circular buffer in the testbench ----
    logic [DATA_W-1:0] model [0:DEPTH-1];
    integer m_head = 0, m_count = 0;

    reg [63:0] nonce = 64'h0;
    integer seed = 1;
    integer checks = 0, errors = 0;
    integer cyc, phase, r;
    integer reads_ok = 0, writes = 0, full_seen = 0, simul_seen = 0;

    task automatic fail(input [8*48-1:0] what);
        begin
            errors = errors + 1;
            $display("VL_ERROR nonce=%016h t=%0t %0s count=%0d model_count=%0d", nonce, $time, what, count, m_count);
        end
    endtask

    initial begin
        // Assert reset with a real 1 -> 0 edge at 1 ns, before the first clock edge (5 ns).
        // Never rely on a time-0 value counting as a negedge: simulators disagree (XSim
        // resets the async flops at time 0, Icarus does not), so the outputs were X at the
        // first edge in Icarus only (found by xsim-check, 2026-11-14).
        #1 rst_n = 0;
        if (!$value$plusargs("NONCE=%h", nonce)) nonce = 64'h0;
        if (!$value$plusargs("SEED=%d", seed)) seed = 1;
        repeat (3) @(negedge clk);
        rst_n = 1;

        for (cyc = 0; cyc < CYCLES; cyc = cyc + 1) begin
            @(negedge clk);
            // Check outputs against the model before choosing new inputs.
            checks = checks + 1;
            if (count !== m_count[$clog2(DEPTH):0]) fail("count mismatch");
            if (full  !== (m_count == DEPTH))       fail("full mismatch");
            if (empty !== (m_count == 0))           fail("empty mismatch");
            if (m_count != 0) begin
                checks = checks + 1;
                if (rd_data !== model[m_head]) fail("rd_data is not the oldest word");
            end

            // Phases bias the traffic so that full, empty and wrap-around all occur.
            phase = (cyc / 250) % 4;
            r = $random(seed);
            case (phase)
                0: begin wr_en = (r[3:0] < 12); rd_en = (r[7:4] < 4);  end // mostly fill
                1: begin wr_en = (r[3:0] < 4);  rd_en = (r[7:4] < 12); end // mostly drain
                2: begin wr_en = r[0];          rd_en = r[1];          end // balanced
                default: begin wr_en = (r[3:0] < 14); rd_en = (r[7:4] < 13); end // busy both
            endcase
            // Directed burst (coverage closure): random traffic almost never does
            // DEPTH reads in a row, so c_empty_after_full was hit only by luck.
            // Every 1000 cycles: write until full, then read until empty.
            if ((cyc % 1000) >= 500 && (cyc % 1000) < 500 + DEPTH + 2) begin
                wr_en = 1; rd_en = 0;
            end else if ((cyc % 1000) >= 500 + DEPTH + 2 && (cyc % 1000) < 500 + 2*DEPTH + 4) begin
                wr_en = 0; rd_en = 1;
            end
            wr_data = $random(seed);
        end
        @(negedge clk);
        wr_en = 0; rd_en = 0;
        if (full_seen == 0)  fail("coverage: never full");
        if (simul_seen == 0) fail("coverage: never simultaneous read+write");
        $display("VL_STATS writes=%0d reads=%0d full_seen=%0d simul_seen=%0d", writes, reads_ok, full_seen, simul_seen);
        $display("VL_RESULT nonce=%016h checks=%0d errors=%0d", nonce, checks, errors);
        $finish;
    end

    // Update the model on the rising edge, using the same acceptance rules as the spec (R2-R4).
    always @(posedge clk) begin
        if (rst_n) begin : upd
            reg w_acc, r_acc;
            w_acc = wr_en && (m_count < DEPTH);
            r_acc = rd_en && (m_count > 0);
            if (m_count == DEPTH) full_seen = full_seen + 1;
            if (w_acc && r_acc) simul_seen = simul_seen + 1;
            if (r_acc) begin
                m_head = (m_head + 1) % DEPTH;
                reads_ok = reads_ok + 1;
            end
            if (w_acc) begin
                model[(m_head - (r_acc ? 1 : 0) + m_count + DEPTH) % DEPTH] = wr_data;
                writes = writes + 1;
            end
            m_count = m_count + (w_acc ? 1 : 0) - (r_acc ? 1 : 0);
        end
    end
endmodule
