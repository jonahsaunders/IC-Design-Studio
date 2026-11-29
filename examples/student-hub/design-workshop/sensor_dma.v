// SPDX-License-Identifier: GPL-3.0-or-later
// Register-facing sensor DMA fixture. The write port can drive a memory slave.
module sensor_dma(input wire clk,rst_n,start,input wire [3:0] base,length_minus_one,watermark,
    input wire sample_valid,input wire [7:0] sample,input wire take,clear_overrun,
    output reg active,config_error,overrun,output wire irq,sample_ready,readable,write_en,
    output wire [3:0] write_addr,output wire [7:0] write_data,read_data,
    output reg [4:0] used,output reg [7:0] dropped);
  reg [127:0] memory;
  reg [3:0] address_base,last_offset,watermark_save,head,tail;
  wire [4:0] capacity={1'b0,last_offset}+5'd1;
  wire release_one=take&&readable;
  wire push=sample_valid&&sample_ready;
  wire [4:0] end_address={1'b0,base}+{1'b0,length_minus_one};
  assign sample_ready=active&&!start&&(used<capacity||release_one);
  assign readable=!start&&used!=0;
  assign irq=active&&watermark_save!=0&&used>={1'b0,watermark_save};
  assign write_en=push;
  assign write_addr=address_base+head;
  assign write_data=sample;
  wire [3:0] read_addr=address_base+tail;
  assign read_data=memory[read_addr*8+:8];
  always @(posedge clk) begin
    if(!rst_n) begin
      memory<=0; active<=0; config_error<=0; overrun<=0; used<=0; dropped<=0;
      address_base<=0; last_offset<=0; watermark_save<=0; head<=0; tail<=0;
    end else if(start) begin
      if(end_address<16 && {1'b0,watermark}<=({1'b0,length_minus_one}+5'd1)) begin
        active<=1; config_error<=0; overrun<=0; used<=0; dropped<=0;
        address_base<=base; last_offset<=length_minus_one; watermark_save<=watermark; head<=0; tail<=0;
      end else begin active<=0; config_error<=1; used<=0; end
    end else if(active) begin
      if(clear_overrun) begin overrun<=0; dropped<=0; end
      if(push) begin
        memory[write_addr*8+:8]<=sample;
        head<=head==last_offset ? 4'd0 : head+1'b1;
      end else if(sample_valid) begin
        overrun<=1;
        dropped<=dropped==255&&!clear_overrun ? 8'd255 :
                 clear_overrun ? 8'd1 : dropped+1'b1;
      end
      if(release_one) tail<=tail==last_offset ? 4'd0 : tail+1'b1;
      case({push,release_one})
        2'b10: used<=used+1'b1;
        2'b01: used<=used-1'b1;
        default: used<=used;
      endcase
    end
  end
endmodule
