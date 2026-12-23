"""Bounded independent benches for the cumulative systems workshops."""

BASE = '''
module workshop_tb;
  reg clk=0,rst_n=0;
  reg ok;
  integer i,j;
  always #5 clk=~clk;
  task cycle;
    begin @(posedge clk); #1; @(negedge clk); end
  endtask
'''


CHECKS = {
    'scope': ('''
reg arm=0,sample_en=0;
reg [7:0] sample=0,ea=0,eb=0,ca=0,cb=0;
reg [5:0] address_a=0,address_b=1,cursor_a=0,cursor_b=0,ia=0,ib=0;
wire [7:0] a,b,va,vb,low,high;
wire frozen,triggered;
wire [15:0] width_samples,delta;
scope_capture dut(clk,rst_n,arm,sample_en,sample,8'd128,address_a,address_b,
                  cursor_a,cursor_b,a,b,va,vb,frozen,triggered);
scope_envelope envelope(ea,eb,low,high);
scope_cursors cursors(ia,ib,ca,cb,width_samples,delta);
task init;
  begin rst_n=0; arm=0; sample_en=0; sample=0; address_a=0; address_b=1;
        cursor_a=0; cursor_b=0; cycle(); rst_n=1; end
endtask
task record(input [7:0] value);
  begin sample=value; sample_en=1; cycle(); sample_en=0; end
endtask
''', (
        '''
sample=8'h99; cycle();
ok=(dut.count===0);
record(8'h23); record(8'h92);
ok=ok&&(a===8'h23)&&(b===8'h92)&&(dut.count===2);
cursor_a=1; #1; ok=ok&&(va===8'h92);''',
        '''
repeat(32) record(8'd70);
ok=(!triggered&&!frozen);
record(8'd128);
ok=ok&&triggered&&!frozen;
repeat(30) record(8'd111);
ok=ok&&!frozen;
record(8'd112);
ok=ok&&frozen;
address_a=32; address_b=63; #1;
ok=ok&&(a===128)&&(b===112);
record(8'd77); ok=ok&&(b===112);''',
        '''
ea=20; eb=240; #1;
ok=(low===20)&&(high===240);
ea=240; eb=20; #1;
ok=ok&&(low===20)&&(high===240);''',
        '''
ia=9; ib=3; ca=220; cb=20; #1;
ok=(width_samples===6)&&(delta===200);
ia=3; ib=9; ca=20; cb=220; #1;
ok=ok&&(width_samples===6)&&(delta===200);''',
    )),
    'tiles': ('''
reg commit_request=0,blank=0,map_write=0,color_write=0,sprite_enable=0,sprite_b_enable=0;
reg [7:0] map_address=0;
reg [3:0] map_value=0,color_index=0,sprite_x=0,sprite_y=0,sprite_color=0;
reg [3:0] sprite_b_x=0,sprite_b_y=0,sprite_b_color=0,tile_x=2,tile_y=3;
reg [5:0] color_value=0;
wire [5:0] pixel;
wire [3:0] ax,ay,bx,by,_,score,red_x,red_y,blue_x,blue_y;
wire won,tone;
reg move=0;
tile_engine dut(.*);
arcade_game train(clk,rst_n,move,8'd0,4'd0,4'd0,_,score,won,tone,red_x,red_y,blue_x,blue_y);
track_sprites adapter(red_x,red_y,blue_x,blue_y,ax,ay,bx,by);
task init;
  begin rst_n=0; commit_request=0; blank=0; map_write=0; color_write=0;
        sprite_enable=0; sprite_b_enable=0; tile_x=2; tile_y=3; move=0;
        cycle(); rst_n=1; end
endtask
task paint(input [7:0] address, input [3:0] value);
  begin map_write=1; map_address=address; map_value=value; cycle(); map_write=0; end
endtask
task publish;
  begin blank=1; commit_request=1; cycle(); blank=0; commit_request=0; end
endtask
''', (
        '''
paint(8'd50,4'd5);
color_write=1; color_index=5; color_value=6'd33; cycle(); color_write=0;
publish();
ok=pixel===33;''',
        '''
paint(8'd50,4'd5);
sprite_enable=1; sprite_x=2; sprite_y=3; sprite_color=3;
sprite_b_enable=1; sprite_b_x=2; sprite_b_y=3; sprite_b_color=2;
publish();
ok=pixel===49;
sprite_enable=0; publish(); ok=ok&&(pixel===15);
sprite_b_enable=0; publish(); ok=ok&&(pixel===60);''',
        '''
paint(8'd50,4'd1); publish(); ok=pixel===22;
paint(8'd50,4'd5); paint(8'd51,4'd8); commit_request=1; cycle(); commit_request=0;
ok=ok&&(pixel===22);
blank=1; cycle(); blank=0; ok=ok&&(pixel===60);
tile_x=3; #1; ok=ok&&(pixel===56);''',
        '''
move=1; cycle(); move=0;
ok=(ax===2)&&(ay===3)&&(bx===2)&&(by===8);
move=1; repeat(5) cycle(); move=0;
ok=ok&&(ax===7)&&(ay===5)&&(bx===6)&&(by===8);''',
    )),
    'editor': ('''
reg paint=0,save=0,tx_take=0,rx_valid=0,launch=0,step=0,serial_valid=0;
reg [4:0] address=0;
reg [2:0] value=0;
reg [7:0] rx_byte=0;
reg [7:0] packet [0:33];
wire [95:0] board;
wire tx_valid,accepted,rejected,live,hit,serial_take,pin,serial_received;
wire [7:0] tx_byte,serial_result;
wire [4:0] position;
level_editor dut(.*);
level_ray ray(clk,rst_n,launch,step,board,position,live,hit);
workshop_uart #(.BIT_TICKS(16)) uart(clk,rst_n,pin,serial_valid,8'hb2,
    serial_take,pin,serial_received,serial_result);
task init;
  begin rst_n=0; paint=0; save=0; tx_take=0; rx_valid=0; launch=0; step=0; serial_valid=0;
        cycle(); rst_n=1; end
endtask
task draw(input [4:0] at_tile,input [2:0] kind);
  begin address=at_tile; value=kind; paint=1; cycle(); paint=0; end
endtask
task receive(input [7:0] data);
  begin rx_byte=data; rx_valid=1; cycle(); rx_valid=0; end
endtask
''', (
        '''
draw(7,2);
ok=(board[23:21]===2)&&(board[2:0]===0)&&(board[26:24]===3);''',
        '''
draw(7,3); save=1; cycle(); save=0;
ok=(rejected===1)&&(tx_valid===0);
draw(7,0); save=1; cycle(); save=0;
ok=ok&&(tx_valid===1);''',
        '''
save=1; cycle(); save=0;
ok=tx_valid;
for(i=0;i<34;i=i+1) begin packet[i]=tx_byte; tx_take=1; cycle(); end
tx_take=0;
ok=ok&&(packet[0]===8'ha6)&&(tx_valid===0);
draw(7,2);
for(i=0;i<33;i=i+1) receive(packet[i]);
receive(packet[33]^8'h01);
ok=ok&&(rejected===1)&&(board[23:21]===2);
for(i=0;i<34;i=i+1) receive(packet[i]);
ok=ok&&(accepted===1)&&(board[23:21]===0);
receive(8'ha6);
dut.rx_idle=14'h3fff; cycle(); ok=ok&&(rejected===1)&&(board[23:21]===0);
serial_valid=1; cycle(); serial_valid=0;
wait(serial_received); #1;
ok=ok&&(serial_result===8'hb2);
@(negedge clk);''',
        '''
launch=1; cycle(); launch=0; step=1;
repeat(5) cycle();
ok=(position===3)&&(hit===1)&&(live===0);
draw(11,0); launch=1; cycle(); launch=0;
repeat(9) cycle();
ok=ok&&(hit===0)&&(live===0);''',
    )),
    'audio': ('''
reg tick=0,reset_note=0,gate=0,cue=0;
reg [15:0] increment=0;
reg signed [8:0] va=0,vb=0;
reg [1:0] pad=0;
wire [15:0] phase;
wire square,onset;
wire [6:0] level;
wire [7:0] sample;
wire [1:0] note;
tune_phase oscillator(clk,rst_n,tick,reset_note,increment,phase,square);
tune_envelope envelope(clk,rst_n,tick,gate,level);
tune_mixer mixer(va,vb,sample);
tune_sync sync_notes(clk,rst_n,cue,pad,note,onset);
task init;
  begin rst_n=0; tick=0; cue=0; gate=0; reset_note=0; cycle(); rst_n=1; end
endtask
''', (
        '''
tick=1; increment=16'h4000; cycle();
ok=(phase===16'h4000)&&(square===0);
cycle(); ok=ok&&(phase===16'h8000)&&(square===1);
reset_note=1; cycle(); ok=ok&&(phase===0);''',
        '''
tick=1; gate=1;
repeat(20) cycle(); ok=level===127;
gate=0; cycle(); ok=ok&&(level===123);
repeat(40) cycle(); ok=ok&&(level===0);''',
        '''
va=100; vb=80; #1; ok=sample===255;
va=-100; vb=-100; #1; ok=ok&&(sample===0);
va=32; vb=-16; #1; ok=ok&&(sample===144);''',
        '''
pad=2; cue=1; #1; ok=onset===1;
cycle(); ok=ok&&(note===2)&&(onset===0);
pad=3; cycle(); ok=ok&&(note===2);
cue=0; cycle(); cue=1; cycle();
ok=ok&&(note===3)&&(onset===0);''',
    )),
    'dma': ('''
reg start=0,sample_valid=0,take=0,clear_overrun=0;
reg [3:0] base=0,length_minus_one=0,watermark=0;
reg [7:0] sample=0;
wire active,config_error,overrun,irq,sample_ready,readable,write_en;
wire [3:0] write_addr;
wire [7:0] write_data,read_data,dropped;
wire [4:0] used;
sensor_dma dut(.*);
task init;
  begin rst_n=0; start=0; sample_valid=0; take=0; clear_overrun=0; cycle(); rst_n=1; end
endtask
task setup(input [3:0] address,length,irq_level);
  begin start=1; base=address; length_minus_one=length; watermark=irq_level; cycle(); start=0; end
endtask
task send(input [7:0] value);
  begin sample_valid=1; sample=value; cycle(); sample_valid=0; end
endtask
task get;
  begin take=1; cycle(); take=0; end
endtask
''', (
        '''
setup(14,2,1);
ok=(active===0)&&(config_error===1);
setup(4,2,2);
sample=8'ha2; sample_valid=1; #1;
ok=ok&&(active===1)&&(config_error===0)&&(write_addr===4)&&(write_en===1)&&(write_data===8'ha2);''',
        '''
setup(4,2,0);
send(8'h11); send(8'h22); send(8'h33);
ok=(used===3)&&(read_data===8'h11)&&(write_addr===4);
get(); send(8'h44); ok=ok&&(read_data===8'h22)&&(used===3);
get(); ok=ok&&(read_data===8'h33);
get(); ok=ok&&(read_data===8'h44);
get(); ok=ok&&(readable===0);''',
        '''
setup(4,3,2);
send(1); ok=irq===0;
send(2); ok=ok&&(irq===1);
send(3); get(); ok=ok&&(irq===1);
get(); ok=ok&&(irq===0);''',
        '''
setup(4,1,1); send(8'h11); send(8'h22);
send(8'hf0); ok=(overrun===1)&&(dropped===1)&&(read_data===8'h11);
take=1; sample_valid=1; sample=8'h33; cycle(); take=0; sample_valid=0;
ok=ok&&(used===2)&&(read_data===8'h22);
clear_overrun=1; cycle(); clear_overrun=0;
ok=ok&&(overrun===0)&&(dropped===0);
get(); ok=ok&&(read_data===8'h33);''',
    )),
}


def source(game, checkpoints):
    declarations, scenarios = CHECKS[game]
    tests = '\n'.join(f'''    init();
{scenario}
    if(ok) $display("STUDENT_CHECKS PASS workshop_{game} {checkpoint}");
    else $display("STUDENT_CHECKS FAIL workshop_{game} {checkpoint}");'''
                      for checkpoint, scenario in zip(checkpoints, scenarios, strict=True))
    return f'''`timescale 1ns/1ps
{BASE}
{declarations}
  initial begin
    $dumpfile("wave.vcd");
    $dumpvars(2,workshop_tb);
    @(negedge clk);
{tests}
    $finish;
  end
  initial begin #20000; $fatal(1,"Workshop regression exceeded its clock budget"); end
endmodule
'''
