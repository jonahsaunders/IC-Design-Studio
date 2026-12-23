// SPDX-License-Identifier: GPL-3.0-or-later
// Shared TinyVGA timing, input synchronization and tile palette.
module arcade_video #(parameter FRAME_DIVIDER=5)(
    input wire clk, rst_n, ena,
    input wire [7:0] ui_in, uio_in,
    output wire [7:0] uo_out, uio_out, uio_oe);
  reg [9:0] px, py;
  reg [3:0] frame_count;
  reg [15:0] audio_counter;
  (* ASYNC_REG = "TRUE" *) reg [7:0] input_meta, input_sync;
  wire [7:0] buttons;
  arcade_controls controls(clk,rst_n,input_sync,buttons);
  wire frame_end = px == 799 && py == 524;
  wire step = frame_end && frame_count == FRAME_DIVIDER-1 && ena;
  wire active = px < 640 && py < 480 && ena;
  wire hsync = !(px >= 656 && px < 752);
  wire vsync = !(py >= 490 && py < 492);
  wire board = px >= 64 && px < 576 && py >= 48 && py < 432;
  wire [9:0] local_x = px-64, local_y = py-48;
  wire [3:0] tx = local_x[8:5], ty = local_y[8:5];
  wire gutter = local_x[4:0] == 0 || local_y[4:0] == 0;
  wire [3:0] tile, score;
  wire won, tone;
  wire game_reset_n = rst_n && !buttons[5];
  arcade_game game(clk,game_reset_n,step,buttons,tx,ty,tile,score,won,tone);

  always @(posedge clk) begin
    if (!rst_n) begin
      px<=0; py<=0; frame_count<=0; input_meta<=0; input_sync<=0; audio_counter<=0;
    end else begin
      input_meta<=ui_in; input_sync<=input_meta;
      audio_counter<=audio_counter+1'b1;
      if (px==799) begin
        px<=0;
        if (py==524) begin
          py<=0;
          frame_count <= frame_count==FRAME_DIVIDER-1 ? 0 : frame_count+1'b1;
        end else py<=py+1'b1;
      end else px<=px+1'b1;
    end
  end

  function [5:0] palette(input [3:0] index);
    begin
      case (index)
        0: palette=6'b00_00_01; // navy
        1: palette=6'b01_01_10; // slate
        2: palette=6'b00_11_11; // cyan
        3: palette=6'b11_00_01; // red
        4: palette=6'b00_11_01; // green
        5: palette=6'b11_11_00; // yellow
        6: palette=6'b11_01_11; // magenta
        7: palette=6'b00_01_11; // blue
        8: palette=6'b11_10_00; // amber
        9: palette=6'b10_10_10; // gray
        10: palette=6'b11_11_11; // white
        11: palette=6'b00_10_10; // teal
        12: palette=6'b01_00_10; // violet
        13: palette=6'b10_11_10; // mint
        14: palette=6'b10_01_01; // rust
        default: palette=0;
      endcase
    end
  endfunction

  reg [5:0] rgb;
  always @* begin
    rgb=0;
    if (active) begin
      if (board) rgb=gutter ? palette(15) : palette(tile);
      else if (py>=16 && py<32 && px>=64 && px<576)
        rgb=local_x[8:5]<score ? palette(5) : palette(1);
      else if (won && px>=40 && px<600 && py>=36 && py<444) rgb=palette(4);
      else rgb=palette(15);
    end
  end
  assign uo_out={hsync,rgb[0],rgb[2],rgb[4],vsync,rgb[1],rgb[3],rgb[5]};
  assign uio_out={tone && audio_counter[14],7'd0};
  assign uio_oe={tone,7'd0};
endmodule

// A complete serial frame selects PMOD input. In the absence of recurring
// frames, the board returns to the Playground's direct input toggles.
module arcade_controls(input wire clk,rst_n,input wire [7:0] pins,output wire [7:0] keys);
  reg previous_clock,previous_latch;
  reg [23:0] shifted,received;
  reg [4:0] count;
  reg serial_mode;
  reg [19:0] idle;
  wire capture=pins[4]&&!previous_latch;
  wire shift=pins[5]&&!previous_clock;
  wire [11:0] first=received[11:0]==12'hfff ? 12'd0 : received[11:0];
  wire [11:0] second=received[23:12]==12'hfff ? 12'd0 : received[23:12];
  assign keys=serial_mode ?
      {first[0]|second[6],first[1]|second[7],first[8]|second[8],first[3]|second[3],
       first[6],first[7],first[4],first[5]} : pins;
  always @(posedge clk) begin
    if(!rst_n) begin
      previous_clock<=0; previous_latch<=0; shifted<=24'hffffff; received<=24'hffffff;
      count<=0; serial_mode<=0; idle<=0;
    end else begin
      previous_clock<=pins[5]; previous_latch<=pins[4];
      if(capture) begin
        count<=0; shifted<=24'hffffff;
        if(count==12 || count==24) begin received<=shifted; serial_mode<=1; idle<=0; end
      end else if(shift && count<25) begin
        count<=count+1'b1; shifted<={shifted[22:0],pins[6]};
      end
      if(serial_mode && !(capture&&(count==12||count==24))) begin
        if(idle==20'd800000) serial_mode<=0;
        else idle<=idle+1'b1;
      end
    end
  end
endmodule
