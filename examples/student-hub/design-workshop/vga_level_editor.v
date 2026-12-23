// SPDX-License-Identifier: GPL-3.0-or-later
// Mirror Relay layout format: A6, 32 three-bit tiles, CRC-8 polynomial 07.
module level_editor(input wire clk,rst_n,paint,input wire [4:0] address,input wire [2:0] value,
    input wire save,tx_take,rx_valid,input wire [7:0] rx_byte,
    output reg [95:0] board,output wire tx_valid,output reg [7:0] tx_byte,
    output reg accepted,rejected);
  localparam [95:0] START=(96'd3<<24)|(96'd1<<33)|(96'd4<<9);
  reg [95:0] shadow,snapshot;
  reg [5:0] incoming,outgoing;
  reg [13:0] rx_idle;
  reg sending,invalid;
  reg [7:0] rx_crc,tx_crc;
  wire [5:0] read_index=outgoing-1'b1;
  wire [5:0] write_index=incoming-1'b1;
  assign tx_valid=sending;

  function [7:0] crc8(input [7:0] previous,data);
    integer bit_index;
    reg [7:0] c;
    begin
      c=previous^data;
      for(bit_index=0;bit_index<8;bit_index=bit_index+1)
        c=c[7] ? (c<<1)^8'h07 : c<<1;
      crc8=c;
    end
  endfunction

  function valid_room(input [95:0] layout);
    integer n,sources,receivers;
    begin
      sources=0; receivers=0; valid_room=1;
      for(n=0;n<32;n=n+1) begin
        if(layout[n*3+:3]>4) valid_room=0;
        if(layout[n*3+:3]==3) sources=sources+1;
        if(layout[n*3+:3]==4) receivers=receivers+1;
      end
      valid_room=valid_room&&sources==1&&receivers==1;
    end
  endfunction

  always @* begin
    if(outgoing==0) tx_byte=8'ha6;
    else if(outgoing==33) tx_byte=tx_crc;
    else tx_byte={5'd0,snapshot[read_index*3+:3]};
  end

  always @(posedge clk) begin
    if(!rst_n) begin
      board<=START; shadow<=0; snapshot<=0; incoming<=0; outgoing<=0;
      rx_crc<=0; tx_crc<=0; rx_idle<=0; sending<=0; accepted<=0; rejected<=0; invalid<=0;
    end else begin
      accepted<=0; rejected<=0;
      if(paint&&value<=4) board[address*3+:3]<=value;
      if(save&&!sending) begin
        if(valid_room(board)) begin snapshot<=board; outgoing<=0; sending<=1; tx_crc<=0; end
        else rejected<=1;
      end else if(sending&&tx_take) begin
        if(outgoing==33) sending<=0;
        else begin
          if(outgoing!=0) tx_crc<=crc8(tx_crc,tx_byte);
          outgoing<=outgoing+1'b1;
        end
      end
      if(incoming!=0&&!rx_valid) begin
        if(&rx_idle) begin incoming<=0; rejected<=1; end
        else rx_idle<=rx_idle+1'b1;
      end
      if(rx_valid) begin
        rx_idle<=0;
        if(incoming==0) begin
          if(rx_byte==8'ha6) begin incoming<=1; rx_crc<=0; invalid<=0; end
        end else if(incoming==33) begin
          incoming<=0;
          if(rx_byte==rx_crc && !invalid && valid_room(shadow)) begin board<=shadow; accepted<=1; end
          else rejected<=1;
        end else begin
          shadow[write_index*3+:3]<=rx_byte[2:0];
          if(rx_byte>4) invalid<=1;
          rx_crc<=crc8(rx_crc,rx_byte);
          incoming<=incoming+1'b1;
        end
      end
    end
  end
endmodule

module level_ray(input wire clk,rst_n,launch,step,input wire [95:0] board,
    output reg [4:0] position,output reg live,hit);
  reg [1:0] direction;
  reg [5:0] budget;
  reg [4:0] next_position;
  reg exit_board;
  wire [2:0] next_tile=board[next_position*3+:3];
  integer i;
  always @* begin
    next_position=position; exit_board=0;
    case(direction)
      0: if(position[2:0]==7) exit_board=1; else next_position=position+1'b1;
      1: if(position[4:3]==3) exit_board=1; else next_position=position+5'd8;
      2: if(position[2:0]==0) exit_board=1; else next_position=position-1'b1;
      3: if(position[4:3]==0) exit_board=1; else next_position=position-5'd8;
    endcase
  end
  always @(posedge clk) begin
    if(!rst_n) begin position<=0; live<=0; hit<=0; budget<=0; direction<=0; end
    else if(launch) begin
      live<=0; hit<=0; budget<=0; direction<=0;
      for(i=0;i<32;i=i+1) if(board[i*3+:3]==3) begin position<=i[4:0]; live<=1; end
    end else if(step&&live) begin
      if(exit_board||budget==47) live<=0;
      else begin
        position<=next_position; budget<=budget+1'b1;
        if(next_tile==1) direction<=2'd3-direction;
        if(next_tile==2) direction<=2'd1-direction;
        if(next_tile==4) begin hit<=1; live<=0; end
      end
    end
  end
endmodule

module workshop_uart #(parameter BIT_TICKS=218)(
    input wire clk,rst_n,rx_pin,tx_valid,input wire [7:0] tx_byte,
    output wire take,tx_pin,output reg rx_valid,output reg [7:0] rx_byte);
  (* ASYNC_REG = "TRUE" *) reg meta,rx_input;
  reg [9:0] tx_shift;
  reg [3:0] remaining,position;
  reg [15:0] tx_ticks,rx_ticks;
  reg receiving;
  reg [7:0] rx_shift;
  assign take=tx_valid&&remaining==0;
  assign tx_pin=remaining==0 || tx_shift[0];

  always @(posedge clk) begin
    if(!rst_n) begin meta<=1; rx_input<=1; end
    else begin meta<=rx_pin; rx_input<=meta; end
    if(!rst_n) begin
      tx_shift<=10'h3ff; remaining<=0; tx_ticks<=0; rx_ticks<=0;
      receiving<=0; position<=0; rx_valid<=0; rx_byte<=0; rx_shift<=0;
    end else begin
      rx_valid<=0;
      if(take) begin tx_shift<={1'b1,tx_byte,1'b0}; tx_ticks<=BIT_TICKS-1; remaining<=10; end
      else if(remaining!=0) begin
        if(tx_ticks==0) begin
          tx_shift<={1'b1,tx_shift[9:1]}; remaining<=remaining-1'b1; tx_ticks<=BIT_TICKS-1;
        end else tx_ticks<=tx_ticks-1'b1;
      end
      if(!receiving) begin
        if(!rx_input) begin receiving<=1; position<=0; rx_ticks<=BIT_TICKS/2-1; end
      end else if(rx_ticks!=0) rx_ticks<=rx_ticks-1'b1;
      else begin
        rx_ticks<=BIT_TICKS-1;
        if(position==0 && rx_input) receiving<=0;
        else if(position==9) begin
          receiving<=0;
          if(rx_input) begin rx_byte<=rx_shift; rx_valid<=1; end
        end else begin
          if(position!=0) rx_shift<={rx_input,rx_shift[7:1]};
          position<=position+1'b1;
        end
      end
    end
  end
endmodule

module vga_level_editor(input wire clk,rst_n,ena,input wire [7:0] ui_in,uio_in,
    output wire [7:0] uo_out,uio_out,uio_oe);
  wire [9:0] x,y;
  wire [7:0] keys;
  reg [7:0] last;
  reg [2:0] cx,tool,divider;
  reg [1:0] cy;
  wire frame_end,blank_start;
  wire frame=frame_end&&ena&&divider==5;
  wire paint=frame&&keys[4]&&!last[4], launch=frame&&keys[5]&&!last[5];
  wire save=frame&&keys[6]&&!last[6];
  wire [95:0] board;
  wire rx_valid,tx_valid,take,tx_pin,accepted,rejected;
  wire [7:0] rx_byte,tx_byte;
  wire [4:0] beam;
  wire live,hit;
  wire [9:0] bx=x-64,by=y-112;
  wire [4:0] pixel_address={by[7:6],bx[8:6]};
  wire [2:0] mark=board[pixel_address*3+:3];
  reg [5:0] rgb;
  reg [1:0] status;
  level_editor edit(clk,rst_n,paint,{cy,cx},tool,save,take,rx_valid,rx_byte,board,tx_valid,tx_byte,accepted,rejected);
  workshop_uart serial(clk,rst_n,uio_in[0],tx_valid,tx_byte,take,tx_pin,rx_valid,rx_byte);
  level_ray ray(clk,rst_n,launch,frame,board,beam,live,hit);
  workshop_raster raster(clk,rst_n,ena,ui_in,rgb,1'b0,1'b0,{5'd0,tx_pin,1'b0},7'b0000010,
      x,y,blank_start,frame_end,keys,uo_out,uio_out,uio_oe);
  always @(posedge clk) begin
    if(!rst_n) begin cx<=0; cy<=0; tool<=1; last<=0; divider<=0; status<=0; end
    else begin
      if(frame_end) divider<=divider==5 ? 3'd0 : divider+1'b1;
      if(accepted) status<=1;
      if(rejected) status<=2;
      if(frame) begin
        last<=keys;
        if(keys[0]&&!keys[1]&&cx>0) cx<=cx-1'b1;
        if(keys[1]&&!keys[0]&&cx<7) cx<=cx+1'b1;
        if(keys[2]&&!keys[3]&&cy>0) cy<=cy-1'b1;
        if(keys[3]&&!keys[2]&&cy<3) cy<=cy+1'b1;
        if(keys[7]&&!last[7]) tool<=tool==4 ? 3'd0 : tool+1'b1;
      end
    end
  end
  function [5:0] ink(input [2:0] kind);
    case(kind)
      1: ink=6'd55; 2: ink=6'd10; 3: ink=6'd15; 4: ink=6'd49;
      default: ink=6'd1;
    endcase
  endfunction
  always @* begin
    rgb=0;
    if(x>=64&&x<576&&y>=112&&y<368) begin
      rgb=ink(mark);
      if(hit&&mark==4) rgb=6'd13;
      if(live&&pixel_address==beam) rgb=6'd60;
      if(bx[5:0]<3||by[5:0]<3) rgb=pixel_address=={cy,cx} ? 6'd63 : 6'd0;
    end
    if(x>=64&&x<160&&y>=64&&y<88) rgb=ink(tool);
    if(x>=480&&x<576&&y>=64&&y<88) rgb=status==1 ? 6'd13 : status==2 ? 6'd49 : 6'd1;
  end
endmodule
