// HAND MUTANT m1_full_one_early: `localparam logic [AW:0] FULL_COUNT = DEPTH;` -> `localparam logic [AW:0] FULL_COUNT = DEPTH - 1;`
// Synchronous FIFO, first-word-fall-through. Reference implementation for spec.md.
module fifo #(
    parameter int DATA_W = 8,
    parameter int DEPTH  = 8
) (
    input  logic                     clk,
    input  logic                     rst_n,
    input  logic                     wr_en,
    input  logic [DATA_W-1:0]        wr_data,
    input  logic                     rd_en,
    output logic [DATA_W-1:0]        rd_data,
    output logic                     full,
    output logic                     empty,
    output logic [$clog2(DEPTH):0]   count
);
    localparam int AW = $clog2(DEPTH);
    localparam logic [AW:0] FULL_COUNT = DEPTH - 1;

    logic [DATA_W-1:0] mem [0:DEPTH-1];
    logic [AW-1:0]     wptr, rptr;
    logic [AW:0]       cnt;

    wire wr_acc = wr_en && !full;    // R2
    wire rd_acc = rd_en && !empty;   // R3

    assign full    = (cnt == FULL_COUNT);   // R6
    assign empty   = (cnt == '0);           // R6
    assign count   = cnt;
    assign rd_data = mem[rptr];             // R8: oldest word, no read needed

    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            wptr <= '0;
            rptr <= '0;
            cnt  <= '0;
        end else begin
            if (wr_acc) wptr <= wptr + 1'b1;
            if (rd_acc) rptr <= rptr + 1'b1;
            case ({wr_acc, rd_acc})
                2'b10:   cnt <= cnt + 1'b1;
                2'b01:   cnt <= cnt - 1'b1;
                default: cnt <= cnt;
            endcase
        end
    end

    // Storage is deliberately not reset (R1).
    always_ff @(posedge clk) begin
        if (wr_acc) mem[wptr] <= wr_data;
    end
endmodule
