// SPDX-License-Identifier: GPL-3.0-or-later
// A bounded digital sample capture plus min/max envelope and two cursors.
module scope_capture(input wire clk,rst_n,arm,sample_en,input wire [7:0] sample,threshold,
    input wire [5:0] address_a,address_b,cursor_a,cursor_b,
    output wire [7:0] a,b,va,vb,output reg frozen,triggered);
  reg [511:0] samples;
  reg [5:0] head;
  reg [6:0] count;
  reg [5:0] post;
  reg [7:0] previous;
  wire [5:0] origin=count==64 ? head : 6'd0;
  wire [5:0] index_a=origin+address_a,index_b=origin+address_b;
  assign a=samples[index_a*8+:8];
  assign b=samples[index_b*8+:8];
  wire [5:0] index_va=origin+cursor_a,index_vb=origin+cursor_b;
  assign va=samples[index_va*8+:8];
  assign vb=samples[index_vb*8+:8];
  always @(posedge clk) begin
    if(!rst_n || arm) begin samples<=0; head<=0; count<=0; post<=0; previous<=0; frozen<=0; triggered<=0; end
    else if(sample_en&&!frozen) begin
      samples[head*8+:8]<=sample;
      previous<=sample;
      head<=head+1'b1;
      if(count<64) count<=count+1'b1;
      if(!triggered&&count>=32&&previous<threshold&&sample>=threshold) begin
        triggered<=1; post<=31;
      end else if(triggered) begin
        post<=post-1'b1;
        if(post==1) frozen<=1;
      end
    end
  end
endmodule

module scope_envelope(input wire [7:0] a,b,output wire [7:0] low,high);
  assign low=a<b ? a : b;
  assign high=a>b ? a : b;
endmodule

module scope_cursors(input wire [5:0] a,b,input wire [7:0] va,vb,
    output wire [15:0] width_times_sample,delta_codes);
  assign width_times_sample=(a>b ? {10'd0,a}-{10'd0,b} : {10'd0,b}-{10'd0,a});
  assign delta_codes=va>vb ? {8'd0,va}-{8'd0,vb} : {8'd0,vb}-{8'd0,va};
endmodule

module vga_scope(input wire clk,rst_n,ena,input wire [7:0] ui_in,uio_in,
    output wire [7:0] uo_out,uio_out,uio_oe);
  reg [11:0] divider;
  reg [7:0] demo,external_meta,external_sample;
  reg [5:0] cursor_a,cursor_b;
  wire [9:0] x,y;
  wire [7:0] keys;
  wire frame_end, unused_blank;
  reg [5:0] rgb;
  wire strobe=&divider;
  wire [7:0] demo_sample=demo[5:0]==6'd39 ? 8'd250 : (demo[6] ? 8'd76 : 8'd94);
  wire [7:0] sample=keys[7] ? external_sample : demo_sample;
  wire [9:0] col=x-64, row=y-96;
  wire [5:0] pair_a={col[8:4],1'b0}, pair_b={col[8:4],1'b1};
  wire [7:0] a,b,min_code,max_code,va,vb;
  wire frozen,triggered;
  wire [15:0] width_times_sample,delta_codes;
  scope_capture scope(clk,rst_n,keys[4],strobe,sample,8'd128,pair_a,pair_b,
                      cursor_a,cursor_b,a,b,va,vb,frozen,triggered);
  scope_envelope envelope(a,b,min_code,max_code);
  scope_cursors cursors(cursor_a,cursor_b,va,vb,width_times_sample,delta_codes);
  workshop_raster raster(clk,rst_n,ena,ui_in,rgb,1'b0,1'b0,7'd0,7'd0,
                         x,y,unused_blank,frame_end,keys,uo_out,uio_out,uio_oe);
  always @(posedge clk) begin
    if(!rst_n) begin divider<=0; demo<=0; cursor_a<=16; cursor_b<=48; external_meta<=0; external_sample<=0; end
    else begin
      divider<=divider+1'b1;
      external_meta<=uio_in; external_sample<=external_meta;
      if(strobe) demo<=demo+1'b1;
      if(frame_end&&ena) begin
        if(keys[0]&&!keys[1]&&cursor_a>0) cursor_a<=cursor_a-1'b1;
        if(keys[1]&&!keys[0]&&cursor_a<63) cursor_a<=cursor_a+1'b1;
        if(keys[2]&&!keys[3]&&cursor_b>0) cursor_b<=cursor_b-1'b1;
        if(keys[3]&&!keys[2]&&cursor_b<63) cursor_b<=cursor_b+1'b1;
      end
    end
  end
  always @* begin
    rgb=0;
    if(x>=64&&x<576&&y>=96&&y<352) begin
      rgb=(row[4:0]==0||col[5:0]==0) ? 6'b01_01_10 : 6'b00_00_01;
      if(col[8:3]==cursor_a||col[8:3]==cursor_b) rgb=6'b10_01_11;
      if(255-row>=min_code&&255-row<=max_code) rgb=6'b00_11_11;
    end
    if(y>=32&&y<48&&x>=64&&x<576)
      rgb=frozen ? 6'b00_11_01 : triggered ? 6'b11_10_00 : 6'b00_01_11;
    if(y>=376&&y<392&&x>=64&&x<576&&col[8:3]<width_times_sample) rgb=6'b10_01_11;
    if(y>=406&&y<422&&x>=64&&x<576&&col[8:1]<delta_codes) rgb=6'b11_10_00;
  end
endmodule
