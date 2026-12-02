`timescale 1ns/1ps
// SPDX-License-Identifier: GPL-3.0-or-later
module instrument_tb;
  reg clk = 0, rst_n = 0, tick = 0;
  reg [7:0] voltage = 0;
  wire raw_level, stable, pressed;
  integer events = 0;
  reg correct;
  button_schmitt front_end(clk, rst_n, tick, voltage, raw_level);
  button_debounce clean(clk, rst_n, tick, raw_level, stable, pressed);
  always #5 clk = ~clk;
  always @(negedge clk) begin
    if (!rst_n) events = 0;
    else if (pressed) events = events + 1;
  end

  task automatic reset;
    begin
      @(negedge clk); #1; rst_n = 0; tick = 0; voltage = 0;
      repeat (2) @(negedge clk);
      #1; rst_n = 1;
    end
  endtask

  task automatic drive(input [7:0] code);
    begin
      @(negedge clk); #1; voltage = code; tick = 1;
      @(negedge clk); #1; tick = 0;
      @(posedge clk); #1;
      if (pressed !== 0) $fatal(1,"The press event must be one clock wide");
    end
  endtask

  initial begin
    $dumpfile("wave.vcd"); $dumpvars(2, instrument_tb);
    reset();
    drive(130); correct = raw_level === 0;
    drive(162); correct = correct && raw_level === 1;
    drive(120); correct = correct && raw_level === 1;
    drive(91);  correct = correct && raw_level === 1;
    drive(90);  correct = correct && raw_level === 0;
    if (correct) $display("STUDENT_CHECKS PASS instrument_button hysteresis");

    reset();
    drive(230); drive(12); drive(220); drive(14); drive(210); drive(9);
    correct = events == 0;
    repeat (7) drive(218);
    correct = correct && events == 1 && stable === 1;
    repeat (7) drive(8);
    correct = correct && events == 1 && stable === 0;

    repeat (24) drive(235);
    correct = correct && events == 2 && stable === 1;
    drive(15); drive(230); drive(10); drive(221); drive(15); drive(226);
    correct = correct && events == 2 && stable === 1;
    repeat (7) drive(0);
    correct = correct && events == 2 && stable === 0;
    repeat (6) drive(188);
    if (correct && events == 3 && stable === 1)
      $display("STUDENT_CHECKS PASS instrument_button one-move");
    $finish;
  end
  initial begin #20000; $fatal(1,"Button bench clock budget exceeded"); end
endmodule
