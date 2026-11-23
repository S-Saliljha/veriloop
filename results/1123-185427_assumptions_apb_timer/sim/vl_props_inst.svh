    vl_props u_vl_props (
        .clk(dut.clk),
        .rst_n(dut.rst_n),
        .psel(dut.psel),
        .penable(dut.penable),
        .pwrite(dut.pwrite),
        .paddr(dut.paddr),
        .pwdata(dut.pwdata),
        .prdata(dut.prdata),
        .pready(dut.pready),
        .pslverr(dut.pslverr),
        .irq(dut.irq)
    );
