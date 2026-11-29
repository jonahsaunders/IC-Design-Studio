"""Fault-injected RTL and independent testbenches for the Digital learning paths."""
from .model import validate

# Each starter replaces one expression in the reference implementation.
LABS = {
    'stream_buffer': (
        'input clk, reset, in_valid, output in_ready, input [7:0] in_data, '
        'output reg out_valid, input out_ready, output reg [7:0] out_data',
        '''
assign in_ready = !out_valid || out_ready;
always @(posedge clk) begin
  if (reset) begin out_valid <= 0; out_data <= 0; end
  else if (in_ready) begin
    out_valid <= in_valid;
    if (in_valid) out_data <= in_data;
  end
end''',
        ('!out_valid || out_ready', "1'b1 /* TODO: protect stalled data */"),
        '''
reg clk=0, reset=1, in_valid=0, out_ready=0;
reg [7:0] in_data=0;
wire in_ready, out_valid;
wire [7:0] out_data;
always #5 clk=~clk;
task cycle; begin @(posedge clk); #1; end endtask''',
        '''
cycle(); @(negedge clk); reset=0; in_valid=1; in_data=8'h31;
cycle();
if (!out_valid || out_data!==8'h31) $fatal(1,"First word missing");
@(negedge clk); in_data=8'h52; #1;
if (in_ready!==0) $fatal(1,"Ready asserted while full and stalled");
repeat (3) begin
  cycle(); if (!out_valid || out_data!==8'h31) $fatal(1,"Stalled word changed");
end
@(negedge clk); out_ready=1;
cycle(); if (!out_valid || out_data!==8'h52) $fatal(1,"Simultaneous replacement lost");
@(negedge clk); in_valid=0;
cycle(); if (out_valid!==0) $fatal(1,"Consumed word stayed valid");''',
    ),
    'stream_fifo': (
        'input clk, reset, in_valid, output in_ready, input [7:0] in_data, '
        'output out_valid, input out_ready, output [7:0] out_data',
        '''
reg [7:0] mem [0:3];
reg [1:0] rd_ptr, wr_ptr;
reg [2:0] count;
assign out_valid = count != 0;
assign out_data = mem[rd_ptr];
wire pop = out_valid && out_ready;
assign in_ready = count < 4 || pop;
wire push = in_valid && in_ready;
always @(posedge clk) begin
  if (reset) begin rd_ptr <= 0; wr_ptr <= 0; count <= 0; end
  else begin
    if (push) begin mem[wr_ptr] <= in_data; wr_ptr <= wr_ptr + 1'b1; end
    if (pop) rd_ptr <= rd_ptr + 1'b1;
    case ({push,pop})
      2'b10: count <= count + 1'b1;
      2'b01: count <= count - 1'b1;
      default: count <= count;
    endcase
  end
end''',
        ('default: count <= count;', "default: count <= count + 1'b1; // TODO: simultaneous transfer"),
        '''
reg clk=0, reset=1, in_valid=0, out_ready=0;
reg [7:0] in_data=0;
wire in_ready, out_valid; wire [7:0] out_data;
integer i;
always #5 clk=~clk;
task tick(input push, input pop, input [7:0] data, input valid, input [7:0] wanted, input ready);
  begin
    @(negedge clk); reset=0; in_valid=push; out_ready=pop; in_data=data; #1;
    if ({out_valid,in_ready}!=={valid,ready} || (valid && out_data!==wanted))
      $fatal(1,"FIFO handshake or head mismatch, expected output %h",wanted);
    @(posedge clk); #1;
  end
endtask''',
        '''
@(posedge clk); #1;
for (i=0;i<4;i=i+1) tick(1,0,8'h10+i,i!=0,8'h10,1);
tick(1,0,8'h99,1,8'h10,0);
tick(1,1,8'h14,1,8'h10,1);
for (i=1;i<5;i=i+1) tick(0,1,0,1,8'h10+i,1);
tick(0,1,0,0,0,1);
tick(1,0,8'h22,0,0,1);
@(negedge clk); reset=1;
@(posedge clk); #1; if (out_valid!==0) $fatal(1,"Reset failed to empty queue");''',
    ),
    'stream_arbiter': (
        'input clk, reset, input [1:0] req, input ready, output reg [1:0] grant',
        '''
reg last, locked, held;
always @* begin
  if (locked) grant = held ? 2'b10 : 2'b01;
  else if (req == 2'b11) grant = last ? 2'b01 : 2'b10;
  else grant = req;
end
always @(posedge clk) begin
  if (reset) begin last <= 1; locked <= 0; held <= 0; end
  else if (grant != 0) begin
    if (ready) begin last <= grant[1]; locked <= 0; end
    else begin locked <= 1; held <= grant[1]; end
  end
end''',
        ("grant = last ? 2'b01 : 2'b10;", "grant = 2'b01; // TODO: alternate when both request"),
        '''
reg clk=0, reset=1, ready=0;
reg [1:0] req=0;
wire [1:0] grant;
always #5 clk=~clk;
task tick(input [1:0] r, input accept, input [1:0] wanted);
  begin
    @(negedge clk); reset=0; req=r; ready=accept; #1;
    if (grant!==wanted) $fatal(1,"Expected grant %b, saw %b",wanted,grant);
    @(posedge clk); #1;
  end
endtask''',
        '''
@(posedge clk); #1;
tick(0,1,0); tick(2'b10,0,2'b10);
tick(2'b11,0,2'b10); tick(2'b11,1,2'b10);
tick(2'b11,1,2'b01); tick(2'b11,0,2'b10);
tick(2'b11,1,2'b10); tick(2'b11,1,2'b01);
tick(2'b11,1,2'b10); tick(2'b01,1,2'b01); tick(0,1,0);''',
    ),
    'event_cdc': (
        'input src_clk, dst_clk, reset, send, output ready, output reg event_pulse',
        '''
reg request, ack;
(* ASYNC_REG = "TRUE" *) reg ack_meta, ack_sync, req_meta, req_sync;
assign ready = request == ack_sync;
always @(posedge src_clk) begin
  if (reset) begin request <= 0; ack_meta <= 0; ack_sync <= 0; end
  else begin
    ack_meta <= ack;
    ack_sync <= ack_meta;
    if (send && ready) request <= !request;
  end
end
always @(posedge dst_clk) begin
  if (reset) begin req_meta <= 0; req_sync <= 0; ack <= 0; event_pulse <= 0; end
  else begin
    req_meta <= request;
    req_sync <= req_meta;
    event_pulse <= req_sync != ack;
    if (req_sync != ack) ack <= req_sync;
  end
end''',
        ('if (req_sync != ack) ack <= req_sync;', '// TODO: acknowledge the synchronized request'),
        '''
reg src_clk=0, dst_clk=0, reset=1, send=0;
wire ready, event_pulse;
integer src_half=5, dst_half=8, received=0, accepted=0, i;
reg previous=0;
always begin #(src_half); src_clk=~src_clk; end
initial begin #3; forever begin #(dst_half); dst_clk=~dst_clk; end end
always @(posedge src_clk) if (!reset && send && ready) accepted=accepted+1;
always @(negedge dst_clk) if (!reset) begin
  if (event_pulse && previous) $fatal(1,"Destination pulse exceeded one clock");
  if (event_pulse) received=received+1;
  previous=event_pulse;
end
task transmit;
  begin
    @(negedge src_clk); wait(ready===1); @(negedge src_clk); send=1;
    @(negedge src_clk); send=0;
    // A second attempt while busy must not create a transaction.
    if (ready===0) begin
      send=1; @(negedge src_clk); send=0;
    end
    wait(ready===1);
    if (received!=accepted) $fatal(1,"Accepted and delivered event counts differ");
  end
endtask''',
        '''
#42; @(negedge src_clk); reset=0;
for (i=0;i<4;i=i+1) transmit();
src_half=9; dst_half=4;
for (i=0;i<4;i=i+1) transmit();
repeat (6) @(negedge dst_clk);
if (received!=8 || accepted!=8) $fatal(1,"Event was dropped or duplicated");''',
    ),
    'address_decode': (
        'input valid, input [7:0] addr, output reg [1:0] select, output error',
        '''
always_comb begin
  select = 0;
  if (valid) case (addr)
    8'h10: select = 2'b01;
    8'h14: select = 2'b10;
    default: select = 0;
  endcase
end
assign error = valid && select == 0;''',
        ('case (addr)', "case (addr & 8'hfc) // TODO: prevent misaligned aliases"),
        '''
reg valid=0; reg [7:0] addr=0; wire [1:0] select; wire error;
integer i;
task check(input v, input [7:0] a, input [1:0] wanted, input err);
  begin
    valid=v; addr=a; #2;
    if ({select,error}!=={wanted,err}) $fatal(1,"Incorrect decode for %h",a);
  end
endtask''',
        '''
for(i=0;i<256;i=i+1) begin
  check(0,i,0,0);
  case(i)
    16: check(1,i,1,0);
    20: check(1,i,2,0);
    default: check(1,i,0,1);
  endcase
end''',
    ),
    'byte_registers': (
        'input clk, reset, valid, write, input [7:0] addr, input [15:0] wdata, '
        'input [1:0] strb, output reg [15:0] rdata, output error',
        '''
wire [1:0] select;
lab_address_decode decoder(valid, addr, select, error);
reg [15:0] control, threshold;
always @* begin
  rdata = 0;
  if (select[0]) rdata = control;
  if (select[1]) rdata = threshold;
end
always @(posedge clk) begin
  if (reset) begin control <= 0; threshold <= 0; end
  else if (write) begin
    if (select[0]) begin
      if (strb[0]) control[7:0] <= wdata[7:0];
      if (strb[1]) control[15:8] <= wdata[15:8];
    end
    if (select[1]) begin
      if (strb[0]) threshold[7:0] <= wdata[7:0];
      if (strb[1]) threshold[15:8] <= wdata[15:8];
    end
  end
end''',
        ('if (strb[1]) threshold[15:8]', 'if (strb[0]) /* TODO: use the correct lane */ threshold[15:8]'),
        '''
reg clk=0, reset=1, valid=0, write=0;
reg [7:0] addr=0; reg [15:0] wdata=0; reg [1:0] strb=0;
wire [15:0] rdata; wire error;
always #5 clk=~clk;
task wr(input v, input [7:0] a, input [1:0] s, input [15:0] d, input err);
  begin
    @(negedge clk); reset=0; valid=v; write=1; addr=a; strb=s; wdata=d; #1;
    if(error!==err) $fatal(1,"Write decode mismatch");
    @(posedge clk); #1;
  end
endtask
task rd(input [7:0] a, input [15:0] d);
  begin
    @(negedge clk); valid=1; write=0; addr=a; #1;
    if(error || rdata!==d) $fatal(1,"Readback mismatch for %h: %h vs %h",a,rdata,d);
  end
endtask''',
        '''
@(posedge clk); #1;
rd(8'h10,0); rd(8'h14,0);
wr(1,8'h10,2'b11,16'h1234,0);
wr(1,8'h14,2'b11,16'habcd,0);
wr(1,8'h14,2'b10,16'h5566,0); rd(8'h14,16'h55cd);
wr(1,8'h14,2'b01,16'h7788,0); rd(8'h14,16'h5588);
wr(1,8'h14,0,16'hffff,0);
wr(1,8'h15,3,16'hffff,1); wr(0,8'h14,3,16'hffff,0);
rd(8'h14,16'h5588); rd(8'h10,16'h1234);''',
    ),
    'interrupt_status': (
        'input clk, reset, valid, write, input [7:0] addr, input [15:0] wdata, '
        'input [1:0] strb, input [1:0] events, output [15:0] rdata, output error, output irq',
        '''
wire [15:0] bank_read;
wire bank_error;
wire status_access = valid && addr == 8'h18;
lab_byte_registers bank(clk, reset, valid && !status_access, write, addr, wdata, strb, bank_read, bank_error);
reg [1:0] pending;
wire [1:0] clear = status_access && write && strb[0] ? wdata[1:0] : 2'b00;
assign irq = |pending;
assign rdata = status_access ? {14'b0,pending} : bank_read;
assign error = bank_error;
always @(posedge clk) begin
  if (reset) pending <= 0;
  else pending <= (pending & ~clear) | events;
end''',
        ('(pending & ~clear) | events', '(pending | events) & ~clear /* TODO: preserve a concurrent event */'),
        '''
reg clk=0, reset=1, valid=0, write=0;
reg [7:0] addr=0; reg [15:0] wdata=0; reg [1:0] strb=0, events=0;
wire [15:0] rdata; wire error, irq;
always #5 clk=~clk;
task tick(input [1:0] e, input [1:0] s, input [7:0] a, input [15:0] d);
  begin
    @(negedge clk); reset=0; valid=1; write=1; addr=a; strb=s; wdata=d; events=e;
    @(posedge clk); #1;
  end
endtask
task rd(input [7:0] a, input [15:0] value, input ir);
  begin
    @(negedge clk); valid=1; write=0; addr=a; events=0; #1;
    if(error || rdata!==value || irq!==ir) $fatal(1,"Status or register mismatch");
  end
endtask''',
        '''
@(posedge clk); #1;
rd(8'h18,0,0);
tick(0,3,8'h10,16'h1234); rd(8'h10,16'h1234,0);
tick(3,0,8'h18,0); rd(8'h18,3,1);
tick(0,2,8'h18,3); rd(8'h18,3,1);
tick(0,1,8'h18,0); rd(8'h18,3,1);
tick(0,1,8'h18,1); rd(8'h18,2,1);
tick(2,1,8'h18,2); rd(8'h18,2,1);
tick(0,1,8'h19,2); rd(8'h18,2,1);
tick(0,1,8'h18,2); rd(8'h18,0,0);''',
    ),
}

