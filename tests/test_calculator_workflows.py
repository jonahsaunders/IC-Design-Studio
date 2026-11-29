import math
import unittest
from icstudio.wavecalc import evaluate,display_unit,plot_result,FUNCTIONS,Signal,ONE
from icstudio.wave_functions import SIGNATURES
from icstudio.calculator_templates import expand,validate


def transient(x,v,**extra):
    return dict(x=x,traces={'v':v},settings={'type':'tran'},**extra)


def scalar(expr,data):
    sig=evaluate(expr,data)
    if sig.x is not None:raise AssertionError('Expected a scalar')
    return sig.values[0]


class CalculatorWorkflows(unittest.TestCase):
    def test_piecewise_linear_statistics_and_window_endpoints(self):
        data=transient([0,.1,3],[0,.1,3])
        self.assertAlmostEqual(scalar('time_average(V("v"))',data),1.5)
        self.assertAlmostEqual(scalar('time_rms(V("v"))',data),math.sqrt(3))
        self.assertAlmostEqual(scalar('mean(V("v"))',data),3.1/3)
        self.assertEqual(evaluate('interval(V("v"), 0.2, 0.3)',data).x,[.2,.3])
        self.assertAlmostEqual(scalar('time_average(interval(V("v"), .2, .3))',data),.25)
        self.assertEqual(evaluate('resample(V("v"), 1)',data).x,[0,1,2,3])
        for fn,want in [('first',0),('median',.1),('argmin',0),('argmax',3)]:
            self.assertEqual(scalar(fn+'(V("v"))',data),want)
        self.assertAlmostEqual(scalar('percentile(V("v"),50)',data),.1)
        self.assertAlmostEqual(scalar('stddev(V("v"))**2',data),scalar('variance(V("v"))',data))
        symmetric=transient([0,1,2],[-1,0,1])
        self.assertEqual(scalar('skewness(V("v"))',symmetric),0)
        self.assertAlmostEqual(scalar('kurtosis(V("v"))',symmetric),1.5)

    def test_edge_direction_clock_sampling_and_eye(self):
        data=transient(list(range(13)),[0,1,1,0,0,1,1,0,0,1,1,0,0])
        data['traces']['clk']=list(data['traces']['v'])
        expected={'rise_time(V("v"),.1,.9,2)':.8,'fall_time(V("v"),.1,.9,2)':.8,
                  'period(V("v"),.5,2)':4,'frequency(V("v"),.5,-1)':.25,
                  'pulse_width(V("v"),.5,1)':2,'duty_cycle(V("v"),.5,1)':.5,
                  'edge_delay(V("v"),.5,2,V("v"),.5,-1)':2,
                  'eye_height(V("v"),2,.75,.5)':1,'eye_width(V("v"),2,.75,.5)':2}
        for expression,want in expected.items():
            with self.subTest(expression=expression):self.assertAlmostEqual(scalar(expression,data),want)
        for fn in ('period_error','time_error'):
            self.assertEqual(evaluate(fn+'(V("v"),.5,4)',data).values,[0,0])
        self.assertEqual(evaluate('sample_on(V("v"),V("clk"),.5,1)',data).values,[.5,.5,.5])
        with self.assertRaises(ValueError):evaluate('period(V("v"),.5,3)',data)

    def test_fft_adc_power_and_psd(self):
        n=256;k=7;fs=256
        v=[math.sin(2*math.pi*k*i/n)+.1*math.sin(2*math.pi*2*k*i/n)+.01*math.sin(2*math.pi*41*i/n) for i in range(n)]
        data=transient([i/fs for i in range(n)],v)
        for fn,want in [('thd_db',-20),('sfdr_db',20),('snr_db',40),('sndr_db',-10*math.log10(.0101)),
                        ('enob',(-10*math.log10(.0101)-1.76091259)/6.02059991)]:
            with self.subTest(fn=fn):self.assertAlmostEqual(scalar(fn+'(V("v"),7,3)',data),want,places=8)
        self.assertAlmostEqual(evaluate('spectrum(V("v"),"rectangular")',data).values[k],1)
        self.assertAlmostEqual(sum(evaluate('psd(V("v"),"rectangular")',data).values),sum(x*x for x in v)/n)
        for window in ('hann','hamming','blackman'):
            self.assertGreater(evaluate('spectrum(V("v"),"'+window+'")',data).values[k],.99)
        with self.assertRaisesRegex(ValueError,'bin'):evaluate('sndr_db(V("v"),7.1,3)',data)
        with self.assertRaisesRegex(ValueError,'uniform'):evaluate('fft(V("v"))',transient([0,1,3,4],[0,1,0,1]))

    def test_ac_margins_rf_and_operating_points(self):
        ac={'x':[10,100,1000],'settings':{'type':'ac'},'traces':{'v':[10,1,.1],'in':[1,1,1]},
            'phase':{'v':[-100,-135,-180],'in':[0,0,0]}}
        loop='(V("v")/V("in"))'
        for name,want in [('unity_frequency',100),('phase_margin',45),('gain_margin_db',20)]:
            self.assertAlmostEqual(scalar(name+'('+loop+')',ac),want)
        self.assertAlmostEqual(scalar('lowpass_bw('+loop+', 20)',ac),100)
        self.assertGreater(evaluate('group_delay('+loop+')',ac).values[0],0)
        rf={**ac,'rf_network':{'matrices':{'Z':{'Z11':[[5,2*math.pi*f*1e-6] for f in ac['x']]},
             'S':{'S11':[[.5,0]]*3},'Y':{'Y11':[[.1,0]]*3}}}}
        self.assertAlmostEqual(scalar('final(series_l(Z(1,1)))',rf),1e-6)
        self.assertAlmostEqual(scalar('final(series_c(Z(1,1)))',rf),-1/((2000*math.pi)**2*1e-6))
        self.assertAlmostEqual(scalar('final(series_q(Z(1,1)))',rf),2*math.pi*1000*1e-6/5)
        self.assertEqual(scalar('final(vswr(S(1,1)))',rf),3)
        self.assertAlmostEqual(scalar('final(return_loss(S(1,1)))',rf),-20*math.log10(.5))
        self.assertEqual(scalar('final(real(Y(1,1)))',rf),.1)
        with self.assertRaisesRegex(ValueError,'unavailable'):evaluate('S(3,1)',rf)
        op={**ac,'design_variables':{'CL':2e-14},'device_operating_point':{'X1/M1':{'gm':.001}}}
        self.assertEqual(scalar('VAR("CL")',op),2e-14)
        self.assertEqual(display_unit('OP("X1/M1","gm")',evaluate('OP("x1/m1","gm")',op)),'S')
        with self.assertRaisesRegex(ValueError,'unavailable'):evaluate('OP("x2/m1","gm")',op)

    def test_code_measurements_and_histogram(self):
        data=transient([0,1,2,3],[0,1,2.5,3])
        self.assertEqual(evaluate('dac_inl(V("v"))',data).values,[0,0,.5,0])
        self.assertEqual(evaluate('dac_dnl(V("v"))',data).values,[0,.5,-.5])
        self.assertEqual(evaluate('quantize(V("v"),0,3,2)',data).values,[0,1,3,3])
        self.assertEqual(evaluate('levels(quantize(V("v"),0,3,2),0,3,2)',data).values,[0,1,3,3])
        self.assertEqual(evaluate('logic_voltage(digitize(V("v"),1),0,1.8)',data).values,[0,1.8,1.8,1.8])
        self.assertEqual(evaluate('histogram(V("v"),2)',data).values,[2,2])
        self.assertEqual(plot_result(data,'histogram(V("v"),2)')['x_label'],'Signal amplitude')

    def test_exact_dft_inverse_even_odd_and_frequency_axis(self):
        for n in (7,12,16):
            with self.subTest(n=n):
                v=[2+math.sin(2*math.pi*i/n) for i in range(n)]
                data=transient([2+i*.1 for i in range(n)],v)
                dft=evaluate('dft(V("v"))',data)
                self.assertAlmostEqual(abs(dft.values[n//2+1]),.5)
                self.assertAlmostEqual(dft.values[n//2].real,2)
                self.assertEqual(plot_result(data,'real(dft(V("v")))')['settings']['type'],'fft')
                recovered=evaluate('idft(dft(V("v")),2)',data)
                for t,u,a,b in zip(recovered.x,data['x'],recovered.values,v):
                    self.assertAlmostEqual(t,u);self.assertAlmostEqual(abs(a-b),0)

    def test_coordinate_charts_preserve_order_and_clock_boundaries(self):
        from icstudio.calculator_charts import make_chart
        data=transient(list(range(9)),[0,1,1,0,0,1,1,0,0])
        data['traces']['clk']=[0,2,0,2,0,2,0,2,0]
        for mode in ('XY','Scatter'):
            chart=make_chart(data,mode,'V("v")','V("clk")')
            self.assertEqual(chart.series[0][:4],[(0,0),(2,1),(0,1),(2,0)])
        eye=make_chart(data,'External-clock eye','V("v")','V("clk")',level=1)
        self.assertEqual(len(eye.series),3)
        self.assertEqual(eye.series[0][0],(0,.5));self.assertEqual(eye.series[0][-1],(1,.5))
        self.assertEqual(len(make_chart(data,'Ideal-clock eye','V("v")',period=2).series),4)
        rf={**data,'rf_network':{'matrices':{'Z':{'Z11':[[50,0]]*9},'S':{'S11':[[0,.25]]*9}}}}
        self.assertEqual(make_chart(rf,'Smith','Z(1,1)').series[0][0],(0,0))
        self.assertEqual(make_chart(rf,'Polar','S(1,1)').series[0][0],(0,.25))
        with self.assertRaises(ValueError):make_chart(rf,'Smith','V("v")')

    def test_family_axes_and_envelope_on_adaptive_grids(self):
        from icstudio.calculator_family import coordinates,slices,family_chart
        records=[]
        for t in (27,85):
            for load in (1,2):
                x=[0,1,3] if load==1 else [0,2,3]
                coords=coordinates(dict(temperature=t,sweep='CL',sweep_value=load))
                records.append((str((t,load)),coords,transient(x,[v+load for v in x])))
        groups=slices(records,'variable CL');self.assertEqual(len(groups),2)
        chart,_=family_chart(next(iter(groups.values())),'max(V("v"))','Individual curves')
        self.assertEqual(chart.series,[[(1,4),(2,5)]])
        chart,_=family_chart(next(iter(groups.values())),'V("v")','Mean envelope')
        self.assertEqual(chart.series,[[(0,1.5),(1,2.5),(3,4.5)]])
        self.assertEqual(len(slices(records,'temperature')),2)

    def test_slew_transient_and_level_statistics(self):
        data=transient(list(range(13)),[0,1,1,0,0,1,1,0,0,1,1,0,0])
        self.assertAlmostEqual(scalar('slew_rate(V("v"),.1,.9,-1)',data),-1)
        self.assertEqual(scalar('integral(V("v"))',data),6)
        self.assertEqual(evaluate('moving_average(V("v"),2)',data).values[:3],[.5,1,.5])
        self.assertEqual(evaluate('shift_x(V("v"),.5)',data).x[0],.5)
        self.assertEqual(scalar('eye_amplitude(V("v"),2,.75,.5)',data),1)
        self.assertEqual(scalar('eye_low_sigma(V("v"),2,.75,.5)',data),0)
        freq=transient([i/32 for i in range(32)],[math.sin(2*math.pi*i/32)+.1*math.sin(4*math.pi*i/32) for i in range(32)])
        self.assertAlmostEqual(scalar('harmonic_power(V("v"),1,3)',freq),.005)
        self.assertAlmostEqual(scalar('noise_density(V("v"),1,3)',freq),0)

    def test_two_port_stability_gain_and_terminations(self):
        data={'settings':{'type':'rf_network'},'x_label':'Frequency (Hz)','x':[1,2],'traces':{},
              'rf_network':{'matrices':{'S':{key:[[v,0],[v,0]] for key,v in
              {'S11':.1,'S12':.05,'S21':2,'S22':.2}.items()}}}}
        ports='S(1,1), S(1,2), S(2,1), S(2,2)'
        for func,load,want in [('transducer_gain',', 0, 0',4),('operating_gain',', 0',4/.99),
                              ('available_gain',', 0',4/.96),('stability_k','',(1-.01-.04+.08**2)/.2),
                              ('stability_mu','',.99/(.208+.1))]:
            self.assertAlmostEqual(evaluate(func+'('+ports+load+')',data).values[0],want)
        self.assertGreater(evaluate('maximum_gain('+ports+')',data).values[0],4)

    def test_fits_power_sweeps_comparison_and_convolution(self):
        data=transient([0,1,2,3],[1,3,5,7])
        self.assertEqual(scalar('fit_slope(V("v"))',data),2)
        self.assertEqual(scalar('fit_intercept(V("v"))',data),1)
        self.assertEqual(evaluate('choose(greater(V("v"),3),V("v"),V("v")*0)',data).values,[0,0,5,7])
        self.assertEqual(evaluate('maximum(V("v"),4)',data).values,[4,4,5,7])
        self.assertEqual(scalar('evm_rms(V("v"),V("v"))',data),0)
        self.assertEqual(evaluate('fit_line(V("v"))',data).values,[1,3,5,7])
        self.assertEqual(evaluate('vs(V("v"),V("v"))',data).x,[1,3,5,7])
        self.assertEqual(evaluate('deriv(vs(V("v"),V("v")))',data).unit,ONE)
        imp=transient([0,1,2],[0,1,0]);imp['traces']['kernel']=[1,2,3]
        for name,want in [('convolution',[0,1,2,3,0]),('correlation',[0,3,2,1,0])]:
            sig=evaluate(name+'(V("v"),V("kernel"))',imp)
            for actual,expected in zip(sig.values,want):self.assertAlmostEqual(actual,expected)
        sweep={'settings':{'type':'dc'},'x':[-30,-20,-10,0],'traces':{'out':[-20,-10,-1,5],'imd':[-70,-40,-10,20]},
               'trace_units':{'out':ONE,'imd':ONE}}
        self.assertEqual(scalar('compression_input(trace("out"),1)',sweep),-10)
        self.assertEqual(scalar('compression_output(trace("out"),1)',sweep),-1)
        self.assertEqual(scalar('intercept_input(trace("out"),trace("imd"),-20)',sweep),-5)

    def test_recovered_clock_uses_both_edges_and_missing_transitions(self):
        from icstudio.calculator_charts import make_chart
        data=transient(list(range(13)),[0,1,1,0,0,0,0,1,1,0,0,1,1])
        self.assertAlmostEqual(scalar('recovered_ui(V("v"),.5,2)',data),2)
        self.assertEqual(evaluate('edge_jitter(V("v"),.5,2)',data).values,[0]*5)
        self.assertEqual(evaluate('cycle_jitter(V("v"),.5,1)',data).values,[-2])
        eye=make_chart(data,'Recovered-clock eye','V("v")',period=2,level=.5)
        self.assertEqual(len(eye.series),5)

    def test_empirical_eye_mask_and_bathtub(self):
        data=transient([0,.1,.9,1,1.1,1.9,2],[0,1,1,1,0,0,0])
        data['traces']['ref']=[1,1,1,0,0,0,0]
        self.assertEqual(scalar('eye_mask_hits(V("v"),1,.4,.6,.25,.75)',data),0)
        self.assertEqual(scalar('eye_mask_hits(V("v"),1,0,.1,.25,.75)',data),2)
        source='eye_ber(V("v"),V("ref"),1,.5,.5,20)'
        ber=evaluate(source,data)
        self.assertEqual(ber.values[0],1);self.assertEqual(ber.values[10],0)
        self.assertEqual(plot_result(data,source)['x_label'],'Sampling phase (UI)')

    def test_waveform_groups_by_shape_with_optional_normalization(self):
        from icstudio.wave_clusters import cluster_curves
        x=[0,1,2,3]
        rows=[(0,'ramp',transient(x,x)),(1,'large ramp',transient(x,[3*y+2 for y in x])),
              (2,'fall',transient(x,[3,2,1,0])),(3,'large fall',transient(x,[9,6,3,0]))]
        groups=cluster_curves(rows,'V("v")',2,True)
        self.assertEqual([labels for _,labels in groups],[['ramp','large ramp'],['fall','large fall']])
        with self.assertRaises(ValueError):cluster_curves(rows,'max(V("v"))',2)

    def test_portable_csv_complex_and_held_logic(self):
        import tempfile
        from pathlib import Path
        from icstudio.calculator_files import read_csv,digital_signal
        from icstudio.calculator_ui import signal_expressions
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'wave.csv'
            path.write_text('frequency_MHz,out.real (V),out.imag (V),branch (A)\n1,0,2,.01\n2,0,3,.02\n')
            data=read_csv(path);self.assertEqual(data['x'],[1e6,2e6])
            self.assertAlmostEqual(evaluate('imag(trace("out"))',data).values[0],2)
            self.assertEqual(evaluate('trace("branch")',data).unit,(0,1,0))
            self.assertIn('trace("branch")',list(signal_expressions(data)))
            path.write_text('time_ns,out\n0,1\n0,2\n')
            with self.assertRaisesRegex(ValueError,'line 3'):read_csv(path)
        vcd={'timescale':'10ns','end_tick':5,'signals':[{'name':'tb.bus','width':2,'code':'a'}],
             'changes':{'a':[[0,'01'],[3,'10']]}}
        logic=digital_signal(vcd,'tb.bus')
        self.assertAlmostEqual(scalar('at(trace("tb.bus"),29e-9)',logic),1)
        self.assertAlmostEqual(scalar('at(trace("tb.bus"),31e-9)',logic),2)
        vcd['changes']['a'][0][1]='xx'
        with self.assertRaisesRegex(ValueError,'known bits'):digital_signal(vcd,'tb.bus')

    def test_batch_cli_reports_waveforms_scalars_and_errors(self):
        import tempfile,json
        from pathlib import Path
        from icstudio.cli import main
        with tempfile.TemporaryDirectory() as tmp:
            src=Path(tmp)/'result.json';out=Path(tmp)/'computed.json'
            src.write_text(json.dumps(transient([0,1],[1,3])))
            args=['calculate',str(src),'--output',str(out),'--expression','max(V("v"))','--expression','V("v")']
            self.assertEqual(main(args),0)
            rows=json.loads(out.read_text())[0]['outputs'];self.assertEqual(rows[0]['values'],[3])
            self.assertEqual(rows[1]['coordinates'],[0,1])
            self.assertEqual(main(args+['--expression','V("missing")']),2)
            self.assertIn('error',json.loads(out.read_text())[0]['outputs'][-1])

    def test_original_expression_templates_and_math(self):
        data=transient([0,1],[1,2])
        validate({'span':'max($1)-min($1)'})
        expression=expand('max($1)-min($2)',['V("v")','V("v")'])
        self.assertEqual(scalar(expression,data),1)
        for invalid in ('unknown($1)','$2+1','__import__($1)'):
            with self.assertRaises(ValueError):validate({'invalid':invalid})
        for name in ('conj','tan','atan','asin','acos','sinh','cosh','tanh','floor','ceil','log10','db10','phase_deg'):
            self.assertTrue(math.isfinite(abs(scalar(name+'(.5)',data))))
        self.assertTrue(set(SIGNATURES)<=FUNCTIONS)
        from icstudio.calculator_stack import ExpressionStack
        stack=ExpressionStack();stack.push('4');stack.push('2');stack.apply('-')
        self.assertEqual(scalar(stack.stack[-1],data),2)
        stack.apply('Duplicate');stack.push('3');stack.apply('Swap');stack.apply('/')
        self.assertEqual(scalar(stack.stack[-1],data),1.5)
        stack.apply('Drop');prior=list(stack.stack)
        with self.assertRaises(ValueError):stack.apply('+')
        self.assertEqual(stack.stack,prior)


if __name__=='__main__':unittest.main()
