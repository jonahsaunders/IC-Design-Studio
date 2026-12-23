// SPDX-License-Identifier: GPL-3.0-or-later
// Set the order bin with left/right. Action mixes two parts at the center station.
module arcade_game(input wire clk,rst_n,step,input wire [7:0] buttons,
    input wire [3:0] tx,ty,output reg [3:0] tile,score,
    output wire won,tone);
  reg [15:0] belt,next_belt;
  reg [3:0] seed;
  reg [1:0] bin_select;
  reg [7:0] previous,spawned,shipped,combined;
  reg [1:0] selected;
  reg ship,merge,spawn;
  wire [1:0] kind=seed[1:0]==0 ? 2'd1 : seed[1:0];
  wire jam=belt[15:14]!=0&&belt[15:14]!=selected;
  wire mix=buttons[4]&&!previous[4];
  wire [2:0] render_slot=(tx[3:1]);
  wire [1:0] shown=belt[render_slot*2+:2];
  assign won=score>=6;
  assign tone=1'b0;

  always @* begin
    selected=bin_select;
    if(buttons[0]&&!previous[0]) selected=bin_select==1 ? 2'd3 : bin_select-1'b1;
    else if(buttons[1]&&!previous[1]) selected=bin_select==3 ? 2'd1 : bin_select+1'b1;
  end

  always @* begin
    next_belt=belt; merge=0; ship=0; spawn=0;
    if(!jam) begin
      ship=belt[15:14]!=0;
      next_belt={belt[13:0],2'b00};
      if(mix && belt[5:4]!=0 && belt[7:6]!=0) begin
        next_belt[9:8]=belt[5:4]|belt[7:6];
        next_belt[7:6]=0; merge=1;
      end
      next_belt[1:0]=kind; spawn=1;
    end
  end

  always @(posedge clk) begin
    if(!rst_n) begin
      belt<=0; seed<=4'b0001; previous<=0; bin_select<=1;
      score<=0; spawned<=0; shipped<=0; combined<=0;
    end else if(step && !won) begin
      previous<=buttons; bin_select<=selected;
      belt<=next_belt;
      if(spawn) begin spawned<=spawned+1'b1; seed<={seed[2:0],seed[3]^seed[2]}; end
      if(ship) begin shipped<=shipped+1'b1; score<=score+1'b1; end
      if(merge) combined<=combined+1'b1;
    end
  end

  function [3:0] part(input [1:0] color);
    case(color)
      1: part=3; 2: part=2; 3: part=6; default: part=1;
    endcase
  endfunction

  always @* begin
    tile=0;
    if(ty==5) tile=part(shown);
    if(ty==4 && (tx==6||tx==7)) tile=8;
    if(ty==2 && tx>=12) tile=part(selected);
    if(ty==6 && tx>=14) tile=jam ? 3 : 4;
  end
endmodule
