"""Reference benches and single-fault RTL starters for the system design paths."""
SCAN = '''
module scan_reg(input clk, reset, scan_en, scan_in, input [3:0] data,
                output [3:0] state, output scan_out);
  reg [3:0] q;
  always @(posedge clk)
    if (reset) q <= 0;
    else if (scan_en) q <= {q[2:0], scan_in};
    else q <= data;
  assign state = q;
  assign scan_out = q[3];
endmodule
'''
SCAN_BENCH = '''
reg clk=0, reset=1, scan_en=0, scan_in=0;
reg [3:0] data=0;
wire [3:0] state;
wire scan_out;
scan_reg dut(.*);
always #5 clk=~clk;
task tick(input en, bit_in, input [3:0] parallel_word);
  begin
    @(negedge clk); reset=0; scan_en=en; scan_in=bit_in; data=parallel_word;
    @(posedge clk); #1;
  end
endtask
'''
ANALYZER = '''
module capture(input clk, reset, arm, enable, trigger_en,
               input [7:0] sample, mask, pattern,
               input [2:0] read_index, output [7:0] read_data,
               output full, output reg triggered, done);
  reg [7:0] mem [0:7];
  reg [2:0] pointer;
  reg [3:0] used;
  reg [1:0] post_remaining;
  wire hit = (sample & mask) == (pattern & mask);
  wire [2:0] origin = full ? pointer : 3'd0;
  wire [2:0] address = origin + read_index;
  assign full = used == 8;
  assign read_data = mem[address];

  always @(posedge clk) begin
    if (reset || arm) begin pointer<=0; used<=0; triggered<=0; done<=0; post_remaining<=0; end
    else if (enable && !done) begin
      mem[pointer] <= sample;
      pointer <= pointer+1'b1;
      if (!full) used <= used+1'b1;
      if (trigger_en && hit && !triggered) begin
        triggered <= 1; post_remaining <= 3;
      end else if (triggered) begin
        post_remaining <= post_remaining-1'b1;
        if (post_remaining==1) done <= 1;
      end
    end
  end
endmodule
'''
CAPTURE_BENCH = '''
reg clk=0, reset=1, arm=0, enable=0, trigger_en=0;
reg [7:0] sample=0, mask=8'hff, pattern=8'h99;
reg [2:0] read_index=0;
wire [7:0] read_data;
wire full, triggered, done;
integer i;
capture dut(.*);
always #5 clk=~clk;
task capture_byte(input [7:0] value);
  begin
    @(negedge clk); reset=0; enable=1; sample=value;
    @(posedge clk); #1;
  end
endtask
task expect_byte(input [2:0] index, input [7:0] value);
  begin
    read_index=index; #1;
    if(read_data!==value) $fatal(1,"Capture index %0d expected %h got %h", index,value,read_data);
  end
endtask
'''
RAM = '''
module memory16(input clk, read_en, write_en, input [1:0] strobes,
                input [1:0] rd_addr, wr_addr, input [15:0] wdata,
                output reg [15:0] rdata);
  reg [15:0] mem [0:3];
  always @(posedge clk) begin
    if (read_en) rdata <= mem[rd_addr];
    if (write_en) begin
      if (strobes[0]) mem[wr_addr][7:0] <= wdata[7:0];
      if (strobes[1]) mem[wr_addr][15:8] <= wdata[15:8];
    end
  end
endmodule
'''
RAM_BENCH = '''
reg clk=0, read_en=0, write_en=0;
reg [1:0] strobes=0, rd_addr=0, wr_addr=0;
reg [15:0] wdata=0; wire [15:0] rdata;
memory16 dut(.*);
always #5 clk=~clk;
task tick(input read_it,write_it,input [1:0] lane,ra,wa,input [15:0] w);
  begin
    @(negedge clk); read_en=read_it; write_en=write_it; strobes=lane;
    rd_addr=ra; wr_addr=wa; wdata=w;
    @(posedge clk); #1;
  end
endtask
'''
ECC = '''
module secded(input [7:0] data, input [12:0] fault, output reg [7:0] decoded,
              output reg corrected, uncorrectable);
  reg [12:1] h, rx;
  reg [3:0] syndrome;
  reg overall;
  integer i, k;
  always @* begin
    h=0; h[3]=data[0]; h[5]=data[1]; h[6]=data[2]; h[7]=data[3];
    h[9]=data[4]; h[10]=data[5]; h[11]=data[6]; h[12]=data[7];
    for (k=0;k<4;k=k+1)
      for (i=1;i<=12;i=i+1)
        if ((i & (1<<k))!=0 && i!=(1<<k)) h[1<<k]=h[1<<k]^h[i];
    rx=h ^ fault[11:0];
    overall=(^h) ^ fault[12] ^ (^rx);
    syndrome=0;
    for (k=0;k<4;k=k+1)
      for (i=1;i<=12;i=i+1)
        if ((i & (1<<k))!=0) syndrome[k]=syndrome[k]^rx[i];
    corrected=0; uncorrectable=0;
    if (overall && syndrome<=12) begin
      corrected=1;
      if (syndrome!=0) rx[syndrome]=!rx[syndrome];
    end else if (syndrome!=0) uncorrectable=1;
    decoded={rx[12],rx[11],rx[10],rx[9],rx[7],rx[6],rx[5],rx[3]};
  end
endmodule
'''
BIST = '''
module ram_bist(input clk, reset, start, fault_en, input [1:0] fault_addr,
                output reg busy, done, failed, output reg [1:0] failing_address);
  reg [15:0] mem [0:3];
  reg [1:0] address;
  reg reading, inverse;
  wire [15:0] pattern = inverse ? 16'h5aa5 : 16'ha55a;
  wire [15:0] observed = mem[address] ^ (fault_en && address==fault_addr ? 16'h0001 : 16'h0000);
  always @(posedge clk) begin
    if (reset) begin busy<=0; done<=0; failed<=0; failing_address<=0; address<=0; reading<=0; inverse<=0; end
    else if (!busy && start) begin
      busy<=1; done<=0; failed<=0; failing_address<=0; address<=0; reading<=0; inverse<=0;
    end else if (busy) begin
      if (!reading) mem[address]<=pattern;
      else if (observed!=pattern && !failed) begin
        failed<=1; failing_address<=address;
      end
      address<=address+1'b1;
      if (address==3) begin
        if (!reading) reading<=1;
        else if (!inverse) begin inverse<=1; reading<=0; end
        else begin busy<=0; done<=1; end
      end
    end
  end
endmodule
'''
CPU = '''
module tiny_controller(input clk, reset, input [7:0] instruction, output reg [3:0] pc,
                       output reg [7:0] accumulator, output reg write_out,
                       output reg [3:0] out_addr, output reg [7:0] out_data,
                       output reg halted, illegal);
  wire [3:0] op = instruction[7:4], arg = instruction[3:0];
  wire legal = op>=1 && op<=6;
  always @(posedge clk) begin
    if (reset) begin pc<=0; accumulator<=0; write_out<=0; out_addr<=0; out_data<=0; halted<=0; illegal<=0; end
    else begin
      write_out<=0;
      if (!halted) begin
        if (!legal) begin illegal<=1; halted<=1; end
        else begin
          pc<=pc+1'b1;
          case (op)
            1: accumulator<={4'b0000,arg};
            2: accumulator<=accumulator+{{4{arg[3]}},arg};
            3: accumulator<=accumulator^{4'b0000,arg};
            4: if (accumulator!=0) pc<=arg;
            5: begin write_out<=1; out_addr<=arg; out_data<=accumulator; end
            6: begin halted<=1; pc<=pc; end
            default: begin illegal<=1; halted<=1; end
          endcase
        end
      end
    end
  end
endmodule
'''
CPU_BENCH = '''
reg clk=0, reset=1; reg [7:0] rom [0:15]; wire [7:0] instruction=rom[pc];
wire [3:0] pc, out_addr; wire [7:0] accumulator, out_data;
wire write_out, halted, illegal;
integer i;
tiny_controller dut(.*);
always #5 clk=~clk;
task boot;
  begin
    @(negedge clk); reset=1;
    @(negedge clk); reset=0;
  end
endtask
task cycle;
  begin @(posedge clk); #1; end
endtask
'''
POWER = '''
module gated_alu(input clk, reset, valid, input [7:0] data,
                 output reg [7:0] result, output [7:0] operand);
  assign operand = valid ? data : 8'd0;
  wire [7:0] computed = (operand ^ (operand << 1)) + 8'h55;
  always @(posedge clk)
    if (reset) result <= 0;
    else if (valid) result <= computed;
endmodule
'''
POWER_BENCH = '''
reg clk=0, reset=1, valid=0;
reg [7:0] data=0;
wire [7:0] result, operand;
gated_alu dut(.*);
always #5 clk=~clk;
task tick(input en, input [7:0] byte_in);
  begin
    @(negedge clk); reset=0; valid=en; data=byte_in;
    @(posedge clk); #1;
  end
endtask
function [7:0] expected(input [7:0] value);
  expected=(value ^ (value << 1))+8'h55;
endfunction
'''

