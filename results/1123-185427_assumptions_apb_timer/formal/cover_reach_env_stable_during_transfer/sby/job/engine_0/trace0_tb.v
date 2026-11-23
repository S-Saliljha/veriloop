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
  reg [0:0] PI_rst_n;
  reg [0:0] PI_pwrite;
  reg [3:0] PI_paddr;
  wire [0:0] PI_clk = clock;
  reg [7:0] PI_pwdata;
  reg [0:0] PI_psel;
  reg [0:0] PI_penable;
  vl_formal_top UUT (
    .rst_n(PI_rst_n),
    .pwrite(PI_pwrite),
    .paddr(PI_paddr),
    .clk(PI_clk),
    .pwdata(PI_pwdata),
    .psel(PI_psel),
    .penable(PI_penable)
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
    UUT.dut._witness_.anyinit_procdff_183 = 8'b00000001;
    UUT.dut._witness_.anyinit_procdff_188 = 8'b00000001;
    UUT.dut._witness_.anyinit_procdff_193 = 1'b1;
    UUT.dut._witness_.anyinit_procdff_198 = 1'b1;
    UUT.dut._witness_.anyinit_procdff_203 = 1'b1;
    UUT.dut._witness_.anyinit_procdff_208 = 1'b1;
    // UUT.u_vl_props.$auto$async2sync.\cc:107:execute$245  = 1'b0;
    // UUT.u_vl_props.$auto$async2sync.\cc:116:execute$249  = 1'b1;
    UUT.u_vl_props.vl_age_0 = 8'b00000000;
    UUT.u_vl_props.vl_env_setup_then_access_t0_d1 = 1'b0;
    UUT.u_vl_props.vl_h_paddr_1 = 4'b0000;
    UUT.u_vl_props.vl_h_penable_1 = 1'b0;
    UUT.u_vl_props.vl_h_psel_1 = 1'b0;
    UUT.u_vl_props.vl_h_pwdata_1 = 8'b00000000;
    UUT.u_vl_props.vl_h_pwrite_1 = 1'b0;
    UUT.vl_init = 1'b1;

    // state 0
    PI_rst_n = 1'b0;
    PI_pwrite = 1'b0;
    PI_paddr = 4'b1100;
    PI_pwdata = 8'b00000000;
    PI_psel = 1'b0;
    PI_penable = 1'b0;
  end
  always @(posedge clock) begin
    // state 1
    if (cycle == 0) begin
      PI_rst_n <= 1'b1;
      PI_pwrite <= 1'b1;
      PI_paddr <= 4'b0100;
      PI_pwdata <= 8'b00000111;
      PI_psel <= 1'b1;
      PI_penable <= 1'b0;
    end

    // state 2
    if (cycle == 1) begin
      PI_rst_n <= 1'b1;
      PI_pwrite <= 1'b1;
      PI_paddr <= 4'b0100;
      PI_pwdata <= 8'b00000111;
      PI_psel <= 1'b1;
      PI_penable <= 1'b1;
    end

    // state 3
    if (cycle == 2) begin
      PI_rst_n <= 1'b1;
      PI_pwrite <= 1'b0;
      PI_paddr <= 4'b0100;
      PI_pwdata <= 8'b00000000;
      PI_psel <= 1'b0;
      PI_penable <= 1'b0;
    end

    genclock <= cycle < 3;
    cycle <= cycle + 1;
  end
endmodule
