`timescale 1ns/1ps
// SPDX-License-Identifier: GPL-3.0-or-later
module instrument_tb;
  reg clk = 0, rst_n = 0, tick = 0;
  reg signed [7:0] signal = 0;
  wire bit_out, valid;
  wire signed [8:0] sample;
  delta_sigma dut(clk, rst_n, tick, signal, bit_out, sample, valid);

  reg input_bit = 0;
  wire signed [8:0] box_sample;
  wire box_valid;
  delta_sigma_decimator box(clk, rst_n, tick, input_bit, box_sample, box_valid);
  always #5 clk = ~clk;

  task automatic reset;
    begin
      @(negedge clk); rst_n = 0; tick = 0;
      @(negedge clk); rst_n = 1;
    end
  endtask

  task automatic drive(input integer level, input reg box_bit);
    begin
      @(negedge clk); tick = 1; signal = level; input_bit = box_bit;
      @(posedge clk); #1;
    end
  endtask

  function automatic integer distance(input integer a, b);
    distance = a < b ? b - a : a - b;
  endfunction

  real re_bin [0:63], im_bin [0:63];
  task automatic fft64;
    integer i, j, k, span, half_span, start, partner;
    real angle, wr, wi, tr, ti;
    begin
      j = 0;
      for (i = 1; i < 64; i = i + 1) begin
        k = 32;
        while ((j & k) != 0) begin j = j ^ k; k = k >> 1; end
        j = j ^ k;
        if (i < j) begin
          tr = re_bin[i]; re_bin[i] = re_bin[j]; re_bin[j] = tr;
        end
      end
      for (span = 2; span <= 64; span = span * 2) begin
        half_span = span / 2;
        for (start = 0; start < 64; start = start + span) begin
          for (k = 0; k < half_span; k = k + 1) begin
            i = start + k; partner = i + half_span;
            angle = -6.283185307179586 * k / span;
            wr = $cos(angle); wi = $sin(angle);
            tr = wr*re_bin[partner] - wi*im_bin[partner];
            ti = wr*im_bin[partner] + wi*re_bin[partner];
            re_bin[partner] = re_bin[i] - tr; im_bin[partner] = im_bin[i] - ti;
            re_bin[i] = re_bin[i] + tr; im_bin[i] = im_bin[i] + ti;
          end
        end
      end
    end
  endtask

  integer i, ones, measured, requested;
  reg correct;
  real lower_band, upper_band, power;
  initial begin
    $dumpfile("wave.vcd");
    $dumpvars(0, clk, rst_n, tick, signal, bit_out, sample, valid, input_bit, box_sample, box_valid);
    $dumpvars(0, dut);
    reset();
    ones = 0;
    repeat (64) begin drive(64, 0); ones = ones + bit_out; end
    $display("Feedback at +64 codes | ones = %0d of 64", ones);
    correct = ones >= 47 && ones <= 49;
    reset();
    ones = 0;
    repeat (64) begin drive(-64, 0); ones = ones + bit_out; end
    $display("Feedback at -64 codes | ones = %0d of 64", ones);
    if (correct && ones >= 15 && ones <= 17)
      $display("STUDENT_CHECKS PASS instrument_delta-sigma feedback");
    else $display("Feedback check: compare positive and negative input densities with the DAC average.");

    reset();
    correct = 1;
    for (i = 0; i < 32; i = i + 1) begin
      drive(0, i == 31);
      if (box_valid !== (i == 31)) correct = 0;
      if (i == 14) begin
        @(negedge clk); tick = 0;
        repeat (3) begin
          @(posedge clk); #1;
          if (box_valid !== 0) correct = 0;
        end
      end
    end
    $display("Boxcar with a single final one | output = %0d codes", $signed(box_sample));
    correct = correct && box_sample === -9'sd120;
    repeat (32) drive(0, 1);
    $display("Boxcar with all ones | output = %0d codes", $signed(box_sample));
    correct = correct && box_valid === 1 && box_sample === 9'sd128;
    @(negedge clk); tick = 0;
    @(posedge clk); #1;
    correct = correct && box_valid === 0;
    reset();
    repeat (64) drive(53, 0);
    measured = $signed(sample);
    correct = correct && valid === 1 && distance(measured, 53) <= 8;
    $display("Held-out +53: recovered %0d", measured);
    reset();
    repeat (64) drive(-87, 0);
    measured = $signed(sample);
    $display("Held-out -87: recovered %0d", measured);
    if (correct && valid === 1 && distance(measured, -87) <= 8)
      $display("STUDENT_CHECKS PASS instrument_delta-sigma decimation");
    else $display("Decimation check: inspect the last bit, the sample strobe and signed output range.");

    reset();
    for (i = 0; i < 64; i = i + 1) begin
      requested = $rtoi(44.0 * $sin(6.283185307179586 * 3.0 * i / 64.0));
      drive(requested, 0);
      re_bin[i] = (bit_out ? 128.0 : -128.0) - requested;
      im_bin[i] = 0.0;
    end
    fft64();
    lower_band = 0.0; upper_band = 0.0;
    for (i = 1; i <= 32; i = i + 1) begin
      power = (re_bin[i]*re_bin[i] + im_bin[i]*im_bin[i]) / (64.0 * 64.0);
      $display("Quantization error FFT bin %0d power %0.3f", i, power);
      if (i <= 8) lower_band = lower_band + power;
      if (i >= 24 && i < 32) upper_band = upper_band + power;
    end
    $display("Quantization error power (codes squared) | bins 1-8 = %0.3f | bins 24-31 = %0.3f",
             lower_band, upper_band);
    if (upper_band > 500.0 && upper_band > 4.0 * lower_band)
      $display("STUDENT_CHECKS PASS instrument_delta-sigma spectrum");
    else $display("Noise-shaping check: compare upper and lower error band power after repairing the feedback sign.");
    $finish;
  end
  initial begin #20000; $fatal(1,"Delta-sigma bench clock budget exceeded"); end
endmodule
