// Self-checking testbench for the APB timer.
// The reference model is written from the spec's requirements (R1-R8), not from the RTL: it keeps the four registers and the count,
// predicts every output at every edge from the model state and the current inputs, and is compared just before each rising edge.
// The master obeys the APB master rules M1-M4 (spec.md): setup edge, then exactly one access edge; address, direction and data held;
// psel and penable low while rst_n is low. Reset may fall right after a setup edge (the transfer is then abandoned).
`timescale 1ns/1ps
module apb_timer_tb;
    localparam int CYCLES = 40000;

    logic clk = 0, rst_n = 1, psel = 0, penable = 0, pwrite = 0;
    logic [3:0] paddr = 4'h0;
    logic [7:0] pwdata = 8'h00;
    wire [7:0] prdata;
    wire pready, pslverr, irq;

    apb_timer dut (.clk(clk), .rst_n(rst_n), .psel(psel), .penable(penable), .pwrite(pwrite), .paddr(paddr),
                   .pwdata(pwdata), .prdata(prdata), .pready(pready), .pslverr(pslverr), .irq(irq));

`ifdef VL_PROPS
    `include "vl_props_inst.svh"
`endif

    always #5 clk = ~clk;

    // ---- model state (spec registers and the count) ----
    reg [7:0] m_load = 8'h00, m_cnt = 8'h00;
    reg m_en = 1'b0, m_ar = 1'b0, m_ie = 1'b0, m_flag = 1'b0;
    reg [63:0] nonce = 64'h0;
    integer seed = 1, checks = 0, errors = 0, cyc, r, ph = 0, hold = 0;
    integer n_expire = 0, n_oneshot = 0, n_reload = 0, n_setwins = 0, n_load_at_exp = 0, n_ctrl_at_exp = 0;
    integer n_unmapped = 0, n_reset_after_setup = 0, n_clear = 0, n_irq = 0, n_wr = 0, n_rd = 0, n_status_rd1 = 0;
    integer p_xfer = 50, p_rst = 2;           // percent / per-mille, changed per phase

    function automatic is_mapped(input [3:0] a);
        is_mapped = (a == 4'h0) || (a == 4'h4) || (a == 4'h8) || (a == 4'hC);
    endfunction

    function automatic [7:0] m_read(input [3:0] a);
        case (a)
            4'h0: m_read = m_load;
            4'h4: m_read = {5'b0, m_ie, m_ar, m_en};
            4'h8: m_read = m_cnt;
            4'hC: m_read = {7'b0, m_flag};
            default: m_read = 8'h00;
        endcase
    endfunction

    task automatic fail(input [8*40-1:0] what);
        begin
            errors = errors + 1;
            $display("VL_ERROR nonce=%016h t=%0t %0s prdata=%h pslverr=%b irq=%b cnt=%0d en=%b ar=%b ie=%b flag=%b",
                     nonce, $time, what, prdata, pslverr, irq, m_cnt, m_en, m_ar, m_ie, m_flag);
        end
    endtask

    // ---- model update on the rising edge (inputs are stable: the master drives them at the falling edge) ----
    reg x_, w_, exp_;
    reg [7:0] n_load, n_cnt;
    reg n_en, n_ar, n_ie, n_flag;
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            m_load = 8'h00; m_cnt = 8'h00; m_en = 1'b0; m_ar = 1'b0; m_ie = 1'b0; m_flag = 1'b0;
        end else begin
            x_ = psel && penable;
            w_ = x_ && pwrite;
            exp_ = m_en && (m_cnt == 8'h00);                     // R7: expired at this edge
            n_load = m_load; n_cnt = m_cnt; n_en = m_en; n_ar = m_ar; n_ie = m_ie; n_flag = m_flag;
            if (m_en) begin                                      // R6, R7
                if (m_cnt != 8'h00) n_cnt = m_cnt - 8'd1;
                else if (m_ar) n_cnt = m_load;
            end
            if (exp_ && !m_ar) n_en = 1'b0;                      // one-shot stops
            if (exp_) n_flag = 1'b1;
            if (w_ && paddr == 4'h0) begin n_load = pwdata; n_cnt = pwdata; end          // R5: write priority
            if (w_ && paddr == 4'h4) begin n_en = pwdata[0]; n_ar = pwdata[1]; n_ie = pwdata[2]; end
            if (w_ && paddr == 4'hC && pwdata[0] && !exp_) n_flag = 1'b0;                  // set wins over clear
            // coverage bookkeeping
            if (exp_) begin
                n_expire = n_expire + 1;
                if (m_ar) n_reload = n_reload + 1; else n_oneshot = n_oneshot + 1;
                if (w_ && paddr == 4'h0) n_load_at_exp = n_load_at_exp + 1;
                if (w_ && paddr == 4'h4) n_ctrl_at_exp = n_ctrl_at_exp + 1;
                if (w_ && paddr == 4'hC && pwdata[0]) n_setwins = n_setwins + 1;
            end
            if (w_ && paddr == 4'hC && pwdata[0] && m_flag) n_clear = n_clear + 1;
            if (x_ && !is_mapped(paddr)) n_unmapped = n_unmapped + 1;
            if (x_ && pwrite) n_wr = n_wr + 1;
            if (x_ && !pwrite) n_rd = n_rd + 1;
            if (x_ && !pwrite && paddr == 4'hC && m_flag) n_status_rd1 = n_status_rd1 + 1;
            if (m_flag && m_ie) n_irq = n_irq + 1;
            m_load = n_load; m_cnt = n_cnt; m_en = n_en; m_ar = n_ar; m_ie = n_ie; m_flag = n_flag;
        end
    end

    // ---- check every output just before the rising edge (R1-R4, R8) ----
    reg [7:0] e_rdata;
    reg e_err, e_irq;
    always @(negedge clk) begin
        #4;
        e_rdata = (psel && penable && !pwrite) ? m_read(paddr) : 8'h00;
        e_err = rst_n && psel && penable && !is_mapped(paddr);
        e_irq = m_flag && m_ie;
        checks = checks + 4;
        if (prdata !== e_rdata) fail("prdata mismatch");
        if (pready !== 1'b1)    fail("pready not 1");
        if (pslverr !== e_err)  fail("pslverr mismatch");
        if (irq !== e_irq)      fail("irq mismatch");
    end

    // ---- the master: obeys M1-M4 ----
    task automatic new_transfer;
        reg [3:0] a;
        reg [7:0] d;
        integer k;
        begin
            r = $random(seed); k = r[7:0] % 100;
            if (k < 6)       a = $random(seed);                  // any address: mostly unmapped, sometimes mapped
            else if (k < 28) a = 4'h0;
            else if (k < 52) a = 4'h4;
            else if (k < 76) a = 4'h8;
            else             a = 4'hC;
            r = $random(seed);
            pwrite = (r[3:0] < 8) ? 1'b1 : 1'b0;
            if (a == 4'h0 && r[7:4] < 12) d = r[11:8] % 6;       // mostly small LOAD values: expiry races happen often
            else if (a == 4'h4) d = (r[15:12] < 5) ? (r[18:16] | 8'h01) : $random(seed);
            else if (a == 4'hC) d = (r[15:12] < 9) ? 8'h01 : $random(seed);
            else d = $random(seed);
            paddr = a; pwdata = d; psel = 1'b1; penable = 1'b0; ph = 1;
        end
    endtask

    task automatic master_step;
        begin
            r = $random(seed);
            if (!rst_n) begin
                psel = 1'b0; penable = 1'b0; ph = 0;
                if (hold > 0) hold = hold - 1; else rst_n = 1'b1;
            end else if ((r[15:8] % 1000) < p_rst) begin        // reset falls (possibly right after a setup edge)
                if (ph == 1) n_reset_after_setup = n_reset_after_setup + 1;
                rst_n = 1'b0; psel = 1'b0; penable = 1'b0; ph = 0; hold = r[17:16];
            end else if (ph == 1) begin                          // access edge
                penable = 1'b1; ph = 2;
            end else begin
                penable = 1'b0;
                r = $random(seed);
                if ((r[11:4] % 100) < p_xfer) new_transfer;
                else begin psel = 1'b0; ph = 0; end
            end
        end
    endtask

    initial begin
        // Reset falls with a real 1 -> 0 edge at 1 ns, before the first clock edge (see the UART testbench).
        #1 rst_n = 0;
        if (!$value$plusargs("NONCE=%h", nonce)) nonce = 64'h0;
        if (!$value$plusargs("SEED=%d", seed)) seed = 1;
        repeat (3) @(negedge clk);
        rst_n = 1;
        for (cyc = 0; cyc < CYCLES; cyc = cyc + 1) begin
            @(negedge clk);
            case ((cyc / 2500) % 8)                              // traffic phases
                0: begin p_xfer = 50; p_rst = 2;  end
                1: begin p_xfer = 95; p_rst = 1;  end            // back-to-back transfers
                2: begin p_xfer = 20; p_rst = 2;  end            // sparse: the timer runs on its own
                3: begin p_xfer = 60; p_rst = 25; end            // many resets, many abandoned transfers
                4: begin p_xfer = 40; p_rst = 0;  end
                5: begin p_xfer = 90; p_rst = 3;  end
                6: begin p_xfer = 30; p_rst = 8;  end
                default: begin p_xfer = 70; p_rst = 1; end
            endcase
            master_step;
        end
        if (n_oneshot < 20 || n_reload < 40 || n_setwins < 3 || n_load_at_exp < 3 || n_ctrl_at_exp < 3 || n_unmapped < 100 ||
            n_reset_after_setup < 10 || n_clear < 20 || n_irq < 200 || n_status_rd1 < 20)
            fail("coverage: too few corner cases");
        $display("VL_STATS expire=%0d oneshot=%0d reload=%0d setwins=%0d load_at_exp=%0d ctrl_at_exp=%0d unmapped=%0d reset_after_setup=%0d clears=%0d irq_cycles=%0d wr=%0d rd=%0d",
                 n_expire, n_oneshot, n_reload, n_setwins, n_load_at_exp, n_ctrl_at_exp, n_unmapped, n_reset_after_setup, n_clear, n_irq, n_wr, n_rd);
        $display("VL_RESULT nonce=%016h checks=%0d errors=%0d", nonce, checks, errors);
        $finish;
    end
endmodule
