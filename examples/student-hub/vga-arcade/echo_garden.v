// SPDX-License-Identifier: GPL-3.0-or-later
// Watch the four cues, then respond on the directional pads in their time windows.
module arcade_game(input wire clk,rst_n,step,input wire [7:0] buttons,
    input wire [3:0] tx,ty,output reg [3:0] tile,score,
    output wire won,tone);
  localparam LISTEN=2'd0, ANSWER=2'd1, FINISHED=2'd2;
  reg [1:0] state,cue_index,answer_index;
  reg [4:0] age;
  reg [7:0] previous;
  reg [2:0] judgement;
  wire [3:0] keys=buttons[3:0]&~previous[3:0];
  wire replay=buttons[4]&&!previous[4];
  wire cue_active=state==LISTEN&&age<5;
  wire [4:0] target=12;
  wire in_window=age>=target-2&&age<=target+2;
  assign won=state==FINISHED&&score==4;
  assign tone=cue_active&&buttons[6];

  function [1:0] cue(input [1:0] index);
    case(index)
      0: cue=2; 1: cue=0; 2: cue=3; default: cue=1;
    endcase
  endfunction

  function [3:0] pad_column(input [1:0] index);
    case(index)
      0: pad_column=3; 1: pad_column=6; 2: pad_column=9; default: pad_column=12;
    endcase
  endfunction

  always @(posedge clk) begin
    if(!rst_n) begin
      state<=LISTEN; cue_index<=0; answer_index<=0; age<=0;
      previous<=0; score<=0; judgement<=0;
    end else if(step) begin
      previous<=buttons;
      if(replay) begin
        state<=LISTEN; cue_index<=0; answer_index<=0; age<=0; score<=0; judgement<=0;
      end else if(state==LISTEN) begin
        if(age==11) begin
          age<=0;
          if(cue_index==3) state<=ANSWER;
          else cue_index<=cue_index+1'b1;
        end else age<=age+1'b1;
      end else if(state==ANSWER) begin
        if(keys!=0 || age>target+2) begin
          if(keys==0 || age>target+2) judgement<=3;
          else if(age<target-2) judgement<=1;
          else if(in_window && keys==(4'b0001<<cue(answer_index))) begin
            judgement<=2; score<=score+1'b1;
          end else judgement<=4;
          age<=0;
          if(answer_index==3) state<=FINISHED;
          else answer_index<=answer_index+1'b1;
        end else age<=age+1'b1;
      end
    end
  end

  always @* begin
    tile=0;
    if(ty==6 && (tx==3||tx==6||tx==9||tx==12)) tile=cue_active&&tx==pad_column(cue(cue_index)) ? 5 : 1;
    if(ty==8 && state==ANSWER && tx<=age[3:0]) tile=in_window ? 4 : 11;
    if(ty==3&&tx>=6&&tx<=10) begin
      case(judgement)
        1: tile=8; 2: tile=4; 3: tile=3; 4: tile=6;
        default: tile=0;
      endcase
    end
  end
endmodule
