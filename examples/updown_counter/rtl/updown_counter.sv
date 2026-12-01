// Up/down counter: the worked example of docs/ADDING_A_DESIGN.md. Reference implementation for spec.md.
module updown_counter (
    input  logic       clk,
    input  logic       rst_n,
    input  logic       en,
    input  logic       up,
    input  logic       load,
    input  logic [7:0] load_val,
    output logic [7:0] count,
    output logic       wrap
);
    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin                                  // R1
            count <= 8'h00;
            wrap  <= 1'b0;
        end else if (load) begin                           // R2: load wins over counting
            count <= load_val;
            wrap  <= 1'b0;
        end else if (en) begin                             // R3, R5
            if (up) begin
                count <= count + 8'd1;
                wrap  <= (count == 8'hFF);
            end else begin
                count <= count - 8'd1;
                wrap  <= (count == 8'h00);
            end
        end else begin                                     // R4
            wrap <= 1'b0;
        end
    end
endmodule
