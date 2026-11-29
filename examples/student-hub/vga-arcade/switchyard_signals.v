// SPDX-License-Identifier: GPL-3.0-or-later
// Route the red train to the upper station and the blue train to the lower station.
module arcade_game(input wire clk,rst_n,step,input wire [7:0] buttons,
    input wire [3:0] tx,ty, output reg [3:0] tile,score,
    output wire won,tone);
  reg [3:0] red_x,blue_x;
  reg red_upper, blue_upper, choose_upper;
  wire requested_upper=buttons[0]&&!buttons[1] ? 1'b1 :
                       buttons[1]&&!buttons[0] ? 1'b0 : choose_upper;
  wire occupied=red_x==7 || blue_x==7;
  wire red_go=red_x==6 && !occupied;
  wire blue_go=blue_x==6 && !occupied && !red_go;
  wire red_point=red_x==14 && red_upper;
  wire blue_point=blue_x==14 && !blue_upper;
  wire [4:0] points={1'b0,score}+red_point+blue_point;
  wire [3:0] red_y=red_x==7 ? 4'd5 : (red_x<7 || red_upper ? 4'd3 : 4'd8);
  wire [3:0] blue_y=blue_x==7 ? 4'd5 : (blue_x<7 || !blue_upper ? 4'd8 : 4'd3);
  assign won=score>=4;
  assign tone=1'b0;

  always @(posedge clk) begin
    if(!rst_n) begin red_x<=1; blue_x<=1; red_upper<=1; blue_upper<=0; choose_upper<=1; score<=0; end
    else if(step && !won) begin
      choose_upper<=requested_upper;
      if(red_x==14) red_x<=1;
      else if(red_x!=6 || red_go) red_x<=red_x+1'b1;
      if(blue_x==14) blue_x<=1;
      else if(blue_x!=6 || blue_go) blue_x<=blue_x+1'b1;
      if(red_go) red_upper<=requested_upper;
      if(blue_go) blue_upper<=requested_upper;
      if(red_point || blue_point) score <= points>=4 ? 4'd4 : points[3:0];
    end
  end

  always @* begin
    tile=0;
    if((ty==3 || ty==8) && tx>0 && tx<15) tile=1;
    if(tx==7 && ty>=3 && ty<=8) tile=9;
    if(tx==7 && ty==5) tile=choose_upper ? 5 : 11;
    if(tx==14 && ty==3) tile=8;
    if(tx==14 && ty==8) tile=11;
    if(tx==red_x && ty==red_y) tile=3;
    if(tx==blue_x && ty==blue_y) tile=2;
  end
endmodule
