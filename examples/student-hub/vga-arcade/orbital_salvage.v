// SPDX-License-Identifier: GPL-3.0-or-later
// Trim the tug's velocity, latch cargo with Action, and tow it to the green base.
module arcade_game(input wire clk,rst_n,step,input wire [7:0] buttons,
    input wire [3:0] tx,ty,output reg [3:0] tile,score,
    output wire won,tone);
  reg [6:0] xpos,ypos,cargo_x,cargo_y;
  reg signed [4:0] vx,vy,cargo_v;
  reg attached;
  reg [7:0] previous;
  reg signed [4:0] next_vx,next_vy;
  reg [6:0] next_x,next_y;
  wire signed [8:0] dx=$signed({2'b00,xpos})-$signed({2'b00,cargo_x});
  wire signed [8:0] dy=$signed({2'b00,ypos})-$signed({2'b00,cargo_y});
  wire signed [5:0] dvx=$signed({vx[4],vx})-$signed({cargo_v[4],cargo_v});
  wire matching=dx>=-4 && dx<=4 && dy>=-4 && dy<=4 &&
                 dvx>=-1 && dvx<=1 && vy>=-1 && vy<=1;
  wire action=buttons[4]&&!previous[4];
  assign won=score>=3;
  assign tone=1'b0;

  function signed [4:0] accelerate(input signed [4:0] velocity,input plus,minus);
    begin
      accelerate=velocity;
      if(plus&&!minus&&velocity<4) accelerate=velocity+1;
      if(minus&&!plus&&velocity>-4) accelerate=velocity-1;
    end
  endfunction

  function [6:0] position(input [6:0] current,input signed [4:0] speed,input [6:0] maximum);
    reg signed [8:0] candidate;
    begin
      candidate=$signed({2'b00,current})+$signed({{4{speed[4]}},speed});
      if(candidate<8) position=8;
      else if(candidate>$signed({2'b00,maximum})) position=maximum;
      else position=candidate[6:0];
    end
  endfunction

  always @* begin
    next_vx=accelerate(vx,buttons[1],buttons[0]);
    next_vy=accelerate(vy,buttons[3],buttons[2]);
    next_x=position(xpos,next_vx,119);
    next_y=position(ypos,next_vy,87);
  end

  always @(posedge clk) begin
    if(!rst_n) begin
      xpos<=16; ypos<=16; vx<=0; vy<=0; cargo_x<=80; cargo_y<=48;
      cargo_v<=2; previous<=0; attached<=0; score<=0;
    end else if(step && !won) begin
      previous<=buttons;
      xpos<=next_x; ypos<=next_y;
      vx<=(next_x==8||next_x==119) ? 5'sd0 : next_vx;
      vy<=(next_y==8||next_y==87) ? 5'sd0 : next_vy;
      if(!attached) begin
        if(cargo_x>=104) cargo_v<=-2;
        if(cargo_x<=32) cargo_v<=2;
        cargo_x<=position(cargo_x,cargo_v,119);
        if(action && matching) attached<=1;
      end else if(next_x[6:3]==2 && next_y[6:3]==2) begin
        score<=score+1'b1; attached<=0;
        cargo_x<=80; cargo_y<=score[0] ? 7'd48 : 7'd64; cargo_v<=2;
      end
    end
  end

  always @* begin
    tile=((tx[0]^ty[0])&&tx[2]&&ty[1]) ? 12 : 0;
    if(tx==2 && ty==2) tile=4;
    if(!attached && tx==cargo_x[6:3] && ty==cargo_y[6:3]) tile=8;
    if(tx==xpos[6:3] && ty==ypos[6:3]) tile=attached ? 5 : 2;
  end
endmodule
