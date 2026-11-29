// SPDX-License-Identifier: GPL-3.0-or-later
// Lift A uses bits 2/3. Lift B uses bits 6/7. Action transfers aligned cargo.
module arcade_game(input wire clk,rst_n,step,input wire [7:0] buttons,
    input wire [3:0] tx,ty,output reg [3:0] tile,score,
    output wire won,tone);
  reg [3:0] left_y,right_y,left_next,right_next;
  reg [1:0] owner;
  reg [7:0] previous;
  wire action=buttons[4]&&!previous[4];
  wire on_bridge=left_next==5&&right_next==5;
  assign won=score>=3;
  assign tone=1'b0;

  function [3:0] move(input [3:0] current,input up,down);
    begin
      move=current;
      if(up&&!down&&current>2) move=current-1'b1;
      if(down&&!up&&current<9) move=current+1'b1;
    end
  endfunction

  always @* begin
    left_next=move(left_y,buttons[2],buttons[3]);
    right_next=move(right_y,buttons[6],buttons[7]);
  end

  always @(posedge clk) begin
    if(!rst_n) begin left_y<=9; right_y<=2; owner<=1; previous<=0; score<=0; end
    else if(step&&!won) begin
      previous<=buttons; left_y<=left_next; right_y<=right_next;
      if(owner==1&&on_bridge&&action) owner<=2;
      else if(owner==2&&right_next==2) begin owner<=0; score<=score+1'b1; end
      else if(owner==0&&left_next==9) owner<=1;
    end
  end

  always @* begin
    tile=0;
    if((tx==4||tx==11)&&ty>=2&&ty<=9) tile=1;
    if(ty==5&&tx>=4&&tx<=11) tile=9;
    if(tx==11&&ty==2) tile=4;
    if(tx==4&&ty==left_y) tile=2;
    if(tx==11&&ty==right_y) tile=6;
    if((owner==1&&tx==5&&ty==left_y)||(owner==2&&tx==10&&ty==right_y)) tile=8;
  end
endmodule
