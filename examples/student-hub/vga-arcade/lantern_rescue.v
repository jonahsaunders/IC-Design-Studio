// SPDX-License-Identifier: GPL-3.0-or-later
// Discover each robot with the beam, collect it, and return it to the green hatch.
module arcade_game(input wire clk,rst_n,step,input wire [7:0] buttons,
    input wire [3:0] tx,ty, output reg [3:0] tile,score,
    output wire won,tone);
  reg [3:0] x,y,nx,ny;
  reg [1:0] facing,next_facing;
  reg lamp;
  reg [5:0] battery;
  reg [2:0] revealed,carrying,rescued;
  reg [7:0] previous;
  wire turn_on=buttons[4]&&!previous[4];
  wire hatch=nx==1&&ny==1;
  wire [2:0] target={nx==13&&ny==9,nx==11&&ny==4,nx==4&&ny==2};
  wire lit=lamp&&battery!=0;
  assign won=&rescued;
  assign tone=1'b0;

  function wall(input [3:0] px,py);
    begin wall=px==7&&py>=3&&py<=8&&py!=6; end
  endfunction

  function visible(input [3:0] px,py,origin_x,origin_y,input [1:0] dir,input enabled);
    integer dx,dy,depth,side,square;
    begin
      dx={28'd0,px}; dx=dx-{28'd0,origin_x};
      dy={28'd0,py}; dy=dy-{28'd0,origin_y};
      case(dir)
        0: begin depth=dx; side=dy; end
        1: begin depth=dy; side=dx; end
        2: begin depth=-dx; side=dy; end
        default: begin depth=-dy; side=dx; end
      endcase
      square=side*side;
      visible=enabled&&depth>=1&&depth<=4&&square<=depth;
      if((origin_x<7&&px>=7)||(origin_x>7&&px<=7)) begin
        if(origin_y>=3&&origin_y<=8&&origin_y!=6) visible=0;
      end
    end
  endfunction

  always @* begin
    nx=x; ny=y; next_facing=facing;
    if(buttons[0]&&!buttons[1]&&x>0) begin nx=x-1'b1; next_facing=2; end
    else if(buttons[1]&&!buttons[0]&&x<15) begin nx=x+1'b1; next_facing=0; end
    else if(buttons[2]&&!buttons[3]&&y>0) begin ny=y-1'b1; next_facing=3; end
    else if(buttons[3]&&!buttons[2]&&y<11) begin ny=y+1'b1; next_facing=1; end
    if(wall(nx,ny)) begin nx=x; ny=y; end
  end

  always @(posedge clk) begin
    if(!rst_n) begin
      x<=1; y<=1; facing<=0; lamp<=0; battery<=48;
      revealed<=0; carrying<=0; rescued<=0; previous<=0; score<=0;
    end else if(step && !won) begin
      previous<=buttons; x<=nx; y<=ny; facing<=next_facing;
      if(turn_on) lamp<=!lamp;
      if(hatch) battery<=48;
      else if(lit) battery<=battery-1'b1;
      revealed<=revealed | {visible(13,9,x,y,facing,lit),visible(11,4,x,y,facing,lit),visible(4,2,x,y,facing,lit)};
      if(carrying==0) carrying<=target & revealed & ~rescued;
      else if(hatch) begin
        rescued<=rescued|carrying; carrying<=0; score<=score+1'b1;
      end
    end
  end

  always @* begin
    tile=visible(tx,ty,x,y,facing,lit) ? 11 : 15;
    if(wall(tx,ty)) tile=1;
    if(tx==1&&ty==1) tile=4;
    if((tx==4&&ty==2&&revealed[0]&&!rescued[0]&&!carrying[0])||
       (tx==11&&ty==4&&revealed[1]&&!rescued[1]&&!carrying[1])||
       (tx==13&&ty==9&&revealed[2]&&!rescued[2]&&!carrying[2])) tile=8;
    if(tx==x&&ty==y) tile=carrying!=0 ? 5 : 2;
    if(ty==11&&tx<12) tile={tx,2'b00}<battery ? 5 : 1;
  end
endmodule
