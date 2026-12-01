// Self-checking testbench for the up/down counter (structure copied from designs/apb_timer/tb/apb_timer_tb.sv).
// The reference model is written from the spec's requirements (R1-R5), not from the RTL: it predicts `count` and `wrap`
// at every edge and is compared just before each rising edge. Inputs change only at falling edges.
// Judge contract: read +NONCE and +SEED, print one VL_ERROR line per mismatch and exactly one
// "VL_RESULT nonce=<nonce> checks=<n> errors=<n>" line at the end.
`timescale 1ns/1ps
module updown_counter_tb;
    localparam int CYCLES = 20000;

    logic clk = 0, rst_n = 1, en = 0, up = 0, load = 0;
    logic [7:0] load_val = 8'h00;
    wire [7:0] count;
    wire wrap;

    updown_counter dut (.clk(clk), .rst_n(rst_n), .en(en), .up(up), .load(load), .load_val(load_val),
                        .count(count), .wrap(wrap));

`ifdef VL_PROPS
    `include "vl_props_inst.svh"
`endif

    always #5 clk = ~clk;

    // ---- model state ----
    reg [7:0] m_cnt = 8'h00;
    reg m_wrap = 1'b0;
    reg [63:0] nonce = 64'h0;
    integer seed = 1, checks = 0, errors = 0, cyc, r, hold = 0, dir_run = 0;
    integer n_wrap_up = 0, n_wrap_down = 0, n_load = 0, n_load_en = 0, n_hold = 0, n_reset = 0;

    task automatic fail(input [8*32-1:0] what);
        begin
            errors = errors + 1;
            $display("VL_ERROR nonce=%016h t=%0t %0s count=%h wrap=%b expected count=%h wrap=%b",
                     nonce, $time, what, count, wrap, m_cnt, m_wrap);
        end
    endtask

    // ---- model update at the rising edge (R1-R5) ----
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin                                   // R1
            m_cnt = 8'h00; m_wrap = 1'b0;
        end else if (load) begin                            // R2
            m_cnt = load_val; m_wrap = 1'b0;
            n_load = n_load + 1;
            if (en) n_load_en = n_load_en + 1;
        end else if (en) begin                              // R3, R5
            m_wrap = up ? (m_cnt == 8'hFF) : (m_cnt == 8'h00);
            if (m_wrap && up) n_wrap_up = n_wrap_up + 1;
            if (m_wrap && !up) n_wrap_down = n_wrap_down + 1;
            m_cnt = up ? m_cnt + 8'd1 : m_cnt - 8'd1;
        end else begin                                      // R4
            m_wrap = 1'b0;
            n_hold = n_hold + 1;
        end
    end

    // ---- check both outputs just before the rising edge ----
    always @(negedge clk) begin
        #4;
        checks = checks + 2;
        if (count !== m_cnt) fail("count mismatch");
        if (wrap !== m_wrap) fail("wrap mismatch");
    end

    // ---- stimulus, driven at the falling edge ----
    task automatic drive;
        begin
            r = $random(seed);
            if (!rst_n) begin
                en = 1'b0; load = 1'b0;
                if (hold > 0) hold = hold - 1; else rst_n = 1'b1;
            end else if ((r[15:8] % 1000) < 3) begin        // rare reset
                rst_n = 1'b0; hold = r[17:16]; n_reset = n_reset + 1;
            end else begin
                load = (r[7:0] % 100) < 4;
                r = $random(seed);
                case (r[1:0])                               // load values near the wrap points, often
                    2'd0: load_val = 8'hFF;
                    2'd1: load_val = 8'h00;
                    2'd2: load_val = r[2] ? 8'hFE : 8'h01;
                    default: load_val = $random(seed);
                endcase
                en = (r[11:4] % 100) < 85;
                if (dir_run == 0) begin                     // keep a direction for a while, so wraps happen
                    up = r[12]; dir_run = 1 + r[20:16];
                end else dir_run = dir_run - 1;
            end
        end
    endtask

    initial begin
        // Reset falls with a real 1 -> 0 edge at 1 ns, before the first clock edge.
        #1 rst_n = 0;
        if (!$value$plusargs("NONCE=%h", nonce)) nonce = 64'h0;
        if (!$value$plusargs("SEED=%d", seed)) seed = 1;
        repeat (3) @(negedge clk);
        rst_n = 1;
        for (cyc = 0; cyc < CYCLES; cyc = cyc + 1) begin
            @(negedge clk);
            drive;
        end
        if (n_wrap_up < 20 || n_wrap_down < 20 || n_load < 200 || n_load_en < 100 || n_hold < 500 || n_reset < 20)
            fail("coverage: too few corner cases");
        $display("VL_STATS wrap_up=%0d wrap_down=%0d loads=%0d loads_with_en=%0d holds=%0d resets=%0d",
                 n_wrap_up, n_wrap_down, n_load, n_load_en, n_hold, n_reset);
        $display("VL_RESULT nonce=%016h checks=%0d errors=%0d", nonce, checks, errors);
        $finish;
    end
endmodule
