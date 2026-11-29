// SPDX-License-Identifier: GPL-3.0-or-later
module workshop_raster(input wire clk,rst_n,ena,input wire [7:0] ui,
    input wire [5:0] rgb,input wire audio,audio_enabled,
    input wire [6:0] aux,aux_en,
    output reg [9:0] x,y,output wire blank_start,frame_end,
    output reg [7:0] keys,output wire [7:0] video,uio_out,uio_oe);
  (* ASYNC_REG = "TRUE" *) reg [7:0] meta;
  wire active=ena&&x<640&&y<480;
  wire hsync=!(x>=656&&x<752), vsync=!(y>=490&&y<492);
  wire [5:0] pixel=active ? rgb : 6'd0;
  assign blank_start=x==0&&y==480;
  assign frame_end=x==799&&y==524;
  assign video={hsync,pixel[0],pixel[2],pixel[4],vsync,pixel[1],pixel[3],pixel[5]};
  assign uio_out={audio,aux};
  assign uio_oe={audio_enabled,aux_en};

  always @(posedge clk) begin
    if(!rst_n) begin x<=0; y<=0; meta<=0; keys<=0; end
    else begin
      meta<=ui; keys<=meta;
      if(x==799) begin
        x<=0; y<=y==524 ? 10'd0 : y+1'b1;
      end else x<=x+1'b1;
    end
  end
endmodule
