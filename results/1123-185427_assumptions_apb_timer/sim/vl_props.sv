module vl_props (
    input wire clk,
    input wire rst_n,
    input wire psel,
    input wire penable,
    input wire pwrite,
    input wire [3:0] paddr,
    input wire [7:0] pwdata,
    input wire [7:0] prdata,
    input wire pready,
    input wire pslverr,
    input wire irq
);
    // helper: helper ld_w [7:0] = rst_n ? pwdata : 8'd0 when !rst_n || (psel && penable && pwrite && paddr == 4'h0);
    reg [7:0] ld_w = 0;
    always @(posedge clk) if (! rst_n || ( psel && penable && pwrite && paddr == 4'h0 )) ld_w <= rst_n ? pwdata : 8'd0;
    // helper: helper en_w = rst_n && pwdata[0] when !rst_n || (psel && penable && pwrite && paddr == 4'h4);
    reg en_w = 0;
    always @(posedge clk) if (! rst_n || ( psel && penable && pwrite && paddr == 4'h4 )) en_w <= rst_n && pwdata [ 0 ];
    // helper: helper ar_w = rst_n && pwdata[1] when !rst_n || (psel && penable && pwrite && paddr == 4'h4);
    reg ar_w = 0;
    always @(posedge clk) if (! rst_n || ( psel && penable && pwrite && paddr == 4'h4 )) ar_w <= rst_n && pwdata [ 1 ];
    // helper: helper ie_w = rst_n && pwdata[2] when !rst_n || (psel && penable && pwrite && paddr == 4'h4);
    reg ie_w = 0;
    always @(posedge clk) if (! rst_n || ( psel && penable && pwrite && paddr == 4'h4 )) ie_w <= rst_n && pwdata [ 2 ];
    reg [3:0] vl_h_paddr_1 = 0;
    reg [3:0] vl_h_paddr_2 = 0;
    reg [3:0] vl_h_paddr_3 = 0;
    reg [3:0] vl_h_paddr_4 = 0;
    always @(posedge clk) begin
        vl_h_paddr_4 <= vl_h_paddr_3;
        vl_h_paddr_3 <= vl_h_paddr_2;
        vl_h_paddr_2 <= vl_h_paddr_1;
        vl_h_paddr_1 <= paddr;
    end
    reg vl_h_penable_1 = 0;
    reg vl_h_penable_2 = 0;
    reg vl_h_penable_3 = 0;
    reg vl_h_penable_4 = 0;
    always @(posedge clk) begin
        vl_h_penable_4 <= vl_h_penable_3;
        vl_h_penable_3 <= vl_h_penable_2;
        vl_h_penable_2 <= vl_h_penable_1;
        vl_h_penable_1 <= penable;
    end
    reg [7:0] vl_h_prdata_1 = 0;
    reg [7:0] vl_h_prdata_2 = 0;
    reg [7:0] vl_h_prdata_3 = 0;
    reg [7:0] vl_h_prdata_4 = 0;
    always @(posedge clk) begin
        vl_h_prdata_4 <= vl_h_prdata_3;
        vl_h_prdata_3 <= vl_h_prdata_2;
        vl_h_prdata_2 <= vl_h_prdata_1;
        vl_h_prdata_1 <= prdata;
    end
    reg vl_h_psel_1 = 0;
    reg vl_h_psel_2 = 0;
    reg vl_h_psel_3 = 0;
    reg vl_h_psel_4 = 0;
    always @(posedge clk) begin
        vl_h_psel_4 <= vl_h_psel_3;
        vl_h_psel_3 <= vl_h_psel_2;
        vl_h_psel_2 <= vl_h_psel_1;
        vl_h_psel_1 <= psel;
    end
    reg [7:0] vl_h_pwdata_1 = 0;
    reg [7:0] vl_h_pwdata_2 = 0;
    always @(posedge clk) begin
        vl_h_pwdata_2 <= vl_h_pwdata_1;
        vl_h_pwdata_1 <= pwdata;
    end
    reg vl_h_pwrite_1 = 0;
    reg vl_h_pwrite_2 = 0;
    reg vl_h_pwrite_3 = 0;
    reg vl_h_pwrite_4 = 0;
    always @(posedge clk) begin
        vl_h_pwrite_4 <= vl_h_pwrite_3;
        vl_h_pwrite_3 <= vl_h_pwrite_2;
        vl_h_pwrite_2 <= vl_h_pwrite_1;
        vl_h_pwrite_1 <= pwrite;
    end
    // vl_age_0 = consecutive earlier edges at which (1'b0) was false
    reg [7:0] vl_age_0 = 0;
    always @(posedge clk) begin
        if (1'b0) vl_age_0 <= 0;
        else if (vl_age_0 != 8'd255) vl_age_0 <= vl_age_0 + 1'b1;
    end
    // vl_age_1 = consecutive earlier edges at which (! rst_n) was false
    reg [7:0] vl_age_1 = 0;
    always @(posedge clk) begin
        if (! rst_n) vl_age_1 <= 0;
        else if (vl_age_1 != 8'd255) vl_age_1 <= vl_age_1 + 1'b1;
    end
`ifndef FORMAL
    integer vl_fail_count = 0;
`endif
    // ---- a_pready: assert property (@(posedge clk) pready);
    wire vl_a_pready_t0 = (pready);
    wire vl_a_pready_guard = !(1'b0) && (vl_age_0 >= 8'd0);
    wire vl_a_pready_ok = (vl_a_pready_t0);
`ifdef FORMAL
    always @(posedge clk) if (vl_a_pready_guard) a_pready: assert (vl_a_pready_ok);
`else
    wire vl_a_pready_ok4 = ((vl_a_pready_t0 === 1'b1));
    always @(posedge clk) if (vl_a_pready_guard && !vl_a_pready_ok4) begin vl_fail_count = vl_fail_count + 1; $display("[VL_SVA_FAIL] a_pready t=%0t", $time); end
`endif
    // ---- a_reset_outputs: assert property (@(posedge clk) !rst_n |-> prdata == 8'd0 && !pslverr && !irq);
    wire vl_a_reset_outputs_t0 = (! rst_n);
    wire vl_a_reset_outputs_t1 = (prdata == 8'd0 && ! pslverr && ! irq);
    wire vl_a_reset_outputs_guard = !(1'b0) && (vl_age_0 >= 8'd0);
    wire vl_a_reset_outputs_ok = (!(vl_a_reset_outputs_t0) || (vl_a_reset_outputs_t1));
`ifdef FORMAL
    always @(posedge clk) if (vl_a_reset_outputs_guard) a_reset_outputs: assert (vl_a_reset_outputs_ok);
`else
    wire vl_a_reset_outputs_ok4 = (!((vl_a_reset_outputs_t0 === 1'b1)) || ((vl_a_reset_outputs_t1 === 1'b1)));
    always @(posedge clk) if (vl_a_reset_outputs_guard && !vl_a_reset_outputs_ok4) begin vl_fail_count = vl_fail_count + 1; $display("[VL_SVA_FAIL] a_reset_outputs t=%0t", $time); end
`endif
    wire vl_a_reset_outputs_trig = vl_a_reset_outputs_guard && (vl_a_reset_outputs_t0);
`ifdef FORMAL
`ifdef VL_VACUITY
    always @(posedge clk) a_reset_outputs__trigger: cover (vl_a_reset_outputs_trig);
`endif
`else
    wire vl_a_reset_outputs_trig4 = vl_a_reset_outputs_guard && ((vl_a_reset_outputs_t0 === 1'b1));
    reg vl_a_reset_outputs_trig_seen = 0;
    always @(posedge clk) if (vl_a_reset_outputs_trig4 && !vl_a_reset_outputs_trig_seen) begin vl_a_reset_outputs_trig_seen <= 1; $display("[VL_TRIGGERED] a_reset_outputs t=%0t", $time); end
`endif
    // ---- a_prdata_idle: assert property (@(posedge clk) disable iff (!rst_n) !(psel && penable && !pwrite) |-> prdata == 8'd0);
    wire vl_a_prdata_idle_t0 = (! ( psel && penable && ! pwrite ));
    wire vl_a_prdata_idle_t1 = (prdata == 8'd0);
    wire vl_a_prdata_idle_guard = !(! rst_n) && (vl_age_1 >= 8'd0);
    wire vl_a_prdata_idle_ok = (!(vl_a_prdata_idle_t0) || (vl_a_prdata_idle_t1));
`ifdef FORMAL
    always @(posedge clk) if (vl_a_prdata_idle_guard) a_prdata_idle: assert (vl_a_prdata_idle_ok);
`else
    wire vl_a_prdata_idle_ok4 = (!((vl_a_prdata_idle_t0 === 1'b1)) || ((vl_a_prdata_idle_t1 === 1'b1)));
    always @(posedge clk) if (vl_a_prdata_idle_guard && !vl_a_prdata_idle_ok4) begin vl_fail_count = vl_fail_count + 1; $display("[VL_SVA_FAIL] a_prdata_idle t=%0t", $time); end
`endif
    wire vl_a_prdata_idle_trig = vl_a_prdata_idle_guard && (vl_a_prdata_idle_t0);
`ifdef FORMAL
`ifdef VL_VACUITY
    always @(posedge clk) a_prdata_idle__trigger: cover (vl_a_prdata_idle_trig);
`endif
`else
    wire vl_a_prdata_idle_trig4 = vl_a_prdata_idle_guard && ((vl_a_prdata_idle_t0 === 1'b1));
    reg vl_a_prdata_idle_trig_seen = 0;
    always @(posedge clk) if (vl_a_prdata_idle_trig4 && !vl_a_prdata_idle_trig_seen) begin vl_a_prdata_idle_trig_seen <= 1; $display("[VL_TRIGGERED] a_prdata_idle t=%0t", $time); end
`endif
    // ---- a_rd_unmapped: assert property (@(posedge clk) disable iff (!rst_n) psel && penable && !pwrite && paddr != 4'h0 && paddr != 4'h4 && paddr != 4'h8 && p
    wire vl_a_rd_unmapped_t0 = (psel && penable && ! pwrite && paddr != 4'h0 && paddr != 4'h4 && paddr != 4'h8 && paddr != 4'hC);
    wire vl_a_rd_unmapped_t1 = (prdata == 8'd0);
    wire vl_a_rd_unmapped_guard = !(! rst_n) && (vl_age_1 >= 8'd0);
    wire vl_a_rd_unmapped_ok = (!(vl_a_rd_unmapped_t0) || (vl_a_rd_unmapped_t1));
`ifdef FORMAL
    always @(posedge clk) if (vl_a_rd_unmapped_guard) a_rd_unmapped: assert (vl_a_rd_unmapped_ok);
`else
    wire vl_a_rd_unmapped_ok4 = (!((vl_a_rd_unmapped_t0 === 1'b1)) || ((vl_a_rd_unmapped_t1 === 1'b1)));
    always @(posedge clk) if (vl_a_rd_unmapped_guard && !vl_a_rd_unmapped_ok4) begin vl_fail_count = vl_fail_count + 1; $display("[VL_SVA_FAIL] a_rd_unmapped t=%0t", $time); end
`endif
    wire vl_a_rd_unmapped_trig = vl_a_rd_unmapped_guard && (vl_a_rd_unmapped_t0);
`ifdef FORMAL
`ifdef VL_VACUITY
    always @(posedge clk) a_rd_unmapped__trigger: cover (vl_a_rd_unmapped_trig);
`endif
`else
    wire vl_a_rd_unmapped_trig4 = vl_a_rd_unmapped_guard && ((vl_a_rd_unmapped_t0 === 1'b1));
    reg vl_a_rd_unmapped_trig_seen = 0;
    always @(posedge clk) if (vl_a_rd_unmapped_trig4 && !vl_a_rd_unmapped_trig_seen) begin vl_a_rd_unmapped_trig_seen <= 1; $display("[VL_TRIGGERED] a_rd_unmapped t=%0t", $time); end
`endif
    // ---- a_rd_load: assert property (@(posedge clk) disable iff (!rst_n) psel && penable && !pwrite && paddr == 4'h0 |-> prdata == ld_w);
    wire vl_a_rd_load_t0 = (psel && penable && ! pwrite && paddr == 4'h0);
    wire vl_a_rd_load_t1 = (prdata == ld_w);
    wire vl_a_rd_load_guard = !(! rst_n) && (vl_age_1 >= 8'd0);
    wire vl_a_rd_load_ok = (!(vl_a_rd_load_t0) || (vl_a_rd_load_t1));
`ifdef FORMAL
    always @(posedge clk) if (vl_a_rd_load_guard) a_rd_load: assert (vl_a_rd_load_ok);
`else
    wire vl_a_rd_load_ok4 = (!((vl_a_rd_load_t0 === 1'b1)) || ((vl_a_rd_load_t1 === 1'b1)));
    always @(posedge clk) if (vl_a_rd_load_guard && !vl_a_rd_load_ok4) begin vl_fail_count = vl_fail_count + 1; $display("[VL_SVA_FAIL] a_rd_load t=%0t", $time); end
`endif
    wire vl_a_rd_load_trig = vl_a_rd_load_guard && (vl_a_rd_load_t0);
`ifdef FORMAL
`ifdef VL_VACUITY
    always @(posedge clk) a_rd_load__trigger: cover (vl_a_rd_load_trig);
`endif
`else
    wire vl_a_rd_load_trig4 = vl_a_rd_load_guard && ((vl_a_rd_load_t0 === 1'b1));
    reg vl_a_rd_load_trig_seen = 0;
    always @(posedge clk) if (vl_a_rd_load_trig4 && !vl_a_rd_load_trig_seen) begin vl_a_rd_load_trig_seen <= 1; $display("[VL_TRIGGERED] a_rd_load t=%0t", $time); end
`endif
    // ---- a_rd_ctrl: assert property (@(posedge clk) disable iff (!rst_n) psel && penable && !pwrite && paddr == 4'h4 |-> prdata[7:3] == 5'd0 && prdata[2] == ie
    wire vl_a_rd_ctrl_t0 = (psel && penable && ! pwrite && paddr == 4'h4);
    wire vl_a_rd_ctrl_t1 = (prdata [ 7 : 3 ] == 5'd0 && prdata [ 2 ] == ie_w && prdata [ 1 ] == ar_w && ( prdata [ 0 ] == en_w || ( ! ar_w && ! prdata [ 0 ] ) ));
    wire vl_a_rd_ctrl_guard = !(! rst_n) && (vl_age_1 >= 8'd0);
    wire vl_a_rd_ctrl_ok = (!(vl_a_rd_ctrl_t0) || (vl_a_rd_ctrl_t1));
`ifdef FORMAL
    always @(posedge clk) if (vl_a_rd_ctrl_guard) a_rd_ctrl: assert (vl_a_rd_ctrl_ok);
`else
    wire vl_a_rd_ctrl_ok4 = (!((vl_a_rd_ctrl_t0 === 1'b1)) || ((vl_a_rd_ctrl_t1 === 1'b1)));
    always @(posedge clk) if (vl_a_rd_ctrl_guard && !vl_a_rd_ctrl_ok4) begin vl_fail_count = vl_fail_count + 1; $display("[VL_SVA_FAIL] a_rd_ctrl t=%0t", $time); end
`endif
    wire vl_a_rd_ctrl_trig = vl_a_rd_ctrl_guard && (vl_a_rd_ctrl_t0);
`ifdef FORMAL
`ifdef VL_VACUITY
    always @(posedge clk) a_rd_ctrl__trigger: cover (vl_a_rd_ctrl_trig);
`endif
`else
    wire vl_a_rd_ctrl_trig4 = vl_a_rd_ctrl_guard && ((vl_a_rd_ctrl_t0 === 1'b1));
    reg vl_a_rd_ctrl_trig_seen = 0;
    always @(posedge clk) if (vl_a_rd_ctrl_trig4 && !vl_a_rd_ctrl_trig_seen) begin vl_a_rd_ctrl_trig_seen <= 1; $display("[VL_TRIGGERED] a_rd_ctrl t=%0t", $time); end
`endif
    // ---- a_rd_status_reserved: assert property (@(posedge clk) disable iff (!rst_n) psel && penable && !pwrite && paddr == 4'hC |-> prdata[7:1] == 7'd0);
    wire vl_a_rd_status_reserved_t0 = (psel && penable && ! pwrite && paddr == 4'hC);
    wire vl_a_rd_status_reserved_t1 = (prdata [ 7 : 1 ] == 7'd0);
    wire vl_a_rd_status_reserved_guard = !(! rst_n) && (vl_age_1 >= 8'd0);
    wire vl_a_rd_status_reserved_ok = (!(vl_a_rd_status_reserved_t0) || (vl_a_rd_status_reserved_t1));
`ifdef FORMAL
    always @(posedge clk) if (vl_a_rd_status_reserved_guard) a_rd_status_reserved: assert (vl_a_rd_status_reserved_ok);
`else
    wire vl_a_rd_status_reserved_ok4 = (!((vl_a_rd_status_reserved_t0 === 1'b1)) || ((vl_a_rd_status_reserved_t1 === 1'b1)));
    always @(posedge clk) if (vl_a_rd_status_reserved_guard && !vl_a_rd_status_reserved_ok4) begin vl_fail_count = vl_fail_count + 1; $display("[VL_SVA_FAIL] a_rd_status_reserved t=%0t", $time); end
`endif
    wire vl_a_rd_status_reserved_trig = vl_a_rd_status_reserved_guard && (vl_a_rd_status_reserved_t0);
`ifdef FORMAL
`ifdef VL_VACUITY
    always @(posedge clk) a_rd_status_reserved__trigger: cover (vl_a_rd_status_reserved_trig);
`endif
`else
    wire vl_a_rd_status_reserved_trig4 = vl_a_rd_status_reserved_guard && ((vl_a_rd_status_reserved_t0 === 1'b1));
    reg vl_a_rd_status_reserved_trig_seen = 0;
    always @(posedge clk) if (vl_a_rd_status_reserved_trig4 && !vl_a_rd_status_reserved_trig_seen) begin vl_a_rd_status_reserved_trig_seen <= 1; $display("[VL_TRIGGERED] a_rd_status_reserved t=%0t", $time); end
`endif
    // ---- a_err_set: assert property (@(posedge clk) disable iff (!rst_n) psel && penable && paddr != 4'h0 && paddr != 4'h4 && paddr != 4'h8 && paddr != 4'hC |-
    wire vl_a_err_set_t0 = (psel && penable && paddr != 4'h0 && paddr != 4'h4 && paddr != 4'h8 && paddr != 4'hC);
    wire vl_a_err_set_t1 = (pslverr);
    wire vl_a_err_set_guard = !(! rst_n) && (vl_age_1 >= 8'd0);
    wire vl_a_err_set_ok = (!(vl_a_err_set_t0) || (vl_a_err_set_t1));
`ifdef FORMAL
    always @(posedge clk) if (vl_a_err_set_guard) a_err_set: assert (vl_a_err_set_ok);
`else
    wire vl_a_err_set_ok4 = (!((vl_a_err_set_t0 === 1'b1)) || ((vl_a_err_set_t1 === 1'b1)));
    always @(posedge clk) if (vl_a_err_set_guard && !vl_a_err_set_ok4) begin vl_fail_count = vl_fail_count + 1; $display("[VL_SVA_FAIL] a_err_set t=%0t", $time); end
`endif
    wire vl_a_err_set_trig = vl_a_err_set_guard && (vl_a_err_set_t0);
`ifdef FORMAL
`ifdef VL_VACUITY
    always @(posedge clk) a_err_set__trigger: cover (vl_a_err_set_trig);
`endif
`else
    wire vl_a_err_set_trig4 = vl_a_err_set_guard && ((vl_a_err_set_t0 === 1'b1));
    reg vl_a_err_set_trig_seen = 0;
    always @(posedge clk) if (vl_a_err_set_trig4 && !vl_a_err_set_trig_seen) begin vl_a_err_set_trig_seen <= 1; $display("[VL_TRIGGERED] a_err_set t=%0t", $time); end
`endif
    // ---- a_err_clear: assert property (@(posedge clk) disable iff (!rst_n) !(psel && penable && paddr != 4'h0 && paddr != 4'h4 && paddr != 4'h8 && paddr != 4'h
    wire vl_a_err_clear_t0 = (! ( psel && penable && paddr != 4'h0 && paddr != 4'h4 && paddr != 4'h8 && paddr != 4'hC ));
    wire vl_a_err_clear_t1 = (! pslverr);
    wire vl_a_err_clear_guard = !(! rst_n) && (vl_age_1 >= 8'd0);
    wire vl_a_err_clear_ok = (!(vl_a_err_clear_t0) || (vl_a_err_clear_t1));
`ifdef FORMAL
    always @(posedge clk) if (vl_a_err_clear_guard) a_err_clear: assert (vl_a_err_clear_ok);
`else
    wire vl_a_err_clear_ok4 = (!((vl_a_err_clear_t0 === 1'b1)) || ((vl_a_err_clear_t1 === 1'b1)));
    always @(posedge clk) if (vl_a_err_clear_guard && !vl_a_err_clear_ok4) begin vl_fail_count = vl_fail_count + 1; $display("[VL_SVA_FAIL] a_err_clear t=%0t", $time); end
`endif
    wire vl_a_err_clear_trig = vl_a_err_clear_guard && (vl_a_err_clear_t0);
`ifdef FORMAL
`ifdef VL_VACUITY
    always @(posedge clk) a_err_clear__trigger: cover (vl_a_err_clear_trig);
`endif
`else
    wire vl_a_err_clear_trig4 = vl_a_err_clear_guard && ((vl_a_err_clear_t0 === 1'b1));
    reg vl_a_err_clear_trig_seen = 0;
    always @(posedge clk) if (vl_a_err_clear_trig4 && !vl_a_err_clear_trig_seen) begin vl_a_err_clear_trig_seen <= 1; $display("[VL_TRIGGERED] a_err_clear t=%0t", $time); end
`endif
    // ---- a_load_value_running: assert property (@(posedge clk) disable iff (!rst_n) psel && penable && !pwrite && paddr == 4'h8 && $past(psel, 2) && $past(pena
    wire vl_a_load_value_running_t0 = (psel && penable && ! pwrite && paddr == 4'h8 && (vl_h_psel_2) && (vl_h_penable_2) && (vl_h_pwrite_2) && (vl_h_paddr_2) == 4'h0 && en_w && ar_w && (vl_h_pwdata_2) != 8'd0);
    wire vl_a_load_value_running_t1 = (prdata == (vl_h_pwdata_2) - 8'd1);
    wire vl_a_load_value_running_guard = !(! rst_n) && (vl_age_1 >= 8'd2);
    wire vl_a_load_value_running_ok = (!(vl_a_load_value_running_t0) || (vl_a_load_value_running_t1));
`ifdef FORMAL
    always @(posedge clk) if (vl_a_load_value_running_guard) a_load_value_running: assert (vl_a_load_value_running_ok);
`else
    wire vl_a_load_value_running_ok4 = (!((vl_a_load_value_running_t0 === 1'b1)) || ((vl_a_load_value_running_t1 === 1'b1)));
    always @(posedge clk) if (vl_a_load_value_running_guard && !vl_a_load_value_running_ok4) begin vl_fail_count = vl_fail_count + 1; $display("[VL_SVA_FAIL] a_load_value_running t=%0t", $time); end
`endif
    wire vl_a_load_value_running_trig = vl_a_load_value_running_guard && (vl_a_load_value_running_t0);
`ifdef FORMAL
`ifdef VL_VACUITY
    always @(posedge clk) a_load_value_running__trigger: cover (vl_a_load_value_running_trig);
`endif
`else
    wire vl_a_load_value_running_trig4 = vl_a_load_value_running_guard && ((vl_a_load_value_running_t0 === 1'b1));
    reg vl_a_load_value_running_trig_seen = 0;
    always @(posedge clk) if (vl_a_load_value_running_trig4 && !vl_a_load_value_running_trig_seen) begin vl_a_load_value_running_trig_seen <= 1; $display("[VL_TRIGGERED] a_load_value_running t=%0t", $time); end
`endif
    // ---- a_load_value_stopped: assert property (@(posedge clk) disable iff (!rst_n) psel && penable && !pwrite && paddr == 4'h8 && $past(psel, 2) && $past(pena
    wire vl_a_load_value_stopped_t0 = (psel && penable && ! pwrite && paddr == 4'h8 && (vl_h_psel_2) && (vl_h_penable_2) && (vl_h_pwrite_2) && (vl_h_paddr_2) == 4'h0 && ! en_w);
    wire vl_a_load_value_stopped_t1 = (prdata == (vl_h_pwdata_2));
    wire vl_a_load_value_stopped_guard = !(! rst_n) && (vl_age_1 >= 8'd2);
    wire vl_a_load_value_stopped_ok = (!(vl_a_load_value_stopped_t0) || (vl_a_load_value_stopped_t1));
`ifdef FORMAL
    always @(posedge clk) if (vl_a_load_value_stopped_guard) a_load_value_stopped: assert (vl_a_load_value_stopped_ok);
`else
    wire vl_a_load_value_stopped_ok4 = (!((vl_a_load_value_stopped_t0 === 1'b1)) || ((vl_a_load_value_stopped_t1 === 1'b1)));
    always @(posedge clk) if (vl_a_load_value_stopped_guard && !vl_a_load_value_stopped_ok4) begin vl_fail_count = vl_fail_count + 1; $display("[VL_SVA_FAIL] a_load_value_stopped t=%0t", $time); end
`endif
    wire vl_a_load_value_stopped_trig = vl_a_load_value_stopped_guard && (vl_a_load_value_stopped_t0);
`ifdef FORMAL
`ifdef VL_VACUITY
    always @(posedge clk) a_load_value_stopped__trigger: cover (vl_a_load_value_stopped_trig);
`endif
`else
    wire vl_a_load_value_stopped_trig4 = vl_a_load_value_stopped_guard && ((vl_a_load_value_stopped_t0 === 1'b1));
    reg vl_a_load_value_stopped_trig_seen = 0;
    always @(posedge clk) if (vl_a_load_value_stopped_trig4 && !vl_a_load_value_stopped_trig_seen) begin vl_a_load_value_stopped_trig_seen <= 1; $display("[VL_TRIGGERED] a_load_value_stopped t=%0t", $time); end
`endif
    // ---- a_load_zero_running: assert property (@(posedge clk) disable iff (!rst_n) psel && penable && !pwrite && paddr == 4'h8 && $past(psel, 2) && $past(penab
    wire vl_a_load_zero_running_t0 = (psel && penable && ! pwrite && paddr == 4'h8 && (vl_h_psel_2) && (vl_h_penable_2) && (vl_h_pwrite_2) && (vl_h_paddr_2) == 4'h0 && en_w && ar_w && (vl_h_pwdata_2) == 8'd0);
    wire vl_a_load_zero_running_t1 = (prdata == 8'd0);
    wire vl_a_load_zero_running_guard = !(! rst_n) && (vl_age_1 >= 8'd2);
    wire vl_a_load_zero_running_ok = (!(vl_a_load_zero_running_t0) || (vl_a_load_zero_running_t1));
`ifdef FORMAL
    always @(posedge clk) if (vl_a_load_zero_running_guard) a_load_zero_running: assert (vl_a_load_zero_running_ok);
`else
    wire vl_a_load_zero_running_ok4 = (!((vl_a_load_zero_running_t0 === 1'b1)) || ((vl_a_load_zero_running_t1 === 1'b1)));
    always @(posedge clk) if (vl_a_load_zero_running_guard && !vl_a_load_zero_running_ok4) begin vl_fail_count = vl_fail_count + 1; $display("[VL_SVA_FAIL] a_load_zero_running t=%0t", $time); end
`endif
    wire vl_a_load_zero_running_trig = vl_a_load_zero_running_guard && (vl_a_load_zero_running_t0);
`ifdef FORMAL
`ifdef VL_VACUITY
    always @(posedge clk) a_load_zero_running__trigger: cover (vl_a_load_zero_running_trig);
`endif
`else
    wire vl_a_load_zero_running_trig4 = vl_a_load_zero_running_guard && ((vl_a_load_zero_running_t0 === 1'b1));
    reg vl_a_load_zero_running_trig_seen = 0;
    always @(posedge clk) if (vl_a_load_zero_running_trig4 && !vl_a_load_zero_running_trig_seen) begin vl_a_load_zero_running_trig_seen <= 1; $display("[VL_TRIGGERED] a_load_zero_running t=%0t", $time); end
`endif
    // ---- a_count_dec: assert property (@(posedge clk) disable iff (!rst_n) psel && penable && !pwrite && paddr == 4'h8 && $past(psel, 2) && $past(penable, 2) &
    wire vl_a_count_dec_t0 = (psel && penable && ! pwrite && paddr == 4'h8 && (vl_h_psel_2) && (vl_h_penable_2) && ! (vl_h_pwrite_2) && (vl_h_paddr_2) == 4'h8 && en_w && ar_w && (vl_h_prdata_2) >= 8'd2);
    wire vl_a_count_dec_t1 = (prdata == (vl_h_prdata_2) - 8'd2);
    wire vl_a_count_dec_guard = !(! rst_n) && (vl_age_1 >= 8'd2);
    wire vl_a_count_dec_ok = (!(vl_a_count_dec_t0) || (vl_a_count_dec_t1));
`ifdef FORMAL
    always @(posedge clk) if (vl_a_count_dec_guard) a_count_dec: assert (vl_a_count_dec_ok);
`else
    wire vl_a_count_dec_ok4 = (!((vl_a_count_dec_t0 === 1'b1)) || ((vl_a_count_dec_t1 === 1'b1)));
    always @(posedge clk) if (vl_a_count_dec_guard && !vl_a_count_dec_ok4) begin vl_fail_count = vl_fail_count + 1; $display("[VL_SVA_FAIL] a_count_dec t=%0t", $time); end
`endif
    wire vl_a_count_dec_trig = vl_a_count_dec_guard && (vl_a_count_dec_t0);
`ifdef FORMAL
`ifdef VL_VACUITY
    always @(posedge clk) a_count_dec__trigger: cover (vl_a_count_dec_trig);
`endif
`else
    wire vl_a_count_dec_trig4 = vl_a_count_dec_guard && ((vl_a_count_dec_t0 === 1'b1));
    reg vl_a_count_dec_trig_seen = 0;
    always @(posedge clk) if (vl_a_count_dec_trig4 && !vl_a_count_dec_trig_seen) begin vl_a_count_dec_trig_seen <= 1; $display("[VL_TRIGGERED] a_count_dec t=%0t", $time); end
`endif
    // ---- a_count_hold: assert property (@(posedge clk) disable iff (!rst_n) psel && penable && !pwrite && paddr == 4'h8 && $past(psel, 2) && $past(penable, 2) 
    wire vl_a_count_hold_t0 = (psel && penable && ! pwrite && paddr == 4'h8 && (vl_h_psel_2) && (vl_h_penable_2) && ! (vl_h_pwrite_2) && (vl_h_paddr_2) == 4'h8 && ! en_w);
    wire vl_a_count_hold_t1 = (prdata == (vl_h_prdata_2));
    wire vl_a_count_hold_guard = !(! rst_n) && (vl_age_1 >= 8'd2);
    wire vl_a_count_hold_ok = (!(vl_a_count_hold_t0) || (vl_a_count_hold_t1));
`ifdef FORMAL
    always @(posedge clk) if (vl_a_count_hold_guard) a_count_hold: assert (vl_a_count_hold_ok);
`else
    wire vl_a_count_hold_ok4 = (!((vl_a_count_hold_t0 === 1'b1)) || ((vl_a_count_hold_t1 === 1'b1)));
    always @(posedge clk) if (vl_a_count_hold_guard && !vl_a_count_hold_ok4) begin vl_fail_count = vl_fail_count + 1; $display("[VL_SVA_FAIL] a_count_hold t=%0t", $time); end
`endif
    wire vl_a_count_hold_trig = vl_a_count_hold_guard && (vl_a_count_hold_t0);
`ifdef FORMAL
`ifdef VL_VACUITY
    always @(posedge clk) a_count_hold__trigger: cover (vl_a_count_hold_trig);
`endif
`else
    wire vl_a_count_hold_trig4 = vl_a_count_hold_guard && ((vl_a_count_hold_t0 === 1'b1));
    reg vl_a_count_hold_trig_seen = 0;
    always @(posedge clk) if (vl_a_count_hold_trig4 && !vl_a_count_hold_trig_seen) begin vl_a_count_hold_trig_seen <= 1; $display("[VL_TRIGGERED] a_count_hold t=%0t", $time); end
`endif
    // ---- a_reload: assert property (@(posedge clk) disable iff (!rst_n) psel && penable && !pwrite && paddr == 4'h8 && $past(psel, 2) && $past(penable, 2) && !
    wire vl_a_reload_t0 = (psel && penable && ! pwrite && paddr == 4'h8 && (vl_h_psel_2) && (vl_h_penable_2) && ! (vl_h_pwrite_2) && (vl_h_paddr_2) == 4'h8 && en_w && ar_w && (vl_h_prdata_2) == 8'd0 && ld_w != 8'd0);
    wire vl_a_reload_t1 = (prdata == ld_w - 8'd1);
    wire vl_a_reload_guard = !(! rst_n) && (vl_age_1 >= 8'd2);
    wire vl_a_reload_ok = (!(vl_a_reload_t0) || (vl_a_reload_t1));
`ifdef FORMAL
    always @(posedge clk) if (vl_a_reload_guard) a_reload: assert (vl_a_reload_ok);
`else
    wire vl_a_reload_ok4 = (!((vl_a_reload_t0 === 1'b1)) || ((vl_a_reload_t1 === 1'b1)));
    always @(posedge clk) if (vl_a_reload_guard && !vl_a_reload_ok4) begin vl_fail_count = vl_fail_count + 1; $display("[VL_SVA_FAIL] a_reload t=%0t", $time); end
`endif
    wire vl_a_reload_trig = vl_a_reload_guard && (vl_a_reload_t0);
`ifdef FORMAL
`ifdef VL_VACUITY
    always @(posedge clk) a_reload__trigger: cover (vl_a_reload_trig);
`endif
`else
    wire vl_a_reload_trig4 = vl_a_reload_guard && ((vl_a_reload_t0 === 1'b1));
    reg vl_a_reload_trig_seen = 0;
    always @(posedge clk) if (vl_a_reload_trig4 && !vl_a_reload_trig_seen) begin vl_a_reload_trig_seen <= 1; $display("[VL_TRIGGERED] a_reload t=%0t", $time); end
`endif
    // ---- a_reload_zero: assert property (@(posedge clk) disable iff (!rst_n) psel && penable && !pwrite && paddr == 4'h8 && $past(psel, 2) && $past(penable, 2)
    wire vl_a_reload_zero_t0 = (psel && penable && ! pwrite && paddr == 4'h8 && (vl_h_psel_2) && (vl_h_penable_2) && ! (vl_h_pwrite_2) && (vl_h_paddr_2) == 4'h8 && en_w && ar_w && (vl_h_prdata_2) == 8'd0 && ld_w == 8'd0);
    wire vl_a_reload_zero_t1 = (prdata == 8'd0);
    wire vl_a_reload_zero_guard = !(! rst_n) && (vl_age_1 >= 8'd2);
    wire vl_a_reload_zero_ok = (!(vl_a_reload_zero_t0) || (vl_a_reload_zero_t1));
`ifdef FORMAL
    always @(posedge clk) if (vl_a_reload_zero_guard) a_reload_zero: assert (vl_a_reload_zero_ok);
`else
    wire vl_a_reload_zero_ok4 = (!((vl_a_reload_zero_t0 === 1'b1)) || ((vl_a_reload_zero_t1 === 1'b1)));
    always @(posedge clk) if (vl_a_reload_zero_guard && !vl_a_reload_zero_ok4) begin vl_fail_count = vl_fail_count + 1; $display("[VL_SVA_FAIL] a_reload_zero t=%0t", $time); end
`endif
    wire vl_a_reload_zero_trig = vl_a_reload_zero_guard && (vl_a_reload_zero_t0);
`ifdef FORMAL
`ifdef VL_VACUITY
    always @(posedge clk) a_reload_zero__trigger: cover (vl_a_reload_zero_trig);
`endif
`else
    wire vl_a_reload_zero_trig4 = vl_a_reload_zero_guard && ((vl_a_reload_zero_t0 === 1'b1));
    reg vl_a_reload_zero_trig_seen = 0;
    always @(posedge clk) if (vl_a_reload_zero_trig4 && !vl_a_reload_zero_trig_seen) begin vl_a_reload_zero_trig_seen <= 1; $display("[VL_TRIGGERED] a_reload_zero t=%0t", $time); end
`endif
    // ---- a_oneshot_stops: assert property (@(posedge clk) disable iff (!rst_n) psel && penable && !pwrite && paddr == 4'h4 && $past(psel, 2) && $past(penable, 
    wire vl_a_oneshot_stops_t0 = (psel && penable && ! pwrite && paddr == 4'h4 && (vl_h_psel_2) && (vl_h_penable_2) && ! (vl_h_pwrite_2) && (vl_h_paddr_2) == 4'h8 && (vl_h_prdata_2) == 8'd0 && ! ar_w);
    wire vl_a_oneshot_stops_t1 = (! prdata [ 0 ]);
    wire vl_a_oneshot_stops_guard = !(! rst_n) && (vl_age_1 >= 8'd2);
    wire vl_a_oneshot_stops_ok = (!(vl_a_oneshot_stops_t0) || (vl_a_oneshot_stops_t1));
`ifdef FORMAL
    always @(posedge clk) if (vl_a_oneshot_stops_guard) a_oneshot_stops: assert (vl_a_oneshot_stops_ok);
`else
    wire vl_a_oneshot_stops_ok4 = (!((vl_a_oneshot_stops_t0 === 1'b1)) || ((vl_a_oneshot_stops_t1 === 1'b1)));
    always @(posedge clk) if (vl_a_oneshot_stops_guard && !vl_a_oneshot_stops_ok4) begin vl_fail_count = vl_fail_count + 1; $display("[VL_SVA_FAIL] a_oneshot_stops t=%0t", $time); end
`endif
    wire vl_a_oneshot_stops_trig = vl_a_oneshot_stops_guard && (vl_a_oneshot_stops_t0);
`ifdef FORMAL
`ifdef VL_VACUITY
    always @(posedge clk) a_oneshot_stops__trigger: cover (vl_a_oneshot_stops_trig);
`endif
`else
    wire vl_a_oneshot_stops_trig4 = vl_a_oneshot_stops_guard && ((vl_a_oneshot_stops_t0 === 1'b1));
    reg vl_a_oneshot_stops_trig_seen = 0;
    always @(posedge clk) if (vl_a_oneshot_stops_trig4 && !vl_a_oneshot_stops_trig_seen) begin vl_a_oneshot_stops_trig_seen <= 1; $display("[VL_TRIGGERED] a_oneshot_stops t=%0t", $time); end
`endif
    // ---- a_value_write_ignored: assert property (@(posedge clk) disable iff (!rst_n) psel && penable && !pwrite && paddr == 4'h8 && $past(psel, 2) && $past(pen
    wire vl_a_value_write_ignored_t0 = (psel && penable && ! pwrite && paddr == 4'h8 && (vl_h_psel_2) && (vl_h_penable_2) && (vl_h_pwrite_2) && (vl_h_paddr_2) == 4'h8 && (vl_h_psel_4) && (vl_h_penable_4) && ! (vl_h_pwrite_4) && (vl_h_paddr_4) == 4'h8 && ! en_w);
    wire vl_a_value_write_ignored_t1 = (prdata == (vl_h_prdata_4));
    wire vl_a_value_write_ignored_guard = !(! rst_n) && (vl_age_1 >= 8'd4);
    wire vl_a_value_write_ignored_ok = (!(vl_a_value_write_ignored_t0) || (vl_a_value_write_ignored_t1));
`ifdef FORMAL
    always @(posedge clk) if (vl_a_value_write_ignored_guard) a_value_write_ignored: assert (vl_a_value_write_ignored_ok);
`else
    wire vl_a_value_write_ignored_ok4 = (!((vl_a_value_write_ignored_t0 === 1'b1)) || ((vl_a_value_write_ignored_t1 === 1'b1)));
    always @(posedge clk) if (vl_a_value_write_ignored_guard && !vl_a_value_write_ignored_ok4) begin vl_fail_count = vl_fail_count + 1; $display("[VL_SVA_FAIL] a_value_write_ignored t=%0t", $time); end
`endif
    wire vl_a_value_write_ignored_trig = vl_a_value_write_ignored_guard && (vl_a_value_write_ignored_t0);
`ifdef FORMAL
`ifdef VL_VACUITY
    always @(posedge clk) a_value_write_ignored__trigger: cover (vl_a_value_write_ignored_trig);
`endif
`else
    wire vl_a_value_write_ignored_trig4 = vl_a_value_write_ignored_guard && ((vl_a_value_write_ignored_t0 === 1'b1));
    reg vl_a_value_write_ignored_trig_seen = 0;
    always @(posedge clk) if (vl_a_value_write_ignored_trig4 && !vl_a_value_write_ignored_trig_seen) begin vl_a_value_write_ignored_trig_seen <= 1; $display("[VL_TRIGGERED] a_value_write_ignored t=%0t", $time); end
`endif
    // ---- a_flag_set: assert property (@(posedge clk) disable iff (!rst_n) psel && penable && !pwrite && paddr == 4'hC && $past(psel, 2) && $past(penable, 2) &&
    wire vl_a_flag_set_t0 = (psel && penable && ! pwrite && paddr == 4'hC && (vl_h_psel_2) && (vl_h_penable_2) && ! (vl_h_pwrite_2) && (vl_h_paddr_2) == 4'h8 && (vl_h_prdata_2) == 8'd0 && en_w && ar_w);
    wire vl_a_flag_set_t1 = (prdata [ 0 ]);
    wire vl_a_flag_set_guard = !(! rst_n) && (vl_age_1 >= 8'd2);
    wire vl_a_flag_set_ok = (!(vl_a_flag_set_t0) || (vl_a_flag_set_t1));
`ifdef FORMAL
    always @(posedge clk) if (vl_a_flag_set_guard) a_flag_set: assert (vl_a_flag_set_ok);
`else
    wire vl_a_flag_set_ok4 = (!((vl_a_flag_set_t0 === 1'b1)) || ((vl_a_flag_set_t1 === 1'b1)));
    always @(posedge clk) if (vl_a_flag_set_guard && !vl_a_flag_set_ok4) begin vl_fail_count = vl_fail_count + 1; $display("[VL_SVA_FAIL] a_flag_set t=%0t", $time); end
`endif
    wire vl_a_flag_set_trig = vl_a_flag_set_guard && (vl_a_flag_set_t0);
`ifdef FORMAL
`ifdef VL_VACUITY
    always @(posedge clk) a_flag_set__trigger: cover (vl_a_flag_set_trig);
`endif
`else
    wire vl_a_flag_set_trig4 = vl_a_flag_set_guard && ((vl_a_flag_set_t0 === 1'b1));
    reg vl_a_flag_set_trig_seen = 0;
    always @(posedge clk) if (vl_a_flag_set_trig4 && !vl_a_flag_set_trig_seen) begin vl_a_flag_set_trig_seen <= 1; $display("[VL_TRIGGERED] a_flag_set t=%0t", $time); end
`endif
    // ---- a_flag_sticky: assert property (@(posedge clk) disable iff (!rst_n) psel && penable && !pwrite && paddr == 4'hC && $past(psel, 2) && $past(penable, 2)
    wire vl_a_flag_sticky_t0 = (psel && penable && ! pwrite && paddr == 4'hC && (vl_h_psel_2) && (vl_h_penable_2) && ! (vl_h_pwrite_2) && (vl_h_paddr_2) == 4'hC && (vl_h_prdata_2[0]));
    wire vl_a_flag_sticky_t1 = (prdata [ 0 ]);
    wire vl_a_flag_sticky_guard = !(! rst_n) && (vl_age_1 >= 8'd2);
    wire vl_a_flag_sticky_ok = (!(vl_a_flag_sticky_t0) || (vl_a_flag_sticky_t1));
`ifdef FORMAL
    always @(posedge clk) if (vl_a_flag_sticky_guard) a_flag_sticky: assert (vl_a_flag_sticky_ok);
`else
    wire vl_a_flag_sticky_ok4 = (!((vl_a_flag_sticky_t0 === 1'b1)) || ((vl_a_flag_sticky_t1 === 1'b1)));
    always @(posedge clk) if (vl_a_flag_sticky_guard && !vl_a_flag_sticky_ok4) begin vl_fail_count = vl_fail_count + 1; $display("[VL_SVA_FAIL] a_flag_sticky t=%0t", $time); end
`endif
    wire vl_a_flag_sticky_trig = vl_a_flag_sticky_guard && (vl_a_flag_sticky_t0);
`ifdef FORMAL
`ifdef VL_VACUITY
    always @(posedge clk) a_flag_sticky__trigger: cover (vl_a_flag_sticky_trig);
`endif
`else
    wire vl_a_flag_sticky_trig4 = vl_a_flag_sticky_guard && ((vl_a_flag_sticky_t0 === 1'b1));
    reg vl_a_flag_sticky_trig_seen = 0;
    always @(posedge clk) if (vl_a_flag_sticky_trig4 && !vl_a_flag_sticky_trig_seen) begin vl_a_flag_sticky_trig_seen <= 1; $display("[VL_TRIGGERED] a_flag_sticky t=%0t", $time); end
`endif
    // ---- a_flag_clear: assert property (@(posedge clk) disable iff (!rst_n) psel && penable && !pwrite && paddr == 4'hC && $past(psel, 2) && $past(penable, 2) 
    wire vl_a_flag_clear_t0 = (psel && penable && ! pwrite && paddr == 4'hC && (vl_h_psel_2) && (vl_h_penable_2) && (vl_h_pwrite_2) && (vl_h_paddr_2) == 4'hC && (vl_h_pwdata_2[0]) && ! en_w);
    wire vl_a_flag_clear_t1 = (! prdata [ 0 ]);
    wire vl_a_flag_clear_guard = !(! rst_n) && (vl_age_1 >= 8'd2);
    wire vl_a_flag_clear_ok = (!(vl_a_flag_clear_t0) || (vl_a_flag_clear_t1));
`ifdef FORMAL
    always @(posedge clk) if (vl_a_flag_clear_guard) a_flag_clear: assert (vl_a_flag_clear_ok);
`else
    wire vl_a_flag_clear_ok4 = (!((vl_a_flag_clear_t0 === 1'b1)) || ((vl_a_flag_clear_t1 === 1'b1)));
    always @(posedge clk) if (vl_a_flag_clear_guard && !vl_a_flag_clear_ok4) begin vl_fail_count = vl_fail_count + 1; $display("[VL_SVA_FAIL] a_flag_clear t=%0t", $time); end
`endif
    wire vl_a_flag_clear_trig = vl_a_flag_clear_guard && (vl_a_flag_clear_t0);
`ifdef FORMAL
`ifdef VL_VACUITY
    always @(posedge clk) a_flag_clear__trigger: cover (vl_a_flag_clear_trig);
`endif
`else
    wire vl_a_flag_clear_trig4 = vl_a_flag_clear_guard && ((vl_a_flag_clear_t0 === 1'b1));
    reg vl_a_flag_clear_trig_seen = 0;
    always @(posedge clk) if (vl_a_flag_clear_trig4 && !vl_a_flag_clear_trig_seen) begin vl_a_flag_clear_trig_seen <= 1; $display("[VL_TRIGGERED] a_flag_clear t=%0t", $time); end
`endif
    // ---- a_flag_write_zero: assert property (@(posedge clk) disable iff (!rst_n) psel && penable && !pwrite && paddr == 4'hC && $past(psel, 2) && $past(penable
    wire vl_a_flag_write_zero_t0 = (psel && penable && ! pwrite && paddr == 4'hC && (vl_h_psel_2) && (vl_h_penable_2) && (vl_h_pwrite_2) && (vl_h_paddr_2) == 4'hC && ! (vl_h_pwdata_2[0]) && (vl_h_psel_4) && (vl_h_penable_4) && ! (vl_h_pwrite_4) && (vl_h_paddr_4) == 4'hC && ! en_w);
    wire vl_a_flag_write_zero_t1 = (prdata [ 0 ] == (vl_h_prdata_4[0]));
    wire vl_a_flag_write_zero_guard = !(! rst_n) && (vl_age_1 >= 8'd4);
    wire vl_a_flag_write_zero_ok = (!(vl_a_flag_write_zero_t0) || (vl_a_flag_write_zero_t1));
`ifdef FORMAL
    always @(posedge clk) if (vl_a_flag_write_zero_guard) a_flag_write_zero: assert (vl_a_flag_write_zero_ok);
`else
    wire vl_a_flag_write_zero_ok4 = (!((vl_a_flag_write_zero_t0 === 1'b1)) || ((vl_a_flag_write_zero_t1 === 1'b1)));
    always @(posedge clk) if (vl_a_flag_write_zero_guard && !vl_a_flag_write_zero_ok4) begin vl_fail_count = vl_fail_count + 1; $display("[VL_SVA_FAIL] a_flag_write_zero t=%0t", $time); end
`endif
    wire vl_a_flag_write_zero_trig = vl_a_flag_write_zero_guard && (vl_a_flag_write_zero_t0);
`ifdef FORMAL
`ifdef VL_VACUITY
    always @(posedge clk) a_flag_write_zero__trigger: cover (vl_a_flag_write_zero_trig);
`endif
`else
    wire vl_a_flag_write_zero_trig4 = vl_a_flag_write_zero_guard && ((vl_a_flag_write_zero_t0 === 1'b1));
    reg vl_a_flag_write_zero_trig_seen = 0;
    always @(posedge clk) if (vl_a_flag_write_zero_trig4 && !vl_a_flag_write_zero_trig_seen) begin vl_a_flag_write_zero_trig_seen <= 1; $display("[VL_TRIGGERED] a_flag_write_zero t=%0t", $time); end
`endif
    // ---- a_irq_gate: assert property (@(posedge clk) disable iff (!rst_n) irq |-> ie_w);
    wire vl_a_irq_gate_t0 = (irq);
    wire vl_a_irq_gate_t1 = (ie_w);
    wire vl_a_irq_gate_guard = !(! rst_n) && (vl_age_1 >= 8'd0);
    wire vl_a_irq_gate_ok = (!(vl_a_irq_gate_t0) || (vl_a_irq_gate_t1));
`ifdef FORMAL
    always @(posedge clk) if (vl_a_irq_gate_guard) a_irq_gate: assert (vl_a_irq_gate_ok);
`else
    wire vl_a_irq_gate_ok4 = (!((vl_a_irq_gate_t0 === 1'b1)) || ((vl_a_irq_gate_t1 === 1'b1)));
    always @(posedge clk) if (vl_a_irq_gate_guard && !vl_a_irq_gate_ok4) begin vl_fail_count = vl_fail_count + 1; $display("[VL_SVA_FAIL] a_irq_gate t=%0t", $time); end
`endif
    wire vl_a_irq_gate_trig = vl_a_irq_gate_guard && (vl_a_irq_gate_t0);
`ifdef FORMAL
`ifdef VL_VACUITY
    always @(posedge clk) a_irq_gate__trigger: cover (vl_a_irq_gate_trig);
`endif
`else
    wire vl_a_irq_gate_trig4 = vl_a_irq_gate_guard && ((vl_a_irq_gate_t0 === 1'b1));
    reg vl_a_irq_gate_trig_seen = 0;
    always @(posedge clk) if (vl_a_irq_gate_trig4 && !vl_a_irq_gate_trig_seen) begin vl_a_irq_gate_trig_seen <= 1; $display("[VL_TRIGGERED] a_irq_gate t=%0t", $time); end
`endif
    // ---- a_irq_status: assert property (@(posedge clk) disable iff (!rst_n) psel && penable && !pwrite && paddr == 4'hC |-> irq == (prdata[0] && ie_w));
    wire vl_a_irq_status_t0 = (psel && penable && ! pwrite && paddr == 4'hC);
    wire vl_a_irq_status_t1 = (irq == ( prdata [ 0 ] && ie_w ));
    wire vl_a_irq_status_guard = !(! rst_n) && (vl_age_1 >= 8'd0);
    wire vl_a_irq_status_ok = (!(vl_a_irq_status_t0) || (vl_a_irq_status_t1));
`ifdef FORMAL
    always @(posedge clk) if (vl_a_irq_status_guard) a_irq_status: assert (vl_a_irq_status_ok);
`else
    wire vl_a_irq_status_ok4 = (!((vl_a_irq_status_t0 === 1'b1)) || ((vl_a_irq_status_t1 === 1'b1)));
    always @(posedge clk) if (vl_a_irq_status_guard && !vl_a_irq_status_ok4) begin vl_fail_count = vl_fail_count + 1; $display("[VL_SVA_FAIL] a_irq_status t=%0t", $time); end
`endif
    wire vl_a_irq_status_trig = vl_a_irq_status_guard && (vl_a_irq_status_t0);
`ifdef FORMAL
`ifdef VL_VACUITY
    always @(posedge clk) a_irq_status__trigger: cover (vl_a_irq_status_trig);
`endif
`else
    wire vl_a_irq_status_trig4 = vl_a_irq_status_guard && ((vl_a_irq_status_t0 === 1'b1));
    reg vl_a_irq_status_trig_seen = 0;
    always @(posedge clk) if (vl_a_irq_status_trig4 && !vl_a_irq_status_trig_seen) begin vl_a_irq_status_trig_seen <= 1; $display("[VL_TRIGGERED] a_irq_status t=%0t", $time); end
`endif
    // ---- env_penable_after_setup: assume property (@(posedge clk) penable |-> psel && $past(psel) && !$past(penable));
    wire vl_env_penable_after_setup_t0 = (penable);
    wire vl_env_penable_after_setup_t1 = (psel && (vl_h_psel_1) && ! (vl_h_penable_1));
    wire vl_env_penable_after_setup_guard = !(1'b0) && (vl_age_0 >= 8'd1);
    wire vl_env_penable_after_setup_ok = (!(vl_env_penable_after_setup_t0) || (vl_env_penable_after_setup_t1));
`ifdef FORMAL
    always @(posedge clk) if (vl_env_penable_after_setup_guard) env_penable_after_setup: assume (vl_env_penable_after_setup_ok);
`else
    wire vl_env_penable_after_setup_ok4 = (!((vl_env_penable_after_setup_t0 === 1'b1)) || ((vl_env_penable_after_setup_t1 === 1'b1)));
    always @(posedge clk) if (vl_env_penable_after_setup_guard && !vl_env_penable_after_setup_ok4) begin vl_fail_count = vl_fail_count + 1; $display("[VL_ASSUME_FAIL] env_penable_after_setup t=%0t", $time); end
`endif
    wire vl_env_penable_after_setup_trig = vl_env_penable_after_setup_guard && (vl_env_penable_after_setup_t0);
`ifdef FORMAL
`ifdef VL_VACUITY
    always @(posedge clk) env_penable_after_setup__trigger: cover (vl_env_penable_after_setup_trig);
`endif
`else
    wire vl_env_penable_after_setup_trig4 = vl_env_penable_after_setup_guard && ((vl_env_penable_after_setup_t0 === 1'b1));
    reg vl_env_penable_after_setup_trig_seen = 0;
    always @(posedge clk) if (vl_env_penable_after_setup_trig4 && !vl_env_penable_after_setup_trig_seen) begin vl_env_penable_after_setup_trig_seen <= 1; $display("[VL_TRIGGERED] env_penable_after_setup t=%0t", $time); end
`endif
    // ---- env_setup_then_access: assume property (@(posedge clk) psel && !penable |=> !rst_n || (psel && penable));
    wire vl_env_setup_then_access_t0 = (psel && ! penable);
    reg vl_env_setup_then_access_t0_d1 = 1'b0;
    always @(posedge clk) begin
        vl_env_setup_then_access_t0_d1 <= vl_env_setup_then_access_t0;
    end
    wire vl_env_setup_then_access_t1 = (! rst_n || ( psel && penable ));
    wire vl_env_setup_then_access_guard = !(1'b0) && (vl_age_0 >= 8'd1);
    wire vl_env_setup_then_access_ok = (!(vl_env_setup_then_access_t0_d1) || (vl_env_setup_then_access_t1));
`ifdef FORMAL
    always @(posedge clk) if (vl_env_setup_then_access_guard) env_setup_then_access: assume (vl_env_setup_then_access_ok);
`else
    wire vl_env_setup_then_access_ok4 = (!((vl_env_setup_then_access_t0_d1 === 1'b1)) || ((vl_env_setup_then_access_t1 === 1'b1)));
    always @(posedge clk) if (vl_env_setup_then_access_guard && !vl_env_setup_then_access_ok4) begin vl_fail_count = vl_fail_count + 1; $display("[VL_ASSUME_FAIL] env_setup_then_access t=%0t", $time); end
`endif
    wire vl_env_setup_then_access_trig = vl_env_setup_then_access_guard && (vl_env_setup_then_access_t0_d1);
`ifdef FORMAL
`ifdef VL_VACUITY
    always @(posedge clk) env_setup_then_access__trigger: cover (vl_env_setup_then_access_trig);
`endif
`else
    wire vl_env_setup_then_access_trig4 = vl_env_setup_then_access_guard && ((vl_env_setup_then_access_t0_d1 === 1'b1));
    reg vl_env_setup_then_access_trig_seen = 0;
    always @(posedge clk) if (vl_env_setup_then_access_trig4 && !vl_env_setup_then_access_trig_seen) begin vl_env_setup_then_access_trig_seen <= 1; $display("[VL_TRIGGERED] env_setup_then_access t=%0t", $time); end
`endif
    // ---- env_stable_during_transfer: assume property (@(posedge clk) psel && !penable |=> !rst_n || ($stable(paddr) && $stable(pwrite) && $stable(pwdata)));
    wire vl_env_stable_during_transfer_t0 = (psel && ! penable);
    reg vl_env_stable_during_transfer_t0_d1 = 1'b0;
    always @(posedge clk) begin
        vl_env_stable_during_transfer_t0_d1 <= vl_env_stable_during_transfer_t0;
    end
`ifdef FORMAL
    wire vl_env_stable_during_transfer_t1 = (! rst_n || ( (paddr == vl_h_paddr_1) && (pwrite == vl_h_pwrite_1) && (pwdata == vl_h_pwdata_1) ));
`else
    wire vl_env_stable_during_transfer_t1 = (! rst_n || ( (paddr === vl_h_paddr_1) && (pwrite === vl_h_pwrite_1) && (pwdata === vl_h_pwdata_1) ));
`endif
    wire vl_env_stable_during_transfer_guard = !(1'b0) && (vl_age_0 >= 8'd1);
    wire vl_env_stable_during_transfer_ok = (!(vl_env_stable_during_transfer_t0_d1) || (vl_env_stable_during_transfer_t1));
`ifdef FORMAL
    always @(posedge clk) if (vl_env_stable_during_transfer_guard) env_stable_during_transfer: assume (vl_env_stable_during_transfer_ok);
`else
    wire vl_env_stable_during_transfer_ok4 = (!((vl_env_stable_during_transfer_t0_d1 === 1'b1)) || ((vl_env_stable_during_transfer_t1 === 1'b1)));
    always @(posedge clk) if (vl_env_stable_during_transfer_guard && !vl_env_stable_during_transfer_ok4) begin vl_fail_count = vl_fail_count + 1; $display("[VL_ASSUME_FAIL] env_stable_during_transfer t=%0t", $time); end
`endif
    wire vl_env_stable_during_transfer_trig = vl_env_stable_during_transfer_guard && (vl_env_stable_during_transfer_t0_d1);
`ifdef FORMAL
`ifdef VL_VACUITY
    always @(posedge clk) env_stable_during_transfer__trigger: cover (vl_env_stable_during_transfer_trig);
`endif
`else
    wire vl_env_stable_during_transfer_trig4 = vl_env_stable_during_transfer_guard && ((vl_env_stable_during_transfer_t0_d1 === 1'b1));
    reg vl_env_stable_during_transfer_trig_seen = 0;
    always @(posedge clk) if (vl_env_stable_during_transfer_trig4 && !vl_env_stable_during_transfer_trig_seen) begin vl_env_stable_during_transfer_trig_seen <= 1; $display("[VL_TRIGGERED] env_stable_during_transfer t=%0t", $time); end
`endif
    // ---- env_idle_in_reset: assume property (@(posedge clk) !rst_n |-> !psel && !penable);
    wire vl_env_idle_in_reset_t0 = (! rst_n);
    wire vl_env_idle_in_reset_t1 = (! psel && ! penable);
    wire vl_env_idle_in_reset_guard = !(1'b0) && (vl_age_0 >= 8'd0);
    wire vl_env_idle_in_reset_ok = (!(vl_env_idle_in_reset_t0) || (vl_env_idle_in_reset_t1));
`ifdef FORMAL
    always @(posedge clk) if (vl_env_idle_in_reset_guard) env_idle_in_reset: assume (vl_env_idle_in_reset_ok);
`else
    wire vl_env_idle_in_reset_ok4 = (!((vl_env_idle_in_reset_t0 === 1'b1)) || ((vl_env_idle_in_reset_t1 === 1'b1)));
    always @(posedge clk) if (vl_env_idle_in_reset_guard && !vl_env_idle_in_reset_ok4) begin vl_fail_count = vl_fail_count + 1; $display("[VL_ASSUME_FAIL] env_idle_in_reset t=%0t", $time); end
`endif
    wire vl_env_idle_in_reset_trig = vl_env_idle_in_reset_guard && (vl_env_idle_in_reset_t0);
`ifdef FORMAL
`ifdef VL_VACUITY
    always @(posedge clk) env_idle_in_reset__trigger: cover (vl_env_idle_in_reset_trig);
`endif
`else
    wire vl_env_idle_in_reset_trig4 = vl_env_idle_in_reset_guard && ((vl_env_idle_in_reset_t0 === 1'b1));
    reg vl_env_idle_in_reset_trig_seen = 0;
    always @(posedge clk) if (vl_env_idle_in_reset_trig4 && !vl_env_idle_in_reset_trig_seen) begin vl_env_idle_in_reset_trig_seen <= 1; $display("[VL_TRIGGERED] env_idle_in_reset t=%0t", $time); end
`endif
endmodule
