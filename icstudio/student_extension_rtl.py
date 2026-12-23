"""Small executable SystemVerilog fixtures for the extended Student Hub paths."""
from .model import example, validate


RESET = '''
module reset_release(input clk, arst_n, output {OUTPUT} reset_n);
  (* ASYNC_REG = "TRUE" *) reg [1:0] release_pipe;
  always @(posedge clk or negedge arst_n)
    if (!arst_n) release_pipe <= 0;
    else release_pipe <= {release_pipe[0], 1'b1};
  {RELEASE}
endmodule
'''
RESET_OK = RESET.replace('{OUTPUT}', 'wire').replace('{RELEASE}', 'assign reset_n = release_pipe[1];')

FIFO = '''
module async_fifo(input wr_clk, rd_clk, wr_reset_n, rd_reset_n,
                  input w_valid, input [7:0] w_data, output w_ready,
                  input r_ready, output r_valid, output [7:0] r_data);
  reg [7:0] mem [0:3];
  reg [2:0] wbin, rbin, wgray, rgray;
  (* ASYNC_REG = "TRUE" *) reg [2:0] rmeta, rsync, wmeta, wsync;
  wire arst_n = {RESET_POLICY};
  wire w_live, r_live;
  reset_release wc(wr_clk, arst_n, w_live);
  reset_release rc(rd_clk, arst_n, r_live);
  wire [2:0] opposite_rd = {~rsync[2:1], rsync[0]};
  assign w_ready = w_live && ({FULL_TEST});
  assign r_valid = r_live && rgray != wsync;
  assign r_data = mem[rbin[1:0]];
  wire [2:0] w_next = wbin + {2'b00, (w_valid && w_ready)};
  wire [2:0] r_next = rbin + {2'b00, (r_valid && r_ready)};
  always @(posedge wr_clk or negedge w_live)
    if (!w_live) begin wbin<=0; wgray<=0; rmeta<=0; rsync<=0; end
    else begin
      rmeta <= rgray; rsync <= rmeta;
      if (w_valid && w_ready) mem[wbin[1:0]] <= w_data;
      wbin <= w_next; wgray <= w_next ^ (w_next >> 1);
    end
  always @(posedge rd_clk or negedge r_live)
    if (!r_live) begin rbin<=0; rgray<=0; wmeta<=0; wsync<=0; end
    else begin
      wmeta <= wgray; wsync <= wmeta;
      rbin <= r_next; rgray <= r_next ^ (r_next >> 1);
    end
endmodule
'''
FIFO_OK = FIFO.replace('{RESET_POLICY}', 'wr_reset_n && rd_reset_n').replace(
    '{FULL_TEST}', 'wgray != opposite_rd')

FIFO_BENCH = '''
reg wr_clk=0, rd_clk=0, wr_reset_n=1, rd_reset_n=1;
reg w_valid=0, r_ready=0;
reg [7:0] w_data=0;
wire w_ready, r_valid;
wire [7:0] r_data;
reg [7:0] accepted [0:63];
integer writes=0, reads=0, idx, wr_half=5, rd_half=7;
async_fifo dut(.*);
always begin #(wr_half); wr_clk=~wr_clk; end
initial begin #1; forever begin #(rd_half); rd_clk=~rd_clk; end end
always @(posedge wr_clk) if (w_ready && w_valid) begin
  accepted[writes]=w_data; writes=writes+1;
end
always @(posedge rd_clk) if (r_ready && r_valid) begin
  if (reads>=writes || r_data!==accepted[reads]) $fatal(1,"FIFO ordering/epoch failure");
  reads=reads+1;
end
task send_byte(input [7:0] value);
  begin
    @(negedge wr_clk); w_valid=1; w_data=value;
    @(posedge wr_clk); while(w_ready!==1) @(posedge wr_clk);
    @(negedge wr_clk); w_valid=0;
  end
endtask
'''
FIFO_EXERCISE = '''
#2; wr_reset_n=0; rd_reset_n=0;
#29; wr_reset_n=1; rd_reset_n=1;
repeat(3) @(negedge wr_clk);
if (w_ready!==1) $fatal(1,"Empty FIFO incorrectly reports full");
for (idx=0;idx<4;idx=idx+1) send_byte(idx+32);
repeat(3) @(negedge wr_clk);
if (w_ready!==0 || writes!=4) $fatal(1,"Four-entry FIFO did not report full");
fork
  begin @(negedge rd_clk); r_ready=1; end
  begin
    for (idx=4;idx<24;idx=idx+1) begin
      if (idx==12) begin wr_half=8; rd_half=4; end
      send_byte(idx+32);
    end
  end
join
wait(reads==24);
repeat(4) @(negedge rd_clk);
if (r_valid!==0 || reads!=writes) $fatal(1,"FIFO failed to drain");
'''

