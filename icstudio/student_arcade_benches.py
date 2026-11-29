"""Short, game-clock VGA regressions. No full raster or framebuffer is simulated."""

HEADER = '''
module arcade_tb;
  reg clk=0,rst_n=0,step=0;
  reg [7:0] buttons=0, video_inputs=0;
  reg [3:0] tx=0,ty=0;
  wire [3:0] tile,score;
  wire won,tone;
  wire [7:0] video,aux,aux_oe;
  integer i,j;
  arcade_game dut(clk,rst_n,step,buttons,tx,ty,tile,score,won,tone);
  arcade_video screen(clk,rst_n,1'b1,video_inputs,8'd0,video,aux,aux_oe);
  always #5 clk=~clk;

  task reset_game;
    begin
      @(negedge clk); rst_n=0; step=0; buttons=0; video_inputs=0;
      @(posedge clk); #1;
      @(negedge clk); rst_n=1;
    end
  endtask

  task tick(input [7:0] keys);
    begin
      @(negedge clk); buttons=keys; step=1;
      @(posedge clk); #1;
      step=0;
    end
  endtask

  task gamepad_contract;
    reg [23:0] word;
    integer bit_index;
    begin
      // Both players: left/up A plus down B. PMOD transmits bit 0 first.
      word=(24'd1<<5)|(24'd1<<16)|(24'd1<<18)|(24'd1<<20);
      for(bit_index=0;bit_index<24;bit_index=bit_index+1) begin
        @(negedge clk); video_inputs={1'b0,word[bit_index],1'b0,5'd0};
        repeat(4) @(negedge clk);
        video_inputs[5]=1;
        repeat(4) @(negedge clk);
      end
      @(negedge clk); video_inputs=8'h10;
      repeat(5) @(negedge clk);
      if(screen.buttons!==8'h95) $fatal(1,"Gamepad mapping expected 95, got %h (received %h)",screen.buttons,screen.controls.received);
      video_inputs=0;
    end
  endtask

  task video_contract;
    begin
      force screen.py=10'd100;
      force screen.px=10'd655; #1;
      if(video[7]!==1) $fatal(1,"Horizontal porch/sync boundary failed");
      force screen.px=10'd656; #1;
      if(video[7]!==0 || (video & 8'h77)!==0) $fatal(1,"Horizontal sync and blanking failed");
      force screen.px=10'd752; #1;
      if(video[7]!==1) $fatal(1,"Horizontal sync width failed");
      force screen.py=10'd490; #1;
      if(video[3]!==0) $fatal(1,"Vertical sync failed");
      force screen.py=10'd492; #1;
      if(video[3]!==1) $fatal(1,"Vertical sync width failed");
      release screen.px; release screen.py;
    end
  endtask
'''

