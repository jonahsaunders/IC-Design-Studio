// SPDX-License-Identifier: GPL-3.0-or-later
// The sample is an unsigned voltage code. The two thresholds model hysteresis.
module button_schmitt(input wire clk, rst_n, tick, input wire [7:0] sample,
    output reg level);
  localparam [7:0] RISE = 160, FALL = 90;
  always @(posedge clk) begin
    if (!rst_n) level <= 0;
    else if (tick) begin
      if (!level && sample >= RISE) level <= 1;
      else if (level && sample <= FALL) level <= 0;
    end
  end
endmodule

module button_debounce(input wire clk, rst_n, tick, raw_level,
    output reg stable, pressed);
  localparam [2:0] LAST_SAMPLE = 3;
  reg [2:0] count;
  always @(posedge clk) begin
    if (!rst_n) begin
      count <= 0;
      stable <= 0;
      pressed <= 0;
    end else begin
      pressed <= 0;
      if (tick) begin
        if (raw_level == stable) count <= 0;
        else if (count == LAST_SAMPLE) begin
          stable <= raw_level;
          pressed <= raw_level;
          count <= 0;
        end else count <= count + 1'b1;
      end
    end
  end
endmodule

module vga_button(input wire clk, rst_n, ena, input wire [7:0] ui_in, uio_in,
    output wire [7:0] uo_out, uio_out, uio_oe);
  wire [9:0] x, y;
  wire [7:0] keys;
  wire blank_start, frame_end, raw_level, stable, pressed;
  reg [2:0] bounce_step;
  reg target;
  reg [7:0] voltage;
  reg [3:0] rover;
  reg [5:0] rgb;
  wire tick = ena && frame_end;
  wire [3:0] tile = x[8:5];
  workshop_raster raster(clk, rst_n, ena, ui_in, rgb, 1'b0, 1'b0, 7'd0, 7'd0,
                         x, y, blank_start, frame_end, keys, uo_out, uio_out, uio_oe);
  button_schmitt front_end(clk, rst_n, tick, voltage, raw_level);
  button_debounce clean(clk, rst_n, tick, raw_level, stable, pressed);

  always @(posedge clk) begin
    if (!rst_n) begin
      rover <= 0;
      bounce_step <= 7;
      target <= 0;
      voltage <= 0;
    end else begin
      if (pressed) rover <= rover + 1'b1;
      if (tick) begin
        if (bounce_step == 7 && keys[0] != target) begin
          target <= keys[0];
          bounce_step <= 0;
        end else if (bounce_step != 7) begin
          bounce_step <= bounce_step + 1'b1;
          voltage <= target == bounce_step[0] ? 8'd12 : 8'd226;
        end else voltage <= target ? 8'd226 : 8'd12;
      end
    end
  end

  always @* begin
    rgb = 6'b00_00_01;
    if (x < 512 && y >= 224 && y < 256)
      rgb = tile == rover ? 6'b00_11_11 : x[4:0] == 0 ? 6'b01_01_10 : 6'b00_00_10;
    if (x < 128 && y >= 144 && y < 168 && raw_level) rgb = 6'b11_01_00;
    if (x < 128 && y >= 176 && y < 200 && stable) rgb = 6'b01_11_00;
  end
endmodule