DECIMATE = '''
module decimate(input clk, reset, valid, input signed [7:0] sample,
                output reg result_valid, output reg signed [7:0] average);
  reg [1:0] count;
  reg signed [{SUM_TOP}:0] sum;
  wire signed [9:0] total = sum + {{2{sample[7]}}, sample};
  always @(posedge clk) begin
    if (reset) begin count<=0; sum<=0; average<=0; result_valid<=0; end
    else begin
      result_valid<=0;
      if (valid) begin
        count<=count+1'b1;
        if (count==3) begin average<=total >>> 2; result_valid<=1; sum<=0; end
        else sum<=total;
      end
    end
  end
endmodule
'''

# The immutable benches drive the student's monitor with good and faulty traces.
# Enable signals are reset or sampled in the same clock domain as the interface.
LABS = {
    'release': (
        RESET_OK, ('assign reset_n = release_pipe[1];', 'assign reset_n = release_pipe[0];'),
        '''
reg clk=0, arst_n=1; wire reset_n;
reset_release dut(.*);
always #5 clk=~clk;''',
        '''
#2; arst_n=0; #1;
if(reset_n!==0) $fatal(1,"Reset did not assert between edges");
#4; arst_n=1; @(posedge clk); #1;
if(reset_n!==0) $fatal(1,"Reset released after only one edge");
@(posedge clk); #1;
if(reset_n!==1) $fatal(1,"Reset failed to release after two edges");
#1; arst_n=0; #1;
if(reset_n!==0) $fatal(1,"Second reset did not assert asynchronously");'''),
    'gray': (
        '''
module gray_pointer(input [2:0] binary, output [2:0] gray, recovered);
  assign gray = binary ^ (binary >> 1);
  assign recovered = {gray[2], ^gray[2:1], ^gray};
endmodule
''', ('binary ^ (binary >> 1)', 'binary'),
        '''
reg [2:0] binary; wire [2:0] gray, recovered;
reg [2:0] previous;
reg [2:0] changed;
integer i;
gray_pointer dut(.*);''',
        '''
binary=7; #1; previous=gray;
for(i=0;i<8;i=i+1) begin
  binary=i; #1; changed=gray ^ previous;
  if (changed!==1 && changed!==2 && changed!==4) $fatal(1,"More than one pointer bit changed");
  if (recovered!==binary) $fatal(1,"Gray-to-binary round trip failed");
  previous=gray;
end'''),
    'async_fifo': (RESET_OK+FIFO_OK, ('wgray != opposite_rd', 'wgray != rsync'),
                   FIFO_BENCH, FIFO_EXERCISE),
    'reset_epoch': (RESET_OK+FIFO_OK, ('wr_reset_n && rd_reset_n', 'wr_reset_n'),
                    FIFO_BENCH, '''
#2; wr_reset_n=0; rd_reset_n=0;
#29; wr_reset_n=1; rd_reset_n=1;
send_byte(8'ha1); send_byte(8'ha2);
repeat(4) @(negedge rd_clk);
if (!r_valid) $fatal(1,"Expected queued data before reset");
#1; rd_reset_n=0; #1;
if (w_ready!==0 || r_valid!==0) $fatal(1,"Reset request did not quiesce both domains");
reads=0; writes=0;
#31; rd_reset_n=1;
repeat(5) @(negedge rd_clk);
if(r_valid!==0) $fatal(1,"New epoch exposed stale data");
r_ready=1; send_byte(8'h74); send_byte(8'h75);
wait(reads==2);
repeat(4) @(negedge rd_clk);
if(reads!=2 || writes!=2 || r_valid!==0) $fatal(1,"New epoch did not drain cleanly");'''),
    'scoreboard': (
        '''
module scoreboard(input [7:0] expected, observed, input has_item, valid,
                  output mismatch);
  assign mismatch = (valid != has_item) || (valid && observed != expected);
endmodule
''', ('|| (valid && observed != expected)', '|| 1\'b0'),
        '''
reg [7:0] expected, observed;
reg has_item, valid; wire mismatch;
scoreboard dut(.*);
task check_case(input h, v, input [7:0] e, o, input result);
  begin
    has_item=h; valid=v; expected=e; observed=o; #1;
    if(mismatch!==result) $fatal(1,"Scoreboard verdict mismatch");
  end
endtask''',
        '''
check_case(0,0,0,8'h32,0); check_case(1,1,1,1,0);
check_case(1,1,1,2,1); check_case(1,0,3,3,1); check_case(0,1,0,0,1);'''),
    'assertions': (
        '''
module protocol_guard(input previous_valid, previous_ready, current_valid,
  input [7:0] previous_data, current_data, output violation);
  assign violation = previous_valid && !previous_ready &&
                     (!current_valid || current_data != previous_data);
endmodule
''', ('(!current_valid || current_data != previous_data)', '(current_data != previous_data)'),
        '''
reg previous_valid, previous_ready, current_valid;
reg [7:0] previous_data, current_data;
wire violation; protocol_guard dut(.*);
task trial(input pv, pr, cv, input [7:0] pd, cd, input expected);
  begin
    previous_valid=pv; previous_ready=pr; current_valid=cv;
    previous_data=pd; current_data=cd; #1;
    if(violation!==expected) $fatal(1,"Stall property produced the wrong verdict");
  end
endtask''',
        '''
trial(1,0,1,8'h4a,8'h4a,0); trial(1,0,0,8'h4a,8'h4a,1);
trial(1,0,1,8'h4a,8'h4b,1); trial(1,1,0,8'h4a,8'h4b,0);
trial(0,0,0,0,1,0);'''),
    'coverage': (
        '''
module coverage_bins(input full, push, pop, output [3:0] hit);
  assign hit = {full && push && pop, full && !push && !pop,
                !full && push && !pop, !full && !push && pop};
endmodule
''', ('full && push && pop', 'full && push && !pop'),
        '''
reg full, push, pop; wire [3:0] hit;
reg [3:0] seen=0;
coverage_bins dut(.*);
task transaction(input f,p,q,input [3:0] expected);
  begin
    full=f; push=p; pop=q; #1;
    if(hit!==expected) $fatal(1,"Coverage classified the wrong event");
    seen=seen|hit;
  end
endtask''',
        '''
transaction(0,1,0,2); transaction(0,0,1,1); transaction(1,0,0,4);
transaction(1,1,0,0);
if(seen!==4'b0111) $fatal(1,"Coverage reached the missing corner prematurely");
transaction(1,1,1,8);
if(seen!==4'b1111) $fatal(1,"The simultaneous full transfer is still untested");'''),
    'mutation': (
        '''
module regression_contract(input [3:0] before_count, after_count,
 input push, pop, input [7:0] expected, observed, output fails);
 wire [3:0] reference = before_count + {3'b0,push} - {3'b0,pop};
 assign fails = after_count != reference || (pop && observed != expected);
endmodule
''', ('after_count != reference', "after_count > 4"),
        '''
reg [3:0] before_count, after_count; reg push,pop;
reg [7:0] expected,observed; wire fails;
reg [3:0] state;
reg illegal_state;
regression_contract dut(.*);
task trial(input p,q,input [3:0] count, input [7:0] actual,
           input state_fault, input expected_failure);
  begin
    before_count=4; after_count=count; push=p; pop=q;
    expected=8'h72; observed=actual; illegal_state=state_fault; #1;
    state = state_fault ? 4'b1000 : 4'b0010;
    if (((state != 4'b0010) || fails) !== expected_failure)
      $fatal(1,"Regression allowed a mutation or rejected the healthy trace");
  end
endtask''',
        '''
trial(1,1,4,8'h72,0,0);  // correct simultaneous replace
trial(1,1,3,8'h72,0,1);  // dropped accepted input
trial(1,1,4,8'h72,1,1);  // illegal state
trial(0,1,4,8'h72,0,1);  // off-by-one decrement
trial(0,1,3,8'h27,0,1);  // wrong output value
trial(0,1,3,8'h72,0,0);'''),
    'decimate': (
        DECIMATE.replace('{SUM_TOP}', '9'), ('reg signed [9:0] sum;', 'reg signed [7:0] sum;'),
        '''
reg clk=0, reset=1, valid=0;
reg signed [7:0] sample=0;
wire result_valid;
wire signed [7:0] average;
integer i;
decimate dut(.*);
always #5 clk=~clk;
task take(input v, input signed [7:0] s, input done, input signed [7:0] wanted);
  begin
    @(negedge clk); reset=0; valid=v; sample=s;
    @(posedge clk); #1;
    if(result_valid!==done || (done && average!==wanted))
      $fatal(1,"Wrong decimated sample or cadence");
  end
endtask''',
        '''
@(posedge clk); #1;
for(i=0;i<3;i=i+1) take(1,127,0,0);
take(0,0,0,0); take(1,127,1,127);
for(i=0;i<3;i=i+1) take(1,-128,0,0);
take(1,-128,1,-128);
take(1,-1,0,0); take(1,0,0,0); take(1,0,0,0); take(1,0,1,-1);'''),
}