# top, reference RTL, exact fault substitution, immutable bench, exercise
LABS = {
    'scan_mux': ('scan_reg', SCAN, ('else if (scan_en)', 'else if (!scan_en)'), SCAN_BENCH, '''
@(posedge clk); #1;
tick(0,0,4'b1010); if(state!==4'b1010) $fatal(1,"Parallel capture failed");
tick(1,1,0); if(state!==4'b0101) $fatal(1,"Scan mode did not select the serial input");
tick(0,0,4'b0110); if(state!==4'b0110) $fatal(1,"Return to capture failed");'''),
    'scan_chain': ('scan_reg', SCAN, ('{q[2:0], scan_in}', '{scan_in, q[3:1]}'), SCAN_BENCH, '''
@(posedge clk); #1;
tick(0,0,0);
tick(1,1,0); tick(1,0,0); tick(1,1,0); tick(1,1,0);
if (state!==4'b1011 || scan_out!==1) $fatal(1,"Chain word failed");
tick(1,0,0); if(scan_out!==0) $fatal(1,"Wrong second bit");
tick(1,0,0); if(scan_out!==1) $fatal(1,"Wrong third bit");
tick(1,0,0); if(scan_out!==1) $fatal(1,"Wrong fourth bit");
tick(1,0,0); if(state!==0) $fatal(1,"Shift-out did not empty the chain");'''),
    'scan_patterns': ('fault_cone', '''
module fault_cone(input [2:0] stimulus, output good, stuck0, stuck1);
  wire n = stimulus[2] & stimulus[1];
  assign good = n ^ stimulus[0];
  assign stuck0 = 1'b0 ^ stimulus[0];
  assign stuck1 = 1'b1 ^ stimulus[0];
endmodule
module detectors(input good, stuck0, stuck1, output [1:0] detected);
  assign detected = {good != stuck1, good != stuck0};
endmodule
''', ('good != stuck0', 'good == stuck0'), '''
reg [2:0] stimulus; wire good, stuck0, stuck1; wire [1:0] detected;
fault_cone cone(.*);
detectors dut(.*);
integer i; reg [1:0] seen=0;
''', '''
for (i=0;i<8;i=i+1) begin
  stimulus=i; #1;
  if (detected!==((i>=6) ? 2'b01 : 2'b10)) $fatal(1,"Incorrect stuck-at detection");
  seen=seen|detected;
end
if (seen!==2'b11) $fatal(1,"Test set failed to sensitize both faults");'''),
    'scan_diagnose': ('scan_compare', SCAN+'''
module scan_compare(input [3:0] reference_word, received_word, output [3:0] bad_positions);
  assign bad_positions = reference_word ^ received_word;
endmodule
''', ('reference_word ^ received_word', 'reference_word & received_word'), SCAN_BENCH+'''
reg [3:0] reference_word, received_word; wire [3:0] bad_positions;
scan_compare compare(.*);
integer bit_index;
''', '''
@(posedge clk); #1;
tick(0,0,4'b1001); reference_word=4'b1001;
for (bit_index=3;bit_index>=0;bit_index=bit_index-1) begin
  received_word[bit_index]=scan_out ^ (bit_index==1);
  tick(1,0,0);
end
if (bad_positions!==4'b0010) $fatal(1,"Compare did not locate the injected bit");
received_word=reference_word; #1;
if (bad_positions!==0) $fatal(1,"Healthy response was flagged");'''),
    'trace_ring': ('capture', ANALYZER, ("pointer <= pointer+1'b1;", "pointer <= full ? pointer : pointer+1'b1;"),
                   CAPTURE_BENCH, '''
@(posedge clk); #1;
for(i=0;i<12;i=i+1) capture_byte(8'h20+i);
enable=0;
if(full!==1) $fatal(1,"Ring buffer did not fill");
for(i=0;i<8;i=i+1) expect_byte(i,8'h24+i);'''),
    'trace_trigger': ('capture', ANALYZER, ('(sample & mask) == (pattern & mask)', 'sample == pattern'),
                      CAPTURE_BENCH, '''
@(posedge clk); #1; trigger_en=1; mask=8'hf0; pattern=8'h90;
capture_byte(8'h28); if(triggered!==0) $fatal(1,"False trigger");
capture_byte(8'h97); if(triggered!==1) $fatal(1,"Masked event was missed");
capture_byte(8'h00); if(triggered!==1) $fatal(1,"Trigger did not latch");'''),
    'trace_history': ('capture', ANALYZER, ('post_remaining <= 3;', 'post_remaining <= 2;'),
                      CAPTURE_BENCH, '''
@(posedge clk); #1; trigger_en=1;
for(i=0;i<9;i=i+1) capture_byte(8'h20+i);
capture_byte(8'h99);
capture_byte(8'ha1); capture_byte(8'ha2);
if(done!==0) $fatal(1,"Capture froze too early");
capture_byte(8'ha3); if(done!==1) $fatal(1,"Capture did not freeze");
capture_byte(8'hb0);
for(i=0;i<4;i=i+1) expect_byte(i,8'h25+i);
expect_byte(4,8'h99); expect_byte(5,8'ha1); expect_byte(6,8'ha2); expect_byte(7,8'ha3);'''),
    'trace_decode': ('trace_decode', ANALYZER+'''
module trace_decode(input [7:0] earlier, later, output withdrawn);
  // Bit 7 is valid, bit 6 is ready, the remaining bits identify the payload.
  assign withdrawn = earlier[7] && !earlier[6] && !later[7];
endmodule
''', ('earlier[7] && !earlier[6] && !later[7]', 'earlier[7] && !later[7]'),
        CAPTURE_BENCH+'''
reg [7:0] earlier,later; wire withdrawn;
integer losses=0;
trace_decode decoder(.*);
''', '''
@(posedge clk); #1;
capture_byte(8'h00); capture_byte(8'hc1); capture_byte(8'h01);
capture_byte(8'h82); capture_byte(8'h82); capture_byte(8'h02);
capture_byte(8'hc3); capture_byte(8'h03); enable=0;
read_index=0; #1; earlier=read_data;
for(i=1;i<8;i=i+1) begin
  read_index=i; #1; later=read_data; #1;
  if (withdrawn) begin
    losses=losses+1;
    if(i!=5 || earlier[5:0]!=2) $fatal(1,"Wrong failed transfer identified");
  end
  earlier=later;
end
if(losses!=1) $fatal(1,"Expected one withdrawn transaction");'''),
    'ram_collision': ('memory16', RAM, ('if (read_en) rdata <= mem[rd_addr];',
                      'if (read_en) rdata <= write_en && rd_addr==wr_addr ? wdata : mem[rd_addr];'), RAM_BENCH, '''
@(posedge clk); #1;
tick(0,1,3,1,1,16'h125a);
tick(1,1,3,1,1,16'hab67);
if (rdata!==16'h125a) $fatal(1,"Expected read-first on collision");
tick(1,0,0,1,0,0);
if (rdata!==16'hab67) $fatal(1,"New data not visible on following read");'''),
    'ram_lanes': ('memory16', RAM, ('if (strobes[1])', 'if (strobes[0])'), RAM_BENCH, '''
@(posedge clk); #1;
tick(0,1,3,0,0,16'h1234); tick(0,1,3,0,1,16'h9955);
tick(0,1,2,0,0,16'habcd); tick(1,0,0,0,0,0);
if (rdata!==16'hab34) $fatal(1,"Upper-byte write corrupted the other byte");
tick(0,1,1,0,0,16'h8790); tick(0,1,0,0,0,16'hffee);
tick(1,0,0,0,0,0); if(rdata!==16'hab90) $fatal(1,"Low-byte or zero-strobe case failed");
tick(1,0,0,1,0,0); if(rdata!==16'h9955) $fatal(1,"Neighbor word changed");'''),
    'ram_ecc': ('secded', ECC, ('if (overall && syndrome<=12)', 'if (syndrome!=0 && syndrome<=12)'), '''
reg [7:0] data; reg [12:0] fault;
wire [7:0] decoded; wire corrected, uncorrectable;
integer i,j;
secded dut(.*);
''', '''
data=8'ha6; fault=0; #1;
if({corrected,uncorrectable}!==0 || decoded!==data) $fatal(1,"Healthy code failed");
for(i=0;i<13;i=i+1) begin
  fault=13'd1<<i; #1;
  if({corrected,uncorrectable}!==2'b10 || decoded!==data) $fatal(1,"Single-bit repair failed");
end
for(i=0;i<13;i=i+1) for(j=i+1;j<13;j=j+1) begin
  fault=(13'd1<<i)|(13'd1<<j); #1;
  if ({corrected,uncorrectable}!==2'b01) $fatal(1,"Double-bit error was not detected");
end'''),
    'ram_bist': ('ram_bist', BIST, ('failing_address<=address;', "failing_address<=address+1'b1;"), '''
reg clk=0, reset=1, start=0, fault_en=0;
reg [1:0] fault_addr=0;
wire busy, done, failed; wire [1:0] failing_address;
ram_bist dut(.*);
always #5 clk=~clk;
task test_memory(input faulted, input [1:0] where);
  begin
    @(negedge clk); reset=0; start=1; fault_en=faulted; fault_addr=where;
    @(negedge clk); start=0;
    if (!busy) $fatal(1,"BIST failed to start");
    wait(done); #1;
    if (busy || failed!==faulted || (faulted && failing_address!==where))
      $fatal(1,"BIST reported the wrong failure address");
  end
endtask
''', '''
@(posedge clk); #1;
test_memory(0,0); test_memory(1,2); test_memory(1,3); test_memory(0,1);'''),
    'cpu_isa': ('tiny_controller', CPU, ('op<=6', 'op<=7'), CPU_BENCH, '''
for(i=0;i<16;i=i+1) rom[i]=8'h60;
rom[0]=8'h70; boot(); cycle();
if({halted,illegal}!==2'b11 || write_out!==0 || pc!==0) $fatal(1,"Undefined instruction must trap without advancing PC");
rom[0]=8'h60; boot(); cycle();
if({halted,illegal}!==2'b10) $fatal(1,"Legal HALT must not raise the trap");'''),
    'cpu_alu': ('tiny_controller', CPU, ('{{4{arg[3]}},arg}', "{4'b0000,arg}"), CPU_BENCH, '''
rom[0]=8'h15; rom[1]=8'h2f; rom[2]=8'h33; rom[3]=8'h60;
boot(); cycle(); if(accumulator!==5) $fatal(1,"LDI failed");
cycle(); if(accumulator!==4) $fatal(1,"Negative immediate was not sign-extended");
cycle(); if(accumulator!==7) $fatal(1,"XORI failed");
cycle(); if(halted!==1) $fatal(1,"Program did not halt");'''),
    'cpu_branch': ('tiny_controller', CPU, ('if (accumulator!=0) pc<=arg;', 'pc<=arg;'), CPU_BENCH, '''
rom[0]=8'h10; rom[1]=8'h44; rom[2]=8'h11; rom[3]=8'h45;
rom[4]=8'h00; rom[5]=8'h53; rom[6]=8'h60;
boot(); cycle(); cycle(); if(pc!==2) $fatal(1,"Zero should fall through");
cycle(); cycle(); if(pc!==5) $fatal(1,"Nonzero should branch");
cycle(); if(write_out!==1 || out_addr!==3 || out_data!==1) $fatal(1,"OUT mismatch");
cycle(); if(halted!==1 || write_out!==0 || illegal!==0) $fatal(1,"Unexpected branch or output state");'''),
    'cpu_program': ('tiny_controller', CPU, ('out_data<=accumulator;', "out_data<={4'b0000,arg};"), CPU_BENCH+'''
integer ref_pc=0, ref_a=0, op, arg, writes=0, expected_pulse;
reg stopped=0;
reg [7:0] inspect_addr=8'h10;
wire [7:0] bus_addr = write_out ? {4'h1,out_addr} : inspect_addr;
wire [15:0] bus_read;
wire bus_error;
lab_byte_registers peripheral(clk,reset,1'b1,write_out,bus_addr,{8'd0,out_data},2'b01,bus_read,bus_error);
always @(posedge clk) if (!reset && write_out) begin
  if(bus_error) $fatal(1,"Unexpected I/O target");
  writes=writes+1;
end
''', '''
rom[0]=8'h13; rom[1]=8'h24; rom[2]=8'h50; rom[3]=8'h2f;
rom[4]=8'h31; rom[5]=8'h54; rom[6]=8'h60;
boot();
for (i=0;i<7;i=i+1) begin
  op=rom[ref_pc] >> 4; arg=rom[ref_pc] & 15;
  expected_pulse=op==5;
  case(op)
    1: ref_a=arg;
    2: ref_a=(ref_a+(arg>=8 ? arg-16 : arg)) & 255;
    3: ref_a=ref_a^arg;
    6: stopped=1;
  endcase
  if(!stopped) ref_pc=ref_pc+1;
  cycle();
  if (pc!==ref_pc[3:0] || accumulator!==ref_a[7:0] || write_out!==expected_pulse[0]
      || halted!==stopped || illegal!==0) $fatal(1,"Reference-model state divergence");
  if (expected_pulse!=0 && (out_data!==ref_a[7:0] || out_addr!==arg[3:0]))
    $fatal(1,"Reference-model output transaction mismatch");
end
cycle();
if(writes!=2 || bus_read!==7) $fatal(1,"Control register readback mismatch");
inspect_addr=8'h14; #1;
if(bus_read!==7) $fatal(1,"Threshold register readback mismatch");'''),
    'toggle_count': ('toggle_count', '''
module toggle_count(input [7:0] previous, current, output reg [3:0] count);
  wire [7:0] changed = previous ^ current;
  integer i;
  always @* begin
    count=0;
    for(i=0;i<8;i=i+1) count=count+changed[i];
  end
endmodule
''', ('previous ^ current', 'previous | current'), '''
reg [7:0] previous, current; wire [3:0] count;
wire [7:0] toggled = current ^ previous;
integer i;
toggle_count dut(.*);
''', '''
previous=8'ha5;
for(i=0;i<256;i=i+1) begin
  current=i; #1;
  if(count!==$countones(toggled)) $fatal(1,"Toggle population count mismatch");
end'''),
    'toggle_isolate': ('gated_alu', POWER, ("valid ? data : 8'd0", 'data'), POWER_BENCH, '''
@(posedge clk); #1;
tick(1,8'h14); if(result!==expected(8'h14)) $fatal(1,"Active operation failed");
tick(0,8'hff); if(operand!==0) $fatal(1,"Idle operands still switch");
tick(0,8'h16); if(operand!==0 || result!==expected(8'h14)) $fatal(1,"Idle data was not isolated");'''),
    'toggle_enable': ('gated_alu', POWER, ('else if (valid) result <= computed;', 'else result <= computed;'), POWER_BENCH, '''
@(posedge clk); #1;
tick(1,8'h1b); if(result!==expected(8'h1b)) $fatal(1,"Active operation failed");
repeat(3) begin
  tick(0,8'hf0);
  if(result!==expected(8'h1b)) $fatal(1,"Register changed without its enable");
end
tick(1,8'h02); if(result!==expected(8'h02)) $fatal(1,"Register did not resume");'''),
    'toggle_compare': ('gated_alu', POWER, ("valid ? data : 8'd0", "valid ? data : 8'hff ^ data"), POWER_BENCH+'''
integer i, baseline=0, isolated=0;
reg [7:0] last_data=0,last_operand=0, expected_result=0;
wire [7:0] input_changes = data ^ last_data;
wire [7:0] operand_changes = operand ^ last_operand;
''', '''
@(posedge clk); #1;
for(i=0;i<32;i=i+1) begin
  tick(i%8==0,8'h11*i);
  baseline=baseline+$countones(input_changes);
  isolated=isolated+$countones(operand_changes);
  last_data=data; last_operand=operand;
  if(valid) expected_result=expected(data);
  if(result!==expected_result) $fatal(1,"Isolation changed the functional result");
end
if (isolated*2>=baseline) $fatal(1,"Expected activity reduction was not observed");'''),
    'control_fixed': ('pi_kernel', '''
module pi_kernel(input clk, reset, input signed [15:0] error_q,
                 output reg [10:0] drive);
  integer integral, delta, candidate, request, next_integral, command;
  always @* begin
    delta = ($signed(error_q)*41) >>> 10;
    candidate = integral+delta;
    request = $signed(error_q)+candidate;
    next_integral = integral;
    if ((request>=0 && request<=1024) || (request>1024 && error_q<0)
          || (request<0 && error_q>0)) next_integral = candidate;
    command = $signed(error_q)+next_integral;
  end
  always @(posedge clk)
    if (reset) begin integral<=0; drive<=0; end
    else begin
      integral<=next_integral;
      drive<=command<0 ? 0 : command>1024 ? 1024 : command;
    end
endmodule
''', ('>>> 10', '>> 10'), '''
reg clk=0, reset=1;
reg signed [15:0] error_q=0; wire [10:0] drive;
integer i;
real sum=0, candidate, request, output_ref, difference, normalized;
pi_kernel dut(.*);
always #5 clk=~clk;
task sample(input signed [15:0] value);
  begin
    @(negedge clk); reset=0; error_q=value;
    normalized=$itor(value)/1024.0;
    candidate=sum+0.04*normalized;
    request=normalized+candidate;
    if ((request>=0.0 && request<=1.0) || (request>1.0 && normalized<0.0)
            || (request<0.0 && normalized>0.0)) sum=candidate;
    output_ref=normalized+sum;
    if(output_ref<0.0) output_ref=0.0;
    if(output_ref>1.0) output_ref=1.0;
    @(posedge clk); #1;
    difference=($itor(drive)/1024.0)-output_ref;
    if ((^drive)===1'bx || difference < -0.025 || difference > 0.025)
      $fatal(1,"Fixed-point command disagrees with the real-valued reference");
  end
endtask
''', '''
@(posedge clk); #1;
for(i=0;i<12;i=i+1) sample(16'sd1300);
for(i=0;i<12;i=i+1) sample(16'sd350);
for(i=0;i<8;i=i+1) sample(-16'sd120);
for(i=0;i<8;i=i+1) sample(16'sd60);'''),
}


def project(name, *, repaired=False):
    top, rtl, fault, declarations, exercise = LABS[name]
    if not repaired:
        if rtl.count(fault[0])!=1:
            raise ValueError('The RTL lesson fault needs exactly one target.')
        rtl=rtl.replace(*fault, 1)
    from .student_extension_rtl import make_project
    if name == 'cpu_program':
        from .digital_design import config
        from .student_digital_sequence import project as register_fixture
        rtl += '\n'.join(source['text'] for source in config(register_fixture('byte_registers', repaired=True))['files']
                         if source['role']=='rtl')
    # Keep the PI reference model's real-valued scratch variables out of the digital VCD.
    scope='lab_tb.dut' if name=='control_fixed' else 'lab_tb'
    return make_project(name, top, rtl, declarations, exercise, 'system_', waveform_scope=scope)
