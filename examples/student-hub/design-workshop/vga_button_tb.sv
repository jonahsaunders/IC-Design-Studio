`timescale 1ns/1ps
// SPDX-License-Identifier: GPL-3.0-or-later
module instrument_tb;
  reg clk = 0, rst_n = 0, tick = 0;
  reg [7:0] voltage = 0;
  wire raw_level, stable, pressed;
  integer events = 0;
  reg correct, timing_passed;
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
    drive(120); correct = raw_level === 0;
    $display("Voltage 120 approached from below | raw_level = %0b", raw_level);
    drive(159); correct = correct && raw_level === 0;
    drive(160); correct = correct && raw_level === 1;
    drive(120); correct = correct && raw_level === 1;
    $display("Voltage 120 approached from above | raw_level = %0b", raw_level);
    drive(91);  correct = correct && raw_level === 1;
    drive(90);  correct = correct && raw_level === 0;
    if (correct) $display("STUDENT_CHECKS PASS instrument_button hysteresis");
    else $display("Hysteresis check: inspect both boundaries and the retained state at code 120.");

    // The qualifier receives the detector value from the previous sample.
    reset();
    drive(220);
    repeat (3) drive(220);
    timing_passed = events == 0 && stable === 0;
    $display("Qualifier after 3 high samples | stable = %0b | press events = %0d", stable, events);
    drive(220);
    timing_passed = timing_passed && events == 1 && stable === 1;
    $display("Qualifier after 4 high samples | stable = %0b | press events = %0d", stable, events);
    drive(15);
    repeat (3) drive(15);
    timing_passed = timing_passed && events == 1 && stable === 1;
    drive(15);
    timing_passed = timing_passed && events == 1 && stable === 0;
    $display("Qualifier after 4 low samples | stable = %0b | press events = %0d", stable, events);

    reset();
    drive(230); drive(12); drive(220); drive(14); drive(210); drive(9);
    correct = events == 0;
    repeat (7) drive(218);
    correct = correct && events == 1 && stable === 1;
    repeat (7) drive(8);
    correct = correct && events == 1 && stable === 0;

    repeat (24) drive(235);
    correct = correct && events == 2 && stable === 1;
    $display("After tap and long hold | total press events = %0d", events);
    drive(15); drive(230); drive(10); drive(221); drive(15); drive(226);
    correct = correct && events == 2 && stable === 1;
    repeat (7) drive(0);
    correct = correct && events == 2 && stable === 0;
    $display("After noisy release | total press events = %0d", events);
    repeat (6) drive(188);
    $display("After pressing again | total press events = %0d", events);
    if (timing_passed && correct && events == 3 && stable === 1)
      $display("STUDENT_CHECKS PASS instrument_button one-move");
    else $display("Debounce check: inspect the fourth accepted sample and the event totals.");
    $finish;
  end
  initial begin #20000; $fatal(1,"Button bench clock budget exceeded"); end
endmodule
