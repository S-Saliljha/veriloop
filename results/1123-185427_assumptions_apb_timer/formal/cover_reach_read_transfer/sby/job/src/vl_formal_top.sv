module vl_formal_top (
    input wire clk,
    input wire rst_n,
    input wire psel,
    input wire penable,
    input wire pwrite,
    input wire [3:0] paddr,
    input wire [7:0] pwdata
);
    wire [7:0] prdata;
    wire pready;
    wire pslverr;
    wire irq;
    apb_timer dut (.clk(clk), .rst_n(rst_n), .psel(psel), .penable(penable), .pwrite(pwrite), .paddr(paddr), .pwdata(pwdata), .prdata(prdata), .pready(pready), .pslverr(pslverr), .irq(irq));
    vl_props u_vl_props (.clk(clk), .rst_n(rst_n), .psel(psel), .penable(penable), .pwrite(pwrite), .paddr(paddr), .pwdata(pwdata), .prdata(prdata), .pready(pready), .pslverr(pslverr), .irq(irq));
    // Start every trace in reset, so the solver only explores reachable behaviour.
    reg vl_init = 1'b1;
    always @(posedge clk) vl_init <= 1'b0;
    always @(*) if (vl_init) assume (!rst_n);
endmodule
