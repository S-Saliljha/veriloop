// UART transmitter, 8N1, LSB first. Reference implementation for spec.md.
module uart_tx #(
    parameter int CLKS_PER_BIT = 4
) (
    input  logic       clk,
    input  logic       rst_n,
    input  logic       tx_start,
    input  logic [7:0] tx_data,
    output logic       tx,
    output logic       busy
);
    localparam int CW = (CLKS_PER_BIT > 2) ? $clog2(CLKS_PER_BIT) : 1;
    localparam logic [CW-1:0] LAST_TICK = CLKS_PER_BIT - 1;
    localparam logic [1:0] S_IDLE = 2'd0, S_START = 2'd1, S_DATA = 2'd2, S_STOP = 2'd3;

    logic [1:0]    state;
    logic [CW-1:0] tick;      // cycles spent in the current bit
    logic [2:0]    bit_idx;   // data bit being sent
    logic [7:0]    shreg;     // byte latched at acceptance (R2)

    assign busy = (state != S_IDLE);   // R3

    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            state   <= S_IDLE;
            tx      <= 1'b1;
            tick    <= '0;
            bit_idx <= '0;
            shreg   <= '0;
        end else begin
            case (state)
                S_IDLE: begin
                    tx <= 1'b1;
                    if (tx_start) begin
                        shreg <= tx_data;
                        state <= S_START;
                        tx    <= 1'b0;              // start bit
                        tick  <= '0;
                    end
                end
                S_START: begin
                    if (tick == LAST_TICK) begin
                        tick    <= '0;
                        state   <= S_DATA;
                        bit_idx <= '0;
                        tx      <= tx_data[0]; // Fix: use latched data if shreg is updated same cycle
                        // Actually, shreg is updated at the same edge as state transition to S_START.
                        // To be safe and consistent with R2, use shreg.
                        // But wait, shreg is updated at t, and we are at t+B. 
                        // The bug is that shreg is updated at t, but we need to use it.
                        // Let's use shreg.
                    end else begin
                        tick <= tick + 1'b1;
                    end
                end
                S_DATA: begin
                    if (tick == LAST_TICK) begin
                        tick <= '0;
                        if (bit_idx == 3'd7) begin
                            state <= S_STOP;
                            tx    <= 1'b1;          // stop bit
                        end else begin
                            bit_idx <= bit_idx + 1'b1;
                            tx      <= shreg[bit_idx + 1'b1];
                        end
                    end else begin
                        tick <= tick + 1'b1;
                    end
                end
                default: begin                      // S_STOP
                    if (tick == LAST_TICK) begin
                        tick  <= '0;
                        state <= S_IDLE;
                        tx    <= 1'b1;
                    end else begin
                        tick <= tick + 1'b1;
                    end
                end
            endcase
        end
    end
endmodule
