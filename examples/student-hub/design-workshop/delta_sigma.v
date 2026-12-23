// SPDX-License-Identifier: GPL-3.0-or-later
// Behavioral, clocked analog-loop model in signed voltage units.
// The one-bit DAC feeds back +128 or -128 on the next sample.
module delta_sigma_loop(input wire clk, rst_n, tick, input wire signed [7:0] signal,
    output reg bit_out);
  reg signed [18:0] integrator;
  wire signed [18:0] feedback = bit_out ? 19'sd128 : -19'sd128;
  wire signed [18:0] extended_signal = {{11{signal[7]}}, signal};
  wire signed [18:0] next_state = integrator + extended_signal - feedback;
  always @(posedge clk) begin
    if (!rst_n) begin
      integrator <= 0;
      bit_out <= 0;
    end else if (tick) begin
      integrator <= next_state;
      bit_out <= next_state >= 0;
    end
  end
endmodule

// 32-sample boxcar. 0 to 32 ones map to -128 to +128.
module delta_sigma_decimator(input wire clk, rst_n, tick, bit_in,
    output reg signed [8:0] sample, output reg valid);
  reg [4:0] count, ones;
  wire [5:0] full_count = {1'b0, ones} + {5'd0, bit_in};
  wire signed [9:0] scaled = $signed({1'b0, full_count, 3'b000}) - 10'sd128;
  always @(posedge clk) begin
    if (!rst_n) begin
      count <= 0;
      ones <= 0;
      sample <= 0;
      valid <= 0;
    end else begin
      valid <= 0;
      if (tick) begin
        count <= count + 1'b1;
        if (count == 31) begin
          sample <= scaled[8:0];
          ones <= 0;
          valid <= 1;
        end else ones <= full_count[4:0];
      end
    end
  end
endmodule

module delta_sigma(input wire clk, rst_n, tick, input wire signed [7:0] signal,
    output wire bit_out, output wire signed [8:0] sample, output wire valid);
  delta_sigma_loop loop_filter(clk, rst_n, tick, signal, bit_out);
  delta_sigma_decimator reconstruct(clk, rst_n, tick, bit_out, sample, valid);
endmodule
