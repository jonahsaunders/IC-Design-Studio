// SPDX-License-Identifier: GPL-3.0-or-later
// Up/down chooses a sluice. Route five parcels into each reservoir before high tide.
module arcade_game(input wire clk,rst_n,step,input wire [7:0] buttons,
    input wire [3:0] tx,ty,output reg [3:0] tile,output wire [3:0] score,
    output wire won,tone);
  // Two register-backed rows. Three bits store the volume of each cell.
  reg [47:0] north,south,next_north,next_south;
  reg top_open;
  reg [6:0] tide;
  reg [2:0] volume;
  integer column;
  wire north_gate=buttons[2]&&!buttons[3] ? 1'b1 :
                  buttons[3]&&!buttons[2] ? 1'b0 : top_open;
  assign score={1'b0,north[44:42]}+{1'b0,south[44:42]};
  assign won=north[44:42]>=5 && south[44:42]>=5;
  assign tone=1'b0;

  always @* begin
    next_north=north; next_south=south;
    for(column=13;column>=1;column=column-1) begin
      if(north[column*3+:3]!=0 && next_north[(column+1)*3+:3]<7 &&
          (column!=7 || north_gate)) begin
        next_north[column*3+:3]=next_north[column*3+:3]-1'b1;
        next_north[(column+1)*3+:3]=next_north[(column+1)*3+:3]+1'b1;
      end
      if(south[column*3+:3]!=0 && next_south[(column+1)*3+:3]<7 &&
          (column!=7 || !north_gate)) begin
        next_south[column*3+:3]=next_south[column*3+:3]-1'b1;
        next_south[(column+1)*3+:3]=next_south[(column+1)*3+:3]+1'b1;
      end
    end
  end

  always @(posedge clk) begin
    if(!rst_n) begin
      north<=48'd56; south<=48'd56; top_open<=1; tide<=0;
    end else if(step && !won && tide<70) begin
      north<=next_north; south<=next_south;
      top_open<=north_gate; tide<=tide+1'b1;
    end
  end

  always @* begin
    volume=ty==4 ? north[tx*3+:3] : south[tx*3+:3];
    tile=0;
    if((ty==4||ty==8) && tx>=1 && tx<=14) begin
      tile= volume==0 ? 1 : volume<3 ? 7 : volume<5 ? 11 : 2;
      if(tx==7 && ((ty==4&&!top_open)||(ty==8&&top_open))) tile=8;
      if(tx==14 && volume>=5) tile=4;
    end
    if(ty==10 && tx<tide[6:2]) tile=tide<55 ? 9 : 3;
  end
endmodule
