// Round-robin arbiter with registered one-hot grant. Reference implementation for spec.md.
module rr_arbiter #(
    parameter int N = 4
) (
    input  logic         clk,
    input  logic         rst_n,
    input  logic [N-1:0] req,
    output logic [N-1:0] grant
);
    localparam int IW = (N > 1) ? $clog2(N) : 1;

    logic [IW-1:0] last;        // index of the most recent grant (R5)
    logic [N-1:0]  next_grant;
    logic [IW-1:0] next_idx;
    logic          found;

    // Search requesters in the order last+1, last+2, ..., last+N (wrapping).
    always_comb begin
        next_grant = '0;
        next_idx   = last;
        found      = 1'b0;
        for (int k = 1; k <= N; k++) begin
            if (!found && req[(last + k) % N]) begin
                next_grant[(last + k) % N] = 1'b1;
                next_idx = IW'((last + k) % N);
                found    = 1'b1;
            end
        end
    end

    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            grant <= '0;
            last  <= IW'(N - 1);   // so that requester 0 is searched first (R1)
        end else begin
            if (|(grant & req)) begin
                grant <= grant;
            end else begin
                grant <= next_grant;
                if (found) last <= next_idx;
            end
        end
    end
endmodule