DEPENDENCIES = {
    'byte_registers': ('address_decode',),
    'interrupt_status': ('address_decode', 'byte_registers'),
}


def project(kind, *, repaired=False):
    from .model import example

    ports, body, fault, declarations, checks = LABS[kind]
    top = 'lab_' + kind
    if not repaired:
        body = body.replace(*fault, 1)
    files = [dict(path=kind+'.sv', role='rtl', text=f'module {top}({ports});\n{body}\nendmodule\n')]
    for dependency in DEPENDENCIES.get(kind, ()):
        ports, body, *_ = LABS[dependency]
        files.append(dict(path=dependency+'.sv', role='rtl',
                          text=f'module lab_{dependency}({ports});\n{body}\nendmodule\n'))
    files.append(dict(path='lab_tb.sv', role='testbench', text=f'''`timescale 1ns/1ps
module lab_tb;
{declarations}
{top} dut(.*);
initial begin
  $dumpfile("wave.vcd"); $dumpvars(0,lab_tb);
  {checks}
  $display("STUDENT_CHECKS PASS {kind}");
  $finish;
end
initial begin #100000; $fatal(1,"Testbench timeout"); end
endmodule
'''))
    p = example('empty')
    p['name'] = 'Student lab · ' + kind.replace('_', ' ')
    p['cells'][0]['digital'] = dict(version=1, top=top, testbench='lab_tb', include_dirs=['.'],
                                  defines={}, waveform='wave.vcd', timeout=60, files=files)
    return validate(p)