def project(name, *, repaired=False):
    source, fault, declarations, exercise = LABS[name]
    if not repaired:
        if source.count(fault[0]) != 1:
            raise ValueError('The RTL lesson fault needs one exact target.')
        source = source.replace(*fault, 1)
    top = {'release': 'reset_release', 'gray': 'gray_pointer',
           'async_fifo': 'async_fifo', 'reset_epoch': 'async_fifo',
           'assertions': 'protocol_guard', 'coverage': 'coverage_bins',
           'mutation': 'regression_contract'}.get(name, name)
    return make_project(name, top, source, declarations, exercise, 'ext_')


def make_project(name, top, source, declarations, exercise, prefix, *, waveform_scope='lab_tb'):
    design = example('empty')
    design['name'] = f'Student lab · {name.replace("_", " ")}'
    design['cells'][0]['digital'] = dict(
        version=1, top=top, testbench='lab_tb', include_dirs=['.'], defines={},
        waveform='wave.vcd', timeout=30, files=[
            dict(path=name+'.sv', role='rtl', text=source),
            dict(path='lab_tb.sv', role='testbench', text=f'''`timescale 1ns/1ps
module lab_tb;
{declarations}
initial begin
  $dumpfile("wave.vcd"); $dumpvars(0,{waveform_scope});
  {exercise}
  $display("STUDENT_CHECKS PASS {prefix}{name}");
  $finish;
end
initial begin #30000; $fatal(1,"Reference test timed out"); end
endmodule
'''),
        ])
    return validate(design)
