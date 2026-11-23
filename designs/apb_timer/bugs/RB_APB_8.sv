// APB timer: 8-bit down counter with an APB slave interface. Reference implementation for spec.md.
module apb_timer (
    input  logic       clk,
    input  logic       rst_n,
    input  logic       psel,
    input  logic       penable,
    input  logic       pwrite,
    input  logic [3:0] paddr,
    input  logic [7:0] pwdata,
    output logic [7:0] prdata,
    output logic       pready,
    output logic       pslverr,
    output logic       irq
);
    logic [7:0] load_q;       // LOAD register (R5)
    logic [7:0] cnt;          // current count
    logic       enable;       // CTRL[0]
    logic       auto_reload;  // CTRL[1]
    logic       irq_enable;   // CTRL[2]
    logic       flag;         // STATUS[0]

    wire xfer   = psel && penable;                 // a transfer happens at this edge
    wire wr     = xfer && pwrite;
    wire rd     = xfer && !pwrite;
    wire mapped = (paddr == 4'h0) || (paddr == 4'h4) || (paddr == 4'h8) || (paddr == 4'hC);
    wire expire = enable && (cnt == 8'd0);         // R7

    assign pready  = 1'b1;                         // R2
    assign pslverr = rst_n && xfer && !mapped;     // R4 (and R1: 0 in reset)
    assign irq     = flag && irq_enable;           // R8

    always_comb begin                              // R3
        prdata = 8'h00;
        if (rd) begin
            case (paddr)
                4'h0:    prdata = load_q;
                4'h4:    prdata = {5'b00000, irq_enable, auto_reload, enable};
                4'h8:    prdata = cnt;
                4'hC:    prdata = {7'b0000000, flag};
                default: prdata = 8'h00;
            endcase
        end
    end

    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            load_q      <= 8'h00;
            cnt         <= 8'h00;
            enable      <= 1'b0;
            auto_reload <= 1'b0;
            irq_enable  <= 1'b0;
            flag        <= 1'b0;
        end else begin
            // count (R5 load, R6 counting, R7 reload)
            if (wr && paddr == 4'h0) begin
                load_q <= pwdata;
                cnt    <= pwdata;
            end else if (enable) begin
                if (cnt != 8'd0) begin
                    cnt <= cnt - 8'd1;
                end else if (auto_reload) begin
                    cnt <= load_q;
                end
            end
            // CTRL (R5), with one-shot stop (R7)
            if (expire && !auto_reload) begin
                enable <= 1'b0;
                auto_reload <= wr && paddr == 4'h4 ? pwdata[1] : auto_reload;
                irq_enable  <= wr && paddr == 4'h4 ? pwdata[2] : irq_enable;
            end else if (wr && paddr == 4'h4) begin
                enable      <= pwdata[0];
                auto_reload <= pwdata[1];
                irq_enable  <= pwdata[2];
            end
            // STATUS flag: set wins over a write-1-to-clear (R7, R8)
            if (expire) begin
                flag <= 1'b1;
            end else if (wr && paddr == 4'hC && pwdata[0]) begin
                flag <= 1'b0;
            end
        end
    end
endmodule
