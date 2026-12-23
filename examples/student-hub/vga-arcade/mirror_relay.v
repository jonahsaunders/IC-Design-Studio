// SPDX-License-Identifier: GPL-3.0-or-later
// Turn the mirrors with Action. Launch from an empty tile.
module arcade_game(input wire clk,rst_n,step,input wire [7:0] buttons,
    input wire [3:0] tx,ty, output reg [3:0] tile,score,
    output wire won,tone);
  reg [3:0] cx,cy,beam_x,beam_y,split_y;
  reg [1:0] direction;
  reg [3:0] mirrors;
  reg [7:0] previous;
  reg beam, split, seen_splitter;
  reg [1:0] received;
  reg [5:0] age;
  reg [5:0] first_arrival;
  reg [767:0] visited;
  reg [3:0] nx,ny;
  reg outside;
  wire [9:0] state_addr={beam_y,beam_x,direction};
  wire action=buttons[4]&&!previous[4];
  wire [2:0] cursor_mirror={1'b0,(cy==3),(cx==12)};
  wire on_mirror=(cx==4&&(cy==3||cy==6))||(cx==12&&cy==3);
  wire [1:0] next_mirror={(ny==3),(nx==12)};
  wire relay_tile=(nx==4&&(ny==3||ny==6))||(nx==12&&ny==3);
  wire main_arrival=beam&&!outside&&nx==12&&ny==9;
  wire side_arrival=split&&split_y==2;
  assign won=score==2;
  assign tone=1'b0;

  // Directions east, south, west, north. Orientation selects one of two turns.
  function [1:0] reflect(input [1:0] dir,input slash);
    begin reflect=slash ? (2'd3-dir) : (2'd1-dir); end
  endfunction

  always @* begin
    nx=beam_x; ny=beam_y; outside=0;
    case(direction)
      0: if(beam_x==15) outside=1; else nx=beam_x+1'b1;
      1: if(beam_y==11) outside=1; else ny=beam_y+1'b1;
      2: if(beam_x==0) outside=1; else nx=beam_x-1'b1;
      3: if(beam_y==0) outside=1; else ny=beam_y-1'b1;
    endcase
  end

  always @(posedge clk) begin
    if(!rst_n) begin
      cx<=4; cy<=6; previous<=0; mirrors<=4'b0100;
      beam<=0; split<=0; beam_x<=1; beam_y<=6; split_y<=3; direction<=0;
      visited<=0; seen_splitter<=0; received<=0; age<=0; score<=0; first_arrival<=0;
    end else if(step) begin
      previous<=buttons;
      if(buttons[0]&&!buttons[1]&&cx>0) cx<=cx-1'b1;
      if(buttons[1]&&!buttons[0]&&cx<15) cx<=cx+1'b1;
      if(buttons[2]&&!buttons[3]&&cy>0) cy<=cy-1'b1;
      if(buttons[3]&&!buttons[2]&&cy<11) cy<=cy+1'b1;
      if(action && on_mirror) mirrors[cursor_mirror[1:0]]<=!mirrors[cursor_mirror[1:0]];
      if(action && !on_mirror && !beam && !split) begin
        beam<=1; beam_x<=1; beam_y<=6; direction<=0; age<=0;
        received<=0; score<=0; first_arrival<=0; visited<=0; seen_splitter<=0;
      end else if(beam||split) begin
        age<=age+1'b1;
        if(beam) begin
          if(outside || visited[state_addr] || age==47 || main_arrival) beam<=0;
          else begin
            visited[state_addr]<=1;
            beam_x<=nx; beam_y<=ny;
            if(relay_tile) direction<=reflect(direction,mirrors[next_mirror]);
            if(nx==8 && ny==3 && !seen_splitter) begin
              seen_splitter<=1; split<=1; split_y<=3;
            end
          end
        end
        if(split) begin
          if(side_arrival) split<=0;
          else split_y<=split_y-1'b1;
        end
        if((main_arrival&&!received[0]) || (side_arrival&&!received[1])) begin
          if(received==0) first_arrival<=age;
          received<=received | {side_arrival,main_arrival};
          if((main_arrival&&side_arrival) || (received!=0 && age-first_arrival<=12)) score<=2;
          else if(score==0) score<=1;
        end
      end
    end
  end

  always @* begin
    tile=0;
    if((tx==4&&(ty==3||ty==6))||(tx==12&&ty==3)) tile=mirrors[{ty==3,tx==12}] ? 6 : 11;
    if(tx==8 && ty==3) tile=8;
    if(tx==1 && ty==6) tile=2;
    if(tx==12 && ty==9) tile=received[0] ? 4 : 3;
    if(tx==8 && ty==1) tile=received[1] ? 4 : 3;
    if(beam&&tx==beam_x&&ty==beam_y) tile=5;
    if(split&&tx==8&&ty==split_y) tile=5;
    if(tx==cx && ty==cy) tile=10;
  end
endmodule
