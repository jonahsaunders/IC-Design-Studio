`timescale 1ns/1ps
// SPDX-License-Identifier: GPL-3.0-or-later
module instrument_tb;
  reg clk = 0, rst_n = 0, sample_en = 0;
  reg signed [7:0] sample = 0;
  wire [79:0] bin_levels;
  wire frame_valid;
  spectrum_analyzer dut(clk, rst_n, sample_en, sample, bin_levels, frame_valid);
  always #5 clk = ~clk;

  function automatic integer level(input integer index);
    level = bin_levels[20*index+:20];
  endfunction

  task automatic reset;
    begin
      @(negedge clk); rst_n = 0; sample_en = 0;
      @(negedge clk); rst_n = 1;
    end
  endtask

  task automatic record(input string case_name, input integer a, b, c, d, phase, output reg exactly_one_frame);
    integer n;
    real angle;
    begin
      exactly_one_frame = 1;
      for (n = 0; n < 16; n = n + 1) begin
        @(negedge clk); sample_en = 0;
        @(posedge clk); #1;
        if (frame_valid !== 0) exactly_one_frame = 0;
        @(negedge clk); sample_en = 1;
        angle = 6.283185307179586 * (n + phase) / 16.0;
        sample = $rtoi(a*$sin(angle) + b*$sin(2*angle) + c*$sin(3*angle) + d*$sin(4*angle));
        @(posedge clk); #1;
        if (frame_valid !== (n == 15)) exactly_one_frame = 0;
      end
      @(negedge clk); sample_en = 0;
      $display("%s | bins 1-4: %0d %0d %0d %0d | sample cadence OK: %0b",
               case_name, level(0), level(1), level(2), level(3), exactly_one_frame);
    end
  endtask

  reg cadence;
  reg passed;
  initial begin
    $dumpfile("wave.vcd");
    $dumpvars(0, clk, rst_n, sample_en, sample, bin_levels, frame_valid);
    $dumpvars(0, dut);
    reset();
    record("Quiet bin 1", 12, 0, 0, 0, 0, cadence);
    if (cadence && level(0) > 10000 && level(0) < 14000 &&
        level(1) < 1500 && level(2) < 1500 && level(3) < 1500)
      $display("STUDENT_CHECKS PASS instrument_spectrum single");
    else $display("Quiet-tone check: expect one dominant first bin and a frame at sample 16.");

    record("Loud bin 3", 0, 0, 100, 0, 2, cadence);
    if (cadence && level(2) > 138000 && level(2) < 148000 &&
        level(0) < 2500 && level(1) < 2500 && level(3) < 2500)
      $display("STUDENT_CHECKS PASS instrument_spectrum overflow");
    else $display("Loud-tone check: inspect accumulator width if bin 3 is unexpectedly small.");

    record("Two tones", 0, 45, 0, 68, 3, cadence);
    passed = cadence && level(1) > 61000 && level(1) < 67000 &&
        level(3) > 65000 && level(3) < 72000 && level(0) < 2000 && level(2) < 2000;
    record("Silence after tones", 0, 0, 0, 0, 0, cadence);
    passed = passed && cadence && bin_levels === 80'd0;
    record("Tone before reset", 12, 0, 0, 0, 0, cadence);
    passed = passed && cadence && bin_levels !== 80'd0;
    reset();
    $display("After reset | bins 1-4: %0d %0d %0d %0d", level(0), level(1), level(2), level(3));
    if (passed && bin_levels === 80'd0 && frame_valid === 0)
      $display("STUDENT_CHECKS PASS instrument_spectrum two-tone");
    else $display("Two-tone check: verify both peaks and clear the previous levels with silence and reset.");
    $finish;
  end
  initial begin #20000; $fatal(1,"Spectrum bench clock budget exceeded"); end
endmodule