# Every exercise sets ok and is evaluated in its own reset epoch. A later
# unfinished milestone never discards the earlier markers from the same run.
CHECKS = {
    'switchyard_signals': ('', (
        '''
tx=10; ty=3; #1; ok=tile===1;
tx=14; ty=8; #1; ok=ok&&(tile===11);''',
        '''
tick(0);
ok=(dut.red_x===2)&&(dut.blue_x===2);''',
        '''
dut.red_x=6; dut.blue_x=2;
tick(8'h02);
ok=(dut.red_x===7)&&(dut.red_upper===0);
tick(8'h01);
ok=ok&&(dut.red_x===8)&&(dut.red_y===8);''',
        '''
dut.red_x=6; dut.blue_x=6;
tick(8'h01);
ok=(dut.red_x===7)&&(dut.blue_x===6);
tick(8'h02);
ok=ok&&(dut.red_x===8)&&(dut.blue_x===6);
tick(8'h02);
ok=ok&&(dut.blue_x===7)&&(dut.blue_upper===0);
dut.red_x=14; dut.blue_x=14; dut.red_upper=1; dut.blue_upper=0;
dut.score=3; tick(0);
ok=ok&&(won===1)&&(score===4);''',
    )),
    'mirror_relay': ('', (
        '''
tx=1; ty=6; #1; ok=tile===2;
tx=8; ty=3; #1; ok=ok&&(tile===8);''',
        '''
dut.cx=2; dut.mirrors=4'b0101;
tick(8'h10); repeat(3) tick(0);
ok=(dut.beam_x===4)&&(dut.beam_y===6)&&(dut.direction===3);''',
        '''
dut.cx=2; dut.mirrors=4'b0101;
tick(8'h10); repeat(25) tick(0);
ok=(dut.received===2'b11)&&(score===2)&&(won===1);''',
        '''
dut.beam=1; dut.visited[388]=1;
tick(0);
ok=(dut.beam===0)&&(score===0);
dut.beam=1; dut.age=47; dut.visited=0;
tick(0);
ok=ok&&(dut.beam===0);
dut.split=1; dut.split_y=2;
tick(0);
ok=ok&&(score===1)&&(dut.received===2'b10);
dut.split=1; dut.split_y=2;
tick(0);
ok=ok&&(score===1)&&(dut.received===2'b10);''',
    )),
    'tide_gates': ('''
function integer volume(input [47:0] a,b);
  integer col;
  begin
    volume=0;
    for(col=0;col<16;col=col+1) volume=volume+a[col*3+:3]+b[col*3+:3];
  end
endfunction
''', (
        '''
tx=1; ty=4; #1;
ok=(tile===2)&&(dut.north[5:3]===7)&&(dut.south[5:3]===7);''',
        '''
tick(0);
ok=(dut.north[5:3]===6)&&(dut.north[8:6]===1)&&(volume(dut.north,dut.south)==14);''',
        '''
dut.north=0; dut.south=0;
dut.north[23:21]=1; dut.south[23:21]=1;
tick(8'h08);
ok=(dut.north[23:21]===1)&&(dut.south[26:24]===1);
dut.south=0; dut.south[41:39]=1; dut.south[44:42]=7;
tick(8'h08);
ok=ok&&(dut.south[44:42]===7)&&(dut.south[41:39]===1);''',
        '''
repeat(26) tick(8'h04);
ok=(dut.north[44:42]>=5)&&(dut.south[44:42]==0)&&(won===0);
repeat(27) tick(8'h08);
ok=ok&&(won===1)&&(volume(dut.north,dut.south)==14);
i=dut.tide; repeat(5) tick(0);
ok=ok&&(dut.tide==i);''',
    )),
    'orbital_salvage': ('', (
        '''
repeat(3) tick(8'h02);
ok=(dut.vx===3)&&(dut.xpos===22);''',
        '''
tx=2; ty=2; #1; ok=tile===2;
tx=10; ty=6; #1; ok=ok&&(tile===8);''',
        '''
dut.xpos=80; dut.ypos=48; dut.vx=4; dut.cargo_v=0;
tick(8'h10);
ok=(dut.attached===0);
tick(0);
dut.xpos=dut.cargo_x; dut.ypos=dut.cargo_y; dut.vx=0;
tick(8'h10);
ok=ok&&(dut.attached===1);''',
        '''
dut.attached=1; dut.xpos=16; dut.ypos=16;
tick(0); tick(0);
ok=(dut.attached===0)&&(score===1)&&(dut.cargo_x>16);''',
    )),
    'lantern_rescue': ('', (
        '''
tx=7; ty=4; #1; ok=tile===1;
tx=1; ty=1; #1; ok=ok&&(tile===2);''',
        '''
dut.lamp=1; tx=4; ty=2; #1; ok=tile===11;
tx=0; ty=1; #1; ok=ok&&(tile===15);
dut.x=6; dut.y=4; tx=8; ty=4; #1; ok=ok&&(tile===15);''',
        '''
dut.lamp=1; tick(0);
ok=(dut.revealed===3'b001);
tx=4; ty=2; #1; ok=ok&&(tile===8);''',
        '''
dut.x=2; dut.y=1; dut.lamp=1; dut.battery=4; dut.carrying=1;
tick(0); ok=dut.battery===3;
tick(8'h01);
ok=ok&&(dut.battery===48)&&(score===1)&&(dut.rescued===1)&&(dut.carrying===0);
tick(0); ok=ok&&(score===1);''',
    )),
    'color_foundry': ('''
reg [3:0] first_pass [0:4];
function integer in_flight(input [15:0] data);
  integer part_index;
  begin
    in_flight=0;
    for(part_index=0;part_index<8;part_index=part_index+1)
      if(data[part_index*2+:2]!=0) in_flight=in_flight+1;
  end
endfunction
''', (
        '''
dut.belt[5:4]=2; tx=4; ty=5; #1;
ok=(tile===2);''',
        '''
for(i=0;i<5;i=i+1) begin tick(0); first_pass[i]=dut.seed; end
ok=(first_pass[0]===2)&&(first_pass[1]===4)&&(first_pass[2]===9);
reset_game();
for(i=0;i<5;i=i+1) begin tick(0); ok=ok&&(dut.seed===first_pass[i]); end''',
        '''
dut.belt[5:4]=1; dut.belt[7:6]=3;
tick(8'h10);
ok=(dut.belt[9:8]===3)&&(dut.belt[7:6]===0)&&(dut.combined===1);
tick(8'h10); ok=ok&&(dut.combined===1);''',
        '''
dut.belt=0; dut.belt[15:14]=3; dut.belt[7:6]=2; dut.belt[3:2]=1; dut.spawned=3;
tick(0);
ok=(dut.jam===1)&&(dut.spawned===3)&&(dut.shipped===0)&&(dut.belt[15:14]===3);
tick(8'h01);
ok=ok&&(dut.shipped===1)&&(score===1)
      &&(dut.spawned==dut.shipped+dut.combined+in_flight(dut.belt));''',
    )),
    'twin_lift': ('', (
        '''
video_inputs=8'h84; repeat(3) @(posedge clk); #1;
ok=(screen.buttons===8'h84);
tx=4; ty=9; #1; ok=ok&&(tile===2);
tick(8'h80);
ok=ok&&(dut.left_y===9)&&(dut.right_y===3);''',
        '''
repeat(3) tick(8'h84);
ok=(dut.left_y===6)&&(dut.right_y===5);
dut.left_y=9; dut.right_y=2; tick(8'h48);
ok=ok&&(dut.left_y===9)&&(dut.right_y===2);''',
        '''
dut.left_y=6; dut.right_y=4; tick(8'h94);
ok=(dut.left_y===5)&&(dut.right_y===5)&&(dut.owner===2);
tick(8'h10); ok=ok&&(dut.owner===2)&&(score===0);''',
        '''
dut.owner=2; dut.left_y=5; dut.right_y=3;
tick(8'h40); tick(8'h40);
ok=(score===1)&&(dut.owner===0);
dut.left_y=9; tick(0);
ok=ok&&(dut.owner===1)&&(score===1);''',
    )),
    'echo_garden': ('', (
        '''
tx=9; ty=6; #1; ok=tile===5;
repeat(12) tick(0);
tx=3; ty=6; #1; ok=ok&&(tile===5)&&(dut.cue_index===1);''',
        '''
dut.state=1; dut.age=12;
tick(8'h04);
ok=(score===1)&&(dut.answer_index===1);
repeat(11) tick(8'h04);
ok=ok&&(dut.answer_index===1)&&(score===1);''',
        '''
dut.state=1; dut.age=9; tick(8'h04);
ok=(dut.judgement===1)&&(score===0);
reset_game(); dut.state=1; dut.age=10; tick(8'h04);
ok=ok&&(dut.judgement===2)&&(score===1);
reset_game(); dut.state=1; dut.age=14; tick(8'h04);
ok=ok&&(dut.judgement===2)&&(score===1);
reset_game(); dut.state=1; dut.age=15; tick(8'h04);
ok=ok&&(dut.judgement===3)&&(score===0);''',
        '''
dut.state=2; dut.score=4; #1; ok=(won===1)&&(tone===0);
tick(8'h10);
ok=ok&&(score===0)&&(dut.cue_index===0)&&(dut.state===0)&&(tone===0);
tick(8'h40); ok=ok&&(tone===1);
tick(0); ok=ok&&(tone===0);''',
    )),
}


def source(game, checks):
    declarations, scenarios = CHECKS[game]
    cases = []
    for checkpoint, scenario in zip(checks, scenarios, strict=True):
        cases.append(f'''    reset_game();
{scenario}
    if(ok) $display("STUDENT_CHECKS PASS {game} {checkpoint}");
    else $display("STUDENT_CHECKS FAIL {game} {checkpoint}");''')
    tests = '\n'.join(cases)
    return f'''`timescale 1ns/1ps
{HEADER}
{declarations}
  reg ok;
  initial begin
    $dumpfile("wave.vcd");
    $dumpvars(1,arcade_tb);
    $dumpvars(1,dut);
    reset_game();
    video_contract();
    gamepad_contract();
{tests}
    $finish;
  end
  initial begin #15000; $fatal(1,"Arcade regression exceeded its clock budget"); end
endmodule
'''
