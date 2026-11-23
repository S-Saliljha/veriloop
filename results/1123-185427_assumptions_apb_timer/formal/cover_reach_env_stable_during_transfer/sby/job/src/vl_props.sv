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
    reg [3:0] vl_h_paddr_1 = 0;
    always @(posedge clk) begin
        vl_h_paddr_1 <= paddr;
    end
    reg vl_h_penable_1 = 0;
    always @(posedge clk) begin
        vl_h_penable_1 <= penable;
    end
    reg vl_h_psel_1 = 0;
    always @(posedge clk) begin
        vl_h_psel_1 <= psel;
    end
    reg [7:0] vl_h_pwdata_1 = 0;
    always @(posedge clk) begin
        vl_h_pwdata_1 <= pwdata;
    end
    reg vl_h_pwrite_1 = 0;
    always @(posedge clk) begin
        vl_h_pwrite_1 <= pwrite;
    end
    // vl_age_0 = consecutive earlier edges at which (1'b0) was false
    reg [7:0] vl_age_0 = 0;
    always @(posedge clk) begin
        if (1'b0) vl_age_0 <= 0;
        else if (vl_age_0 != 8'd255) vl_age_0 <= vl_age_0 + 1'b1;
    end
`ifndef FORMAL
    integer vl_fail_count = 0;
`endif
    // ---- reach_env_stable_during_transfer: cover property (@(posedge clk) disable iff (1'b0) (psel && ! penable) ##1 (! rst_n || ( $stable ( paddr ) && $stable
    wire vl_reach_env_stable_during_transfer_t0 = (( psel && ! penable ));
    reg vl_reach_env_stable_during_transfer_t0_d1 = 1'b0;
    always @(posedge clk) begin
        vl_reach_env_stable_during_transfer_t0_d1 <= vl_reach_env_stable_during_transfer_t0;
    end
`ifdef FORMAL
    wire vl_reach_env_stable_during_transfer_t1 = (( ! rst_n || ( (paddr == vl_h_paddr_1) && (pwrite == vl_h_pwrite_1) && (pwdata == vl_h_pwdata_1) ) ));
`else
    wire vl_reach_env_stable_during_transfer_t1 = (( ! rst_n || ( (paddr === vl_h_paddr_1) && (pwrite === vl_h_pwrite_1) && (pwdata === vl_h_pwdata_1) ) ));
`endif
    wire vl_reach_env_stable_during_transfer_guard = !(1'b0) && (vl_age_0 >= 8'd1);
    wire vl_reach_env_stable_during_transfer_hit = vl_reach_env_stable_during_transfer_guard && (vl_reach_env_stable_during_transfer_t0_d1 && vl_reach_env_stable_during_transfer_t1);
`ifdef FORMAL
    always @(posedge clk) reach_env_stable_during_transfer: cover (vl_reach_env_stable_during_transfer_hit);
`else
    wire vl_reach_env_stable_during_transfer_hit4 = vl_reach_env_stable_during_transfer_guard && ((vl_reach_env_stable_during_transfer_t0_d1 === 1'b1) && (vl_reach_env_stable_during_transfer_t1 === 1'b1));
    reg vl_reach_env_stable_during_transfer_seen = 0;
    always @(posedge clk) if (vl_reach_env_stable_during_transfer_hit4 && !vl_reach_env_stable_during_transfer_seen) begin vl_reach_env_stable_during_transfer_seen <= 1; $display("[VL_COVER_HIT] reach_env_stable_during_transfer t=%0t", $time); end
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
