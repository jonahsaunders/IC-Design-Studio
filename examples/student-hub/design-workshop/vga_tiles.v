// SPDX-License-Identifier: GPL-3.0-or-later
module tile_engine(input wire clk,rst_n,commit_request,blank,
    input wire map_write,input wire [7:0] map_address,input wire [3:0] map_value,
    input wire color_write,input wire [3:0] color_index,input wire [5:0] color_value,
    input wire sprite_enable,input wire [3:0] sprite_x,sprite_y,sprite_color,
    input wire sprite_b_enable,input wire [3:0] sprite_b_x,sprite_b_y,sprite_b_color,
    input wire [3:0] tile_x,tile_y,output wire [5:0] pixel);
  reg [767:0] map_back,map_front;
  reg [95:0] palette_back,palette_front;
  reg pending,on_front,on_b_front;
  reg [3:0] x_front,y_front,color_front,x_b_front,y_b_front,color_b_front;
  wire [7:0] address={tile_y,tile_x};
  wire [3:0] background=tile_y<12 ? map_front[address*4+:4] : 4'd0;
  wire top_hit=on_front&&tile_x==x_front&&tile_y==y_front;
  wire second_hit=on_b_front&&tile_x==x_b_front&&tile_y==y_b_front;
  wire [3:0] index=top_hit ? color_front : second_hit ? color_b_front : background;
  assign pixel=palette_front[index*6+:6];

  localparam [95:0] COLORS={6'd0,6'd0,6'd0,6'd0,6'd10,6'd63,6'd42,6'd56,
                          6'd7,6'd55,6'd60,6'd13,6'd49,6'd15,6'd22,6'd1};
  always @(posedge clk) begin
    if(!rst_n) begin
      map_back<=0; map_front<=0; palette_back<=COLORS; palette_front<=COLORS; pending<=0;
      on_front<=0; x_front<=0; y_front<=0; color_front<=0;
      on_b_front<=0; x_b_front<=0; y_b_front<=0; color_b_front<=0;
    end else begin
      if(map_write&&map_address<192) map_back[map_address*4+:4]<=map_value;
      if(color_write) palette_back[color_index*6+:6]<=color_value;
      if(commit_request) pending<=1;
      if(blank&&(pending||commit_request)) begin
        pending<=0; map_front<=map_back; palette_front<=palette_back;
        on_front<=sprite_enable; x_front<=sprite_x; y_front<=sprite_y; color_front<=sprite_color;
        on_b_front<=sprite_b_enable; x_b_front<=sprite_b_x; y_b_front<=sprite_b_y; color_b_front<=sprite_b_color;
      end
    end
  end
endmodule

// Map gameplay coordinates onto one renderer, leaving track rules in Switchyard.
module track_sprites(input wire [3:0] red_x,red_y,blue_x,blue_y,
    output wire [3:0] a_x,a_y,b_x,b_y);
  assign a_x=red_x; assign a_y=red_y;
  assign b_x=blue_x; assign b_y=blue_y;
endmodule

module vga_tiles(input wire clk,rst_n,ena,input wire [7:0] ui_in,uio_in,
    output wire [7:0] uo_out,uio_out,uio_oe);
  wire [9:0] x,y;
  wire blank_start,frame_end;
  wire [7:0] keys;
  reg [7:0] init_address;
  reg [3:0] frame_div;
  wire [3:0] game_tile,points;
  wire game_won,game_tone;
  wire [3:0] red_x,red_y,blue_x,blue_y,a_x,a_y,b_x,b_y;
  wire [9:0] board_x=x-64,board_y=y-48;
  wire [3:0] tile_x=board_x[8:5],tile_y=board_y[8:5];
  wire [3:0] col=init_address[3:0],row=init_address[7:4];
  wire [3:0] map_value=(col==14&&row==3) ? 8 :
                       (col==14&&row==8) ? 11 :
                       (col==7&&row>=3&&row<=8) ? 9 :
                       ((row==3||row==8)&&col>0&&col<15) ? 1 : 0;
  wire [5:0] pixel;
  reg [5:0] rgb;

  arcade_game train(clk,rst_n,frame_end&&ena&&frame_div==11,keys,4'd0,4'd0,
                    game_tile,points,game_won,game_tone,red_x,red_y,blue_x,blue_y);
  track_sprites connect_tracks(red_x,red_y,blue_x,blue_y,a_x,a_y,b_x,b_y);
  tile_engine renderer(clk,rst_n,1'b1,blank_start,init_address<192,init_address,map_value,
      1'b0,4'd0,6'd0,1'b1,a_x,a_y,4'd3,1'b1,b_x,b_y,4'd2,tile_x,tile_y,pixel);
  workshop_raster raster(clk,rst_n,ena,ui_in,rgb,1'b0,1'b0,7'd0,7'd0,
      x,y,blank_start,frame_end,keys,uo_out,uio_out,uio_oe);

  always @(posedge clk) begin
    if(!rst_n) begin init_address<=0; frame_div<=0; end
    else begin
      if(init_address<192) init_address<=init_address+1'b1;
      if(frame_end) frame_div<=frame_div==11 ? 4'd0 : frame_div+1'b1;
    end
  end
  always @* begin
    rgb=game_won ? 6'b00_01_00 : 6'd0;
    if(x>=64&&x<576&&y>=48&&y<432)
      rgb=(board_x[4:0]==0||board_y[4:0]==0) ? 6'd0 : pixel;
    if(x>=64&&x<576&&y>=16&&y<32) rgb=board_x[8:5]<points ? 6'd60 : 6'd22;
  end
endmodule
