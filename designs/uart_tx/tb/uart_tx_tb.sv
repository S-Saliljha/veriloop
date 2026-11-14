// Self-checking testbench for the UART transmitter.
// The reference model is written from the spec's frame schedule (R5), not from
// the RTL's state machine: it only remembers when a frame was accepted and
// which byte it carries, then predicts tx and busy for every cycle.
`timescale 1ns/1ps
module uart_tx_tb;
    localparam int B = 4;               // CLKS_PER_BIT
    localparam int FRAME = 10 * B;
    localparam int CYCLES = 6000;

    logic clk = 0, rst_n = 1, tx_start = 0;   // rst_n driven to 0 at 1 ns; see the initial block
    logic [7:0] tx_data = 8'h00;
    wire tx, busy;

    uart_tx #(.CLKS_PER_BIT(B)) dut (.clk(clk), .rst_n(rst_n), .tx_start(tx_start), .tx_data(tx_data),
                                     .tx(tx), .busy(busy));

`ifdef VL_PROPS
    `include "vl_props_inst.svh"
`endif

    always #5 clk = ~clk;

    integer age = 0;            // edges since acceptance; 0 = idle
    reg [7:0] byte_q = 8'h00;
    reg exp_tx = 1'b1, exp_busy = 1'b0;
    reg [63:0] nonce = 64'h0;
    integer seed = 1, checks = 0, errors = 0, cyc, r;
    integer frames = 0, ignored = 0, back_to_back = 0;

    task automatic fail(input [8*40-1:0] what);
        begin
            errors = errors + 1;
            $display("VL_ERROR nonce=%016h t=%0t %0s age=%0d byte=%h tx=%b busy=%b", nonce, $time, what, age, byte_q, tx, busy);
        end
    endtask

    // Expected outputs after `age` edges since acceptance (R1, R3, R5).
    always @(*) begin
        if (age == 0) begin
            exp_tx = 1'b1; exp_busy = 1'b0;
        end else if (age <= B) begin
            exp_tx = 1'b0; exp_busy = 1'b1;
        end else if (age <= 9 * B) begin
            exp_tx = byte_q[(age - B - 1) / B]; exp_busy = 1'b1;
        end else begin
            exp_tx = 1'b1; exp_busy = 1'b1;
        end
    end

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
            checks = checks + 1;
            if (tx !== exp_tx)     fail("tx mismatch");
            if (busy !== exp_busy) fail("busy mismatch");
            r = $random(seed);
            // Mostly pulses, sometimes held high (back-to-back frames), sometimes during busy.
            if ((cyc / 500) % 3 == 1) tx_start = 1'b1;
            else tx_start = (r[4:0] == 0);
            tx_data = (r[9:6] == 0) ? 8'hA5 : $random(seed);   // directed value for c_byte_a5
        end
        if (frames < 50 || ignored < 20 || back_to_back < 5) fail("coverage: too few frames / ignored / back-to-back");
        $display("VL_STATS frames=%0d ignored=%0d back_to_back=%0d", frames, ignored, back_to_back);
        $display("VL_RESULT nonce=%016h checks=%0d errors=%0d", nonce, checks, errors);
        $finish;
    end

    // Model: acceptance and frame progress on the rising edge (R2, R4, R6).
    // age = number of edges since the accepting edge (1 right after it), 0 when idle.
    // busy is 1 for ages 1..FRAME; the edge that ends age FRAME returns to idle.
    reg just_ended = 1'b0;
    always @(posedge clk) begin
        if (!rst_n) begin
            age = 0;
            just_ended = 1'b0;
        end else if (age == 0) begin
            if (tx_start) begin                     // R2: accepted
                byte_q = tx_data;
                age = 1;
                frames = frames + 1;
                if (just_ended) back_to_back = back_to_back + 1;   // R6
            end
            just_ended = 1'b0;
        end else begin
            if (tx_start) ignored = ignored + 1;    // R4: busy, request ignored
            if (age == FRAME) begin
                age = 0;
                just_ended = 1'b1;
            end else begin
                age = age + 1;
            end
        end
    end
endmodule
