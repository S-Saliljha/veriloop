// Self-checking random testbench for the round-robin arbiter.
// Same harness contract as the FIFO testbench (instance `dut`, +NONCE, +SEED,
// VL_ERROR / VL_RESULT lines, optional VL_PROPS monitor include).
`timescale 1ns/1ps
module rr_arbiter_tb;
    localparam int N = 4;
    localparam int CYCLES = 4000;

    logic clk = 0, rst_n = 1;   // driven to 0 at 1 ns; see the initial block
    logic [N-1:0] req = '0;
    wire  [N-1:0] grant;

    rr_arbiter #(.N(N)) dut (.clk(clk), .rst_n(rst_n), .req(req), .grant(grant));

`ifdef VL_PROPS
    `include "vl_props_inst.svh"
`endif

    always #5 clk = ~clk;

    // Reference model: priority pointer `ptr` = first requester to search.
    integer ptr = 0;
    reg [N-1:0] exp_grant = '0;
    integer wait_cnt [0:N-1];
    reg [63:0] nonce = 64'h0;
    integer seed = 1, checks = 0, errors = 0, cyc, k, i, r, mode;
    integer grants_seen = 0, contended = 0, max_wait = 0;
    reg [N-1:0] sticky = '0;

    task automatic fail(input [8*40-1:0] what);
        begin
            errors = errors + 1;
            $display("VL_ERROR nonce=%016h t=%0t %0s req=%b grant=%b exp=%b", nonce, $time, what, req, grant, exp_grant);
        end
    endtask

    initial begin
        // Assert reset with a real 1 -> 0 edge at 1 ns, before the first clock edge (5 ns).
        // Never rely on a time-0 value counting as a negedge: simulators disagree (XSim
        // resets the async flops at time 0, Icarus does not), so the outputs were X at the
        // first edge in Icarus only (found by xsim-check, 2026-11-14).
        #1 rst_n = 0;
        for (i = 0; i < N; i = i + 1) wait_cnt[i] = 0;
        if (!$value$plusargs("NONCE=%h", nonce)) nonce = 64'h0;
        if (!$value$plusargs("SEED=%d", seed)) seed = 1;
        // R1 during reset: grant must be 0 (v2: the v1 testbench never looked)
        repeat (3) begin
            @(negedge clk);
            checks = checks + 1;
            if (grant !== '0) fail("grant not zero during reset");
        end
        // R1 after reset: everyone requests at once, so the first grant shows the starting priority
        req = {N{1'b1}};
        rst_n = 1;
        for (cyc = 0; cyc < CYCLES; cyc = cyc + 1) begin
            @(negedge clk);
            checks = checks + 1;
            if (grant !== exp_grant) fail("grant mismatch");
            for (i = 0; i < N; i = i + 1)
                if (wait_cnt[i] > N) fail("starvation: request waited more than N cycles");
            // Traffic: phases of sparse, dense, sticky (held) and all-request patterns.
            mode = (cyc / 300) % 4;
            r = $random(seed);
            case (mode)
                0: req = r[N-1:0] & r[2*N-1:N];               // sparse
                1: req = r[N-1:0] | r[2*N-1:N];               // dense
                2: begin                                      // sticky: requests stay up until granted
                       sticky = (sticky & ~grant) | (r[N-1:0] & r[2*N-1:N] & r[3*N-1:2*N]);
                       req = sticky;
                   end
                default: req = (r[3:0] == 0) ? '0 : {N{1'b1}}; // everyone, or nobody
            endcase
            if (req != 0 && (req & (req - 1)) != 0) contended = contended + 1;
        end
        if (contended < 100) fail("coverage: too little contention");
        $display("VL_STATS grants=%0d contended=%0d max_wait=%0d", grants_seen, contended, max_wait);
        $display("VL_RESULT nonce=%016h checks=%0d errors=%0d", nonce, checks, errors);
        $finish;
    end

    // Model update on the rising edge, from the sampled request (R3-R5).
    always @(posedge clk) begin
        if (!rst_n) begin
            ptr = 0;
            exp_grant = '0;
        end else begin : upd
            reg done;
            done = 0;
            exp_grant = '0;
            for (k = 0; k < N; k = k + 1) begin
                if (!done && req[(ptr + k) % N]) begin
                    exp_grant[(ptr + k) % N] = 1'b1;
                    ptr = ((ptr + k) % N + 1) % N;
                    done = 1;
                end
            end
            if (done) grants_seen = grants_seen + 1;
            for (i = 0; i < N; i = i + 1) begin
                if (req[i] && !exp_grant[i]) wait_cnt[i] = wait_cnt[i] + 1;
                else wait_cnt[i] = 0;
                if (wait_cnt[i] > max_wait) max_wait = wait_cnt[i];
            end
        end
    end
endmodule
