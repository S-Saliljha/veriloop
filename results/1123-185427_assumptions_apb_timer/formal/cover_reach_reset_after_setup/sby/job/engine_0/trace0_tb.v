`ifndef VERILATOR
module testbench;
  reg [4095:0] vcdfile;
  reg clock;
`else
module testbench(input clock, output reg genclock);
  initial genclock = 1;
`endif
  reg genclock = 1;
  reg [31:0] cycle = 0;
  reg [0:0] PI_psel;
  reg [0:0] PI_rst_n;
  reg [0:0] PI_penable;
  reg [0:0] PI_pwrite;
  reg [7:0] PI_pwdata;
  wire [0:0] PI_clk = clock;
  reg [3:0] PI_paddr;
  vl_formal_top UUT (
    .psel(PI_psel),
    .rst_n(PI_rst_n),
    .penable(PI_penable),
    .pwrite(PI_pwrite),
    .pwdata(PI_pwdata),
    .clk(PI_clk),
    .paddr(PI_paddr)
  );
`ifndef VERILATOR
  initial begin
    if ($value$plusargs("vcd=%s", vcdfile)) begin
      $dumpfile(vcdfile);
      $dumpvars(0, testbench);
    end
    #5 clock = 0;
    while (genclock) begin
      #5 clock = 0;
      #5 clock = 1;
    end
  end
`endif
  initial begin
`ifndef VERILATOR
    #1;
`endif
    UUT.dut._witness_.anyinit_procdff_178 = 8'b00000010;
    UUT.dut._witness_.anyinit_procdff_183 = 8'b00000010;
    UUT.dut._witness_.anyinit_procdff_188 = 1'b1;
    UUT.dut._witness_.anyinit_procdff_193 = 1'b1;
    UUT.dut._witness_.anyinit_procdff_198 = 1'b1;
    UUT.dut._witness_.anyinit_procdff_203 = 1'b1;
    // UUT.u_vl_props.$auto$async2sync.\cc:107:execute$240  = 1'b0;
    // UUT.u_vl_props.$auto$async2sync.\cc:116:execute$244  = 1'b1;
    UUT.u_vl_props.vl_age_0 = 8'b00000000;
    UUT.u_vl_props.vl_env_stable_during_transfer_t0_d1 = 1'b0;
    UUT.u_vl_props.vl_h_paddr_1 = 4'b0000;
    UUT.u_vl_props.vl_h_penable_1 = 1'b0;
    UUT.u_vl_props.vl_h_psel_1 = 1'b0;
    UUT.u_vl_props.vl_h_pwdata_1 = 8'b00000000;
    UUT.u_vl_props.vl_h_pwrite_1 = 1'b0;
    UUT.u_vl_props.vl_reach_reset_after_setup_t0_d1 = 1'b0;
    UUT.vl_init = 1'b1;

    // state 0
    PI_psel = 1'b0;
    PI_rst_n = 1'b0;
    PI_penable = 1'b0;
    PI_pwrite = 1'b0;
    PI_pwdata = 8'b00000000;
    PI_paddr = 4'b1100;
  end
  always @(posedge clock) begin
    // state 1
    if (cycle == 0) begin
      PI_psel <= 1'b1;
      PI_rst_n <= 1'b1;
      PI_penable <= 1'b0;
      PI_pwrite <= 1'b0;
      PI_pwdata <= 8'b00000111;
      PI_paddr <= 4'b0000;
    end

    // state 2
    if (cycle == 1) begin
      PI_psel <= 1'b0;
      PI_rst_n <= 1'b0;
      PI_penable <= 1'b0;
      PI_pwrite <= 1'b0;
      PI_pwdata <= 8'b00000111;
      PI_paddr <= 4'b0000;
    end

    // state 3
    if (cycle == 2) begin
      PI_psel <= 1'b0;
      PI_rst_n <= 1'b1;
      PI_penable <= 1'b0;
      PI_pwrite <= 1'b0;
      PI_pwdata <= 8'b00000000;
      PI_paddr <= 4'b1100;
    end

    genclock <= cycle < 3;
    cycle <= cycle + 1;
  end
endmodule
