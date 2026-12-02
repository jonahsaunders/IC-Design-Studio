// SPDX-License-Identifier: GPL-3.0-or-later
// Four quadrature correlations over a coherent 16-sample record.
module spectrum_sine(input wire [3:0] phase, output wire signed [7:0] value);
  reg [6:0] magnitude;
  wire [2:0] offset = phase[2:0];
  wire [3:0] index = offset <= 4 ? {1'b0, offset} : 4'd8 - {1'b0, offset};
  always @* begin
    case (index)
      1: magnitude = 49;
      2: magnitude = 90;
      3: magnitude = 117;
      4: magnitude = 127;
      default: magnitude = 0;
    endcase
  end
  assign value = phase[3] ? -$signed({1'b0, magnitude}) : $signed({1'b0, magnitude});
endmodule

module spectrum_bin #(parameter [3:0] BIN = 1) (
    input wire clk, rst_n, sample_en, input wire [3:0] index,
    input wire signed [7:0] sample, output reg [19:0] strength);
  localparam integer ACC_WIDTH = 19;
  wire [3:0] phase = index * BIN;
  wire signed [7:0] cosine, sine;
  spectrum_sine i_ref(phase + 4'd4, cosine);
  spectrum_sine q_ref(phase, sine);
  wire signed [15:0] product_i = sample * cosine;
  wire signed [15:0] product_q = sample * sine;
  reg signed [ACC_WIDTH-1:0] acc_i, acc_q;
  wire signed [ACC_WIDTH-1:0] next_i = acc_i + product_i;
  wire signed [ACC_WIDTH-1:0] next_q = acc_q + product_q;
  wire [ACC_WIDTH-1:0] abs_i = next_i < 0 ? -next_i : next_i;
  wire [ACC_WIDTH-1:0] abs_q = next_q < 0 ? -next_q : next_q;

  always @(posedge clk) begin
    if (!rst_n) begin
      acc_i <= 0;
      acc_q <= 0;
      strength <= 0;
    end else if (sample_en) begin
      if (index == 15) begin
        strength <= {1'b0, abs_i} + {1'b0, abs_q};
        acc_i <= 0;
        acc_q <= 0;
      end else begin
        acc_i <= next_i;
        acc_q <= next_q;
      end
    end
  end
endmodule

module spectrum_analyzer(input wire clk, rst_n, sample_en,
    input wire signed [7:0] sample, output wire [79:0] bin_levels, output reg frame_valid);
  reg [3:0] index;
  always @(posedge clk) begin
    if (!rst_n) begin
      index <= 0;
      frame_valid <= 0;
    end else begin
      frame_valid <= sample_en && index == 15;
      if (sample_en) index <= index + 1'b1;
    end
  end

  genvar b;
  generate for (b = 0; b < 4; b = b + 1) begin: bins_by_frequency
    localparam [3:0] FREQUENCY_BIN = b + 1;
    spectrum_bin #(FREQUENCY_BIN) measure(clk, rst_n, sample_en, index, sample, bin_levels[20*b+:20]);
  end endgenerate
endmodule

module vga_spectrum(input wire clk, rst_n, ena, input wire [7:0] ui_in, uio_in,
    output wire [7:0] uo_out, uio_out, uio_oe);
  reg [11:0] divider;
  reg [8:0] dac;
  reg [5:0] rgb;
  wire [9:0] x, y;
  wire [7:0] keys;
  wire blank_start, frame_end, frame_valid;
  wire [15:0] phase_a, phase_b;
  wire square_a, square_b;
  wire signed [7:0] sine_a, sine_b;
  wire signed [8:0] voice_a = $signed({sine_a[7], sine_a}) >>> 1;
  wire signed [8:0] voice_b = keys[0] ? $signed({sine_b[7], sine_b}) >>> 1 : 9'sd0;
  wire [7:0] pcm;
  wire signed [7:0] sample = {~pcm[7], pcm[6:0]};
  wire [79:0] bin_levels;
  wire sample_en = &divider && ena;
  tune_phase lead(clk, rst_n, sample_en, 1'b0, keys[1] ? 16'd8192 : 16'd4096, phase_a, square_a);
  tune_phase harmony(clk, rst_n, sample_en, 1'b0, 16'd12288, phase_b, square_b);
  spectrum_sine tone_a(phase_a[15:12], sine_a);
  spectrum_sine tone_b(phase_b[15:12], sine_b);
  tune_mixer mix(voice_a, voice_b, pcm);
  spectrum_analyzer analyze(clk, rst_n, sample_en, sample, bin_levels, frame_valid);
  workshop_raster raster(clk, rst_n, ena, ui_in, rgb, dac[8], ena && keys[6], 7'd0, 7'd0,
                         x, y, blank_start, frame_end, keys, uo_out, uio_out, uio_oe);

  always @(posedge clk) begin
    if (!rst_n) begin
      divider <= 0;
      dac <= 0;
    end else if (ena) begin
      divider <= divider + 1'b1;
      dac <= {1'b0, dac[7:0]} + {1'b0, pcm};
    end
  end

  integer bin_index;
  reg [19:0] strength;
  reg [9:0] left;
  reg [10:0] height;
  always @* begin
    rgb = 6'b00_00_01;
    if (x >= 64 && x < 576 && y >= 64 && y <= 384 && y[5:0] == 0)
      rgb = 6'b01_01_10;
    for (bin_index = 0; bin_index < 4; bin_index = bin_index + 1) begin
      strength = bin_levels[20*bin_index+:20];
      left = 10'd80 + 10'd128 * bin_index[9:0];
      height = strength[19:9];
      if (x >= left && x < left + 10'd96 && y >= 64 && y < 384 &&
          {1'b0, 10'd384 - y} <= height)
        rgb = bin_index[0] ? 6'b11_10_01 : 6'b00_11_11;
    end
  end
endmodule
