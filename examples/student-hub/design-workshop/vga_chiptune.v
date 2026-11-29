// SPDX-License-Identifier: GPL-3.0-or-later
module tune_phase(input wire clk,rst_n,tick,reset_note,input wire [15:0] increment,
    output reg [15:0] phase,output wire square);
  assign square=phase[15];
  always @(posedge clk) begin
    if(!rst_n||reset_note) phase<=0;
    else if(tick) phase<=phase+increment;
  end
endmodule

module tune_envelope(input wire clk,rst_n,tick,gate,output reg [6:0] level);
  always @(posedge clk) begin
    if(!rst_n) level<=0;
    else if(tick) begin
      if(gate) level<=level>=119 ? 7'd127 : level+7'd8;
      else level<=level<=4 ? 7'd0 : level-7'd4;
    end
  end
endmodule

module tune_mixer(input wire signed [8:0] voice_a,voice_b,
    output wire [7:0] sample);
  wire signed [9:0] sum=$signed({voice_a[8],voice_a})+$signed({voice_b[8],voice_b});
  wire signed [9:0] biased=sum+10'sd128;
  assign sample=biased<0 ? 8'd0 : biased>255 ? 8'd255 : biased[7:0];
endmodule

module tune_sync(input wire clk,rst_n,cue,input wire [1:0] pad,
    output reg [1:0] note,output wire onset);
  reg last;
  assign onset=cue&&!last;
  always @(posedge clk) begin
    if(!rst_n) begin last<=0; note<=0; end
    else begin last<=cue; if(onset) note<=pad; end
  end
endmodule

module vga_chiptune(input wire clk,rst_n,ena,input wire [7:0] ui_in,uio_in,
    output wire [7:0] uo_out,uio_out,uio_oe);
  reg [9:0] divided,env_clock;
  reg [2:0] frame_div;
  reg [8:0] dac;
  reg [5:0] rgb;
  wire [7:0] keys;
  wire [9:0] x,y;
  wire blank_start,frame_end;
  wire [9:0] board_x=x-64,board_y=y-48;
  wire [3:0] tile,score;
  wire won,cue_tone;
  wire [1:0] pad,note;
  wire onset,high_a,high_b;
  wire [15:0] phase_a,phase_b;
  wire [6:0] level;
  wire [7:0] mixed;
  wire signed [8:0] magnitude=$signed({2'b00,level});
  wire signed [8:0] half_magnitude=$signed({3'b000,level[6:1]});
  wire signed [8:0] voice_a=high_a ? magnitude : -magnitude;
  wire signed [8:0] voice_b=high_b ? half_magnitude : -half_magnitude;

  function [15:0] pitch(input [1:0] index);
    case(index)
      0: pitch=16'd357; 1: pitch=16'd450; 2: pitch=16'd535; default: pitch=16'd601;
    endcase
  endfunction

  wire [15:0] fundamental=pitch(note);
  arcade_game garden(clk,rst_n,frame_end&&ena&&frame_div==6,keys,board_x[8:5],board_y[8:5],
                    tile,score,won,cue_tone,pad);
  tune_sync sync_notes(clk,rst_n,cue_tone,pad,note,onset);
  tune_phase lead(clk,rst_n,divided==524,onset,fundamental,phase_a,high_a);
  tune_phase harmony(clk,rst_n,divided==524,onset,fundamental+(fundamental>>1),phase_b,high_b);
  tune_envelope shape(clk,rst_n,divided==524&&env_clock==31,cue_tone,level);
  tune_mixer mix(voice_a,voice_b,mixed);
  workshop_raster raster(clk,rst_n,ena,ui_in,rgb,dac[8],keys[6]&&ena,7'd0,7'd0,
          x,y,blank_start,frame_end,keys,uo_out,uio_out,uio_oe);
  always @(posedge clk) begin
    if(!rst_n) begin divided<=0; env_clock<=0; frame_div<=0; dac<=0; end
    else begin
      if(divided==524) begin divided<=0; env_clock<=env_clock==31 ? 10'd0 : env_clock+1'b1; end
      else divided<=divided+1'b1;
      if(frame_end) frame_div<=frame_div==6 ? 3'd0 : frame_div+1'b1;
      dac<={1'b0,dac[7:0]}+{1'b0,mixed};
    end
  end
  always @* begin
    rgb=won ? 6'd4 : 6'd0;
    if(x>=64&&x<576&&y>=48&&y<432)
      case(tile)
        1: rgb=6'd22; 3: rgb=6'd49; 4: rgb=6'd13;
        5: rgb=6'd60; 6: rgb=6'd55; 8: rgb=6'd56; 11: rgb=6'd10;
        default: rgb=6'd1;
      endcase
    if(x>=64&&x<576&&y>=16&&y<32) rgb=board_x[8:5]<score ? 6'd60 : 6'd22;
  end
endmodule
