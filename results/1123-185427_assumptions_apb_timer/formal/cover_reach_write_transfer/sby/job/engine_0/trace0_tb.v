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
  reg [3:0] PI_paddr;
  reg [0:0] PI_penable;
  reg [0:0] PI_psel;
  reg [7:0] PI_pwdata;
  reg [0:0] PI_rst_n;
  reg [0:0] PI_pwrite;
  wire [0:0] PI_clk = clock;
  vl_formal_top UUT (
    .paddr(PI_paddr),
    .penable(PI_penable),
    .psel(PI_psel),
    .pwdata(PI_pwdata),
    .rst_n(PI_rst_n),
    .pwrite(PI_pwrite),
    .clk(PI_clk)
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
    UUT.dut._witness_.anyinit_procdff_179 = 8'b00000001;
    UUT.dut._witness_.anyinit_procdff_184 = 8'b00000001;
    UUT.dut._witness_.anyinit_procdff_189 = 1'b1;
    UUT.dut._witness_.anyinit_procdff_194 = 1'b1;
    UUT.dut._witness_.anyinit_procdff_199 = 1'b1;
    UUT.dut._witness_.anyinit_procdff_204 = 1'b1;
    // UUT.u_vl_props.$auto$async2sync.\cc:107:execute$241  = 1'b0;
    // UUT.u_vl_props.$auto$async2sync.\cc:116:execute$245  = 1'b1;
    UUT.u_vl_props.vl_age_0 = 8'b00000000;
    UUT.u_vl_props.vl_env_stable_during_transfer_t0_d1 = 1'b0;
    UUT.u_vl_props.vl_h_paddr_1 = 4'b0000;
    UUT.u_vl_props.vl_h_penable_1 = 1'b0;
    UUT.u_vl_props.vl_h_psel_1 = 1'b0;
    UUT.u_vl_props.vl_h_pwdata_1 = 8'b00000000;
    UUT.u_vl_props.vl_h_pwrite_1 = 1'b0;
    UUT.u_vl_props.vl_reach_write_transfer_t0_d1 = 1'b0;
    UUT.vl_init = 1'b1;

    // state 0
    PI_paddr = 4'b1100;
    PI_penable = 1'b0;
    PI_psel = 1'b0;
    PI_pwdata = 8'b00000000;
    PI_rst_n = 1'b0;
    PI_pwrite = 1'b0;
  end
  always @(posedge clock) begin
    // state 1
    if (cycle == 0) begin
      PI_paddr <= 4'b0100;
      PI_penable <= 1'b0;
      PI_psel <= 1'b1;
      PI_pwdata <= 8'b00000111;
      PI_rst_n <= 1'b1;
      PI_pwrite <= 1'b1;
    end

    // state 2
    if (cycle == 1) begin
      PI_paddr <= 4'b0100;
      PI_penable <= 1'b1;
      PI_psel <= 1'b1;
      PI_pwdata <= 8'b00000111;
      PI_rst_n <= 1'b1;
      PI_pwrite <= 1'b1;
    end

    // state 3
    if (cycle == 2) begin
      PI_paddr <= 4'b0100;
      PI_penable <= 1'b0;
      PI_psel <= 1'b0;
      PI_pwdata <= 8'b00000000;
      PI_rst_n <= 1'b1;
      PI_pwrite <= 1'b0;
    end

    genclock <= cycle < 3;
    cycle <= cycle + 1;
  end
endmodule
