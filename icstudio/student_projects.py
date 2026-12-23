"""Small editable labs, with independent reference testbenches for RTL lessons."""
from .model import clone, device, example, uid, validate
from .student_design_labs import DIGITAL_LABS
from .student_spi import SPI_REGISTER

DIGITAL = {
    'gates': ('input wire a,b,select, output wire parity,mux',
              'assign parity = a ^ b; assign mux = select ? b : a;',
              'reg a,b,select; wire parity,mux; integer i;', 'a,b,select,parity,mux',
              '''for (i=0;i<8;i=i+1) begin
                {select,b,a}=i; #2;
                if (parity !== (a ^ b) || mux !== (select ? b : a)) $fatal(1,"Truth table mismatch");
              end'''),
    'counter': ('input wire clk,reset,enable, output reg [3:0] count',
                'always @(posedge clk) if(reset) count<=0; else if(enable) count<=count+1;',
                'reg clk=0,reset=1,enable=0; wire [3:0] count; integer i,expected; always #5 clk=~clk;', 'clk,reset,enable,count',
                '''repeat(2) @(negedge clk); reset=0; expected=0;
                for(i=0;i<40;i=i+1) begin
                  enable=(i%3!=0); @(posedge clk); #1;
                  if(enable) expected=(expected+1)%16;
                  if(count !== expected[3:0]) $fatal(1,"Counter enable/wrap mismatch");
                  @(negedge clk);
                end
                reset=1; @(posedge clk); #1; if(count !== 0) $fatal(1,"Reset mismatch");'''),
    'pulse': ('input wire clk,reset,request, output reg pulse',
              '''reg previous;
              always @(posedge clk) if(reset) begin previous<=0; pulse<=0; end
              else begin pulse<=request && !previous; previous<=request; end''',
              'reg clk=0,reset=1,request=0; wire pulse; integer i; reg previous,expected; always #5 clk=~clk;', 'clk,reset,request,pulse',
              '''repeat(2) @(negedge clk); reset=0; previous=0;
              for(i=0;i<20;i=i+1) begin
                request=(i%5<3); expected=request && !previous;
                @(posedge clk); #1; if(pulse !== expected) $fatal(1,"Pulse width or edge mismatch");
                previous=request; @(negedge clk);
              end'''),
    'pwm': ('input wire clk,reset, input wire [2:0] duty, output wire pwm',
            'reg [2:0] phase; always @(posedge clk) if(reset) phase<=0; else phase<=phase+1; assign pwm=(phase<duty);',
            'reg clk=0,reset=1; reg [2:0] duty=0; wire pwm; integer d,i,ones; always #5 clk=~clk;', 'clk,reset,duty,pwm',
            '''repeat(2) @(negedge clk); reset=0;
            for(d=0;d<8;d=d+1) begin
              duty=d; ones=0;
              for(i=0;i<8;i=i+1) begin @(posedge clk); #1; if(pwm===1) ones=ones+1; else if(pwm!==0) $fatal(1,"Unknown PWM"); @(negedge clk); end
              if(ones!=d) $fatal(1,"Duty mismatch");
            end'''),
    'average': ('input wire clk,reset,valid, input wire [3:0] data, output reg [3:0] average, output reg ready',
                '''reg [5:0] sum; reg [1:0] count;
                wire [5:0] total=sum+{2'b0,data};
                always @(posedge clk) begin
                  if(reset) begin sum<=0; count<=0; average<=0; ready<=0; end
                  else begin ready<=0; if(valid) begin
                    if(count==3) begin average<=(total+6'd2)>>2; ready<=1; sum<=0; count<=0; end
                    else begin sum<=total; count<=count+1; end
                  end end
                end''',
                'reg clk=0,reset=1,valid=0; reg [3:0] data=0; wire [3:0] average; wire ready; integer i,sum,count,expected; always #5 clk=~clk;', 'clk,reset,valid,data,average,ready',
                '''repeat(2) @(negedge clk); reset=0; sum=0; count=0;
                for(i=0;i<40;i=i+1) begin
                  valid=(i%3!=0); data=(i<24 ? i%16 : 15); expected=0;
                  if(valid) begin sum=sum+data; count=count+1; if(count==4) expected=1; end
                  @(posedge clk); #1;
                  if(ready !== expected[0]) $fatal(1,"Average handshake mismatch");
                  if(expected) begin
                    if(average !== ((sum+2)/4)) $fatal(1,"Rounding or overflow mismatch");
                    sum=0;count=0;
                  end
                  @(negedge clk);
                end'''),
    'serial': ('input wire clk,reset,start, input wire [7:0] data, output reg tx,busy',
               '''reg [9:0] frame; reg [3:0] bit_index;
               always @(posedge clk) begin
                 if(reset) begin tx<=1; busy<=0; frame<=10'h3ff; bit_index<=0; end
                 else if(!busy) begin
                   if(start) begin frame<={1'b1,data,1'b0}; tx<=0; busy<=1; bit_index<=0; end
                 end else begin
                   frame<={1'b1,frame[9:1]}; tx<=frame[1]; bit_index<=bit_index+1;
                   if(bit_index==8) begin tx<=1; busy<=0; end
                 end
               end''',
               'reg clk=0,reset=1,start=0; reg [7:0] data=0; wire tx,busy; integer word_index,i; reg [7:0] expected; always #5 clk=~clk;', 'clk,reset,start,data,tx,busy',
               '''repeat(2) @(negedge clk); reset=0;
               for(word_index=0;word_index<4;word_index=word_index+1) begin
                 data=(word_index==0 ? 8'h00 : word_index==1 ? 8'hff : word_index==2 ? 8'ha5 : 8'h3c); expected=data; start=1;
                 @(posedge clk); #1; if(tx!==0 || busy!==1) $fatal(1,"Start bit mismatch");
                 @(negedge clk); start=0; data=0;
                 for(i=0;i<8;i=i+1) begin @(posedge clk); #1; if(tx!==expected[i]) $fatal(1,"Serial bit mismatch"); @(negedge clk); end
                 @(posedge clk); #1; if(tx!==1 || busy!==0) $fatal(1,"Stop bit mismatch"); @(negedge clk);
               end
               start=1; @(negedge clk); reset=1; @(posedge clk); #1;
               if(tx!==1 || busy!==0) $fatal(1,"Mid-frame reset mismatch");'''),
}
DIGITAL.update(DIGITAL_LABS)
DIGITAL["spi_register"] = SPI_REGISTER


def digital_project(kind):
    from . import student_beacon
    if kind.startswith('instrument_'):
        from .student_instrument_labs import project
        return project(kind.removeprefix('instrument_'), repaired=True)
    if kind == student_beacon.STARTER:
        return student_beacon.project()
    from .student_digital_sequence import LABS, project as sequence_project
    if kind in LABS:
        return sequence_project(kind, repaired=True)
    if kind.startswith('workshop_'):
        from .student_workshops import project
        return project(kind.removeprefix('workshop_'), completed=4)
    if kind.startswith('arcade_'):
        from .student_arcade import project
        return project(kind.removeprefix('arcade_'), completed=4)
    if kind.startswith('system_'):
        from .student_system_rtl import project
        return project(kind.removeprefix('system_'), repaired=True)
    if kind.startswith('ext_'):
        from .student_extension_rtl import project
        return project(kind.removeprefix('ext_'), repaired=True)
    ports, body, declarations, bindings, checks = DIGITAL[kind]
    p = example('empty'); p['name'] = 'Student lab · '+kind
    top = 'lab_'+kind
    p['cells'][0]['digital'] = dict(version=1, top=top, testbench='lab_tb', include_dirs=['.'], defines={},
        waveform='wave.vcd', timeout=60, files=[
            dict(path=kind+'.sv', role='rtl', text=f'module {top}({ports});\n{body}\nendmodule\n'),
            dict(path='lab_tb.sv', role='testbench', text=f'''`timescale 1ns/1ps
module lab_tb;
{declarations}
{top} dut({bindings});
initial begin
  $dumpfile("wave.vcd"); $dumpvars(0,lab_tb);
  {checks}
  $display("STUDENT_CHECKS PASS {kind}"); $finish;
end
initial begin #100000; $fatal(1,"Testbench timeout"); end
endmodule
''')])
    return validate(p)


def divider(loaded=False, hierarchy=False):
    p = example('empty'); p['name'] = 'Student divider'; c = p['cells'][0]
    rs = [device('R','R1',420,180,value='10k',nets={'p':'vin','n':'out'}),
          device('R','R2',650,300,value='10k',nets={'p':'out','n':'0'})]
    c['devices'] = [device('V','V1',180,180,value='1.8',nets={'p':'vin','n':'0'})]
    if hierarchy:
        child = dict(id=uid(),name='divider',ports=['IN','OUT','GND'],devices=rs,shapes=[])
        for d in rs:d['nets']={k:{'vin':'IN','out':'OUT','0':'GND'}[v] for k,v in d['nets'].items()}
        p['cells'].append(child)
        c['devices'].append(device('X','XDIV',420,180,cell=child['id'],nets={'IN':'vin','OUT':'out','GND':'0'}))
    else:c['devices'] += rs
    if loaded:c['devices'].append(device('R','Rload',850,300,value='10k',nets={'p':'out','n':'0'}))
    p['analysis']['type']='op';return validate(p)


def create(starter, technology=None):
    from .example_schematics import arrange
    from . import student_beacon, student_standard_cells, student_testbench
    if starter == student_beacon.STARTER:
        return student_beacon.project()
    from .student_layout_labs import STARTER
    from .student_signal_labs import STARTER as SIGNAL_STARTER
    if starter.startswith(student_standard_cells.STARTER):
        return student_standard_cells.create(starter.removeprefix(student_standard_cells.STARTER))
    if starter.startswith(student_testbench.STARTER):
        return arrange(student_testbench.create(starter.removeprefix(student_testbench.STARTER)))
    if starter.startswith(SIGNAL_STARTER):
        from .student_signal_circuits import project
        return arrange(project(starter.removeprefix(SIGNAL_STARTER)))
    if starter.startswith(STARTER):
        from .student_layout_labs import project
        return arrange(project(starter.removeprefix(STARTER)))
    if starter == 'bias-cascode':
        from .student_bias import project
        return arrange(project(technology))
    if starter.startswith('interview-'):
        from .student_interview_circuits import project
        return arrange(project(starter.removeprefix('interview-')))
    if starter.startswith('bandgap-lab-'):
        from .student_bandgap_lab import project
        return arrange(project(starter.removeprefix('bandgap-lab-')))
    if starter.startswith('bandgap-'):
        from .student_bandgap import project
        return arrange(project(starter.removeprefix('bandgap-')))
    if starter == 'lc-bode':
        from .student_filters import project
        return arrange(project())
    if starter == 'layout-decisions':
        from .student_layout_decisions import project
        return arrange(project())
    if starter in ('ahuja-study', 'miller-study'):
        from .student_analog import bundled_technology
        from .two_stage_opamp import reference
        project, _, _ = reference(bundled_technology())
        topic = 'Miller' if starter == 'miller-study' else 'Ahuja'
        project['name'] = f'Student · {topic} compensation study'
        return arrange(project)
    if starter == 'opamp-pvt':
        from .student_sequence_checks import pvt_project
        return arrange(pvt_project(technology))
    if starter in ('analog-opamp', 'analog-tia'):
        from .student_analog import project
        return arrange(project(starter.removeprefix('analog-'), technology))
    return arrange(_create(starter))


def lesson_workspace(project, lesson, step):
    """Resolve the same circuit and editor used by the lesson guide."""
    starter = lesson['starter']
    if lesson.get('standard_cell'):
        from .student_standard_cells import focus
        return focus(project, lesson['standard_cell'], step)
    if lesson.get('bench_project'):
        from .student_testbench import workspace_key, fixture
        return fixture(project, workspace_key(lesson, step)), 'schematic'
    stage = lesson.get('inverter_stage')
    if stage in ('layout', 'drc', 'lvs', 'handoff') or (stage == 'schematic' and step != 'build'):
        return project['student_inverter']['cell'], 'schematic' if stage == 'schematic' else 'layout'
    if any(item['id'] == step and item['kind'] == 'reflection' for item in lesson['steps']):
        step = next((item['id'] for item in reversed(lesson['steps']) if item['kind'] == 'check'), step)
    if lesson.get('signal_lab'):
        from .student_signal_labs import focus
        return focus(project, lesson['signal_lab'], step), 'schematic'
    if lesson.get('layout_lab'):
        from .student_layout_labs import focus
        view = 'schematic' if (lesson['layout_lab'], step) == ('spiral-filter', 'compare') else 'layout'
        return focus(project, lesson['layout_lab'], step), view
    if starter == 'layout-decisions':
        from .student_layout_decisions import focus
        return focus(project, step), 'layout'
    if starter in ('ahuja-study', 'miller-study'):
        return next(c['id'] for c in project['cells'] if c['name'] == 'two_stage_opamp'), 'schematic'
    if lesson['id'] == 'project-opamp-pvt':
        from .student_analog import focus_cell
        return focus_cell(project, 'opamp', 'sizing'), 'schematic'
    if lesson.get('analog_project'):
        from .student_analog import focus_cell
        layout = step in ('layout', 'bias-layout', 'post-layout') or step.startswith('route-')
        return focus_cell(project, lesson['analog_project'], step), 'layout' if layout else 'schematic'
    return (project.get('mixed_signal', {}).get('analog_cell', project['top']),
            'layout' if starter.startswith('layout') else 'schematic')


def _create(starter):
    if starter.startswith('instrument-'):
        from .student_instrument_labs import STARTER, project
        return project(starter.removeprefix(STARTER))
    if starter.startswith('workshop-rtl-'):
        from .student_workshops import project
        return project(starter.removeprefix('workshop-rtl-'))
    if starter.startswith('arcade-'):
        from .student_arcade import project
        return project(starter.removeprefix('arcade-'))
    if starter.startswith('system-rtl-'):
        from .student_system_rtl import project
        return project(starter.removeprefix('system-rtl-'))
    if starter.startswith('ext-rtl-'):
        from .student_extension_rtl import project
        return project(starter.removeprefix('ext-rtl-'))
    if starter.startswith('ext-path-'):
        from .student_extension import project
        return project(starter.removeprefix('ext-path-'))
    from .student_digital_sequence import LABS, project as sequence_project
    if starter in LABS:
        return sequence_project(starter)
    if starter == 'uart-implementation':
        from .student_sequences import uart_project
        return uart_project()
    if starter == 'sar-dynamic':
        from .student_sequence_checks import adc_project
        return adc_project()
    if starter in DIGITAL_LABS:
        from .student_design_labs import faulty_digital
        return faulty_digital(starter)
    if starter.startswith('gmid-'):
        from .student_design_labs import mos_lab
        return mos_lab(starter)
    if starter.startswith('layout-'):
        from .student_design_labs import layout_lab
        return layout_lab(starter)
    if starter in DIGITAL:return digital_project(starter)
    if starter=='divider-build':
        p=divider();p['cells'][0]['devices']=[d for d in p['cells'][0]['devices'] if d['name']!='R2'];return p
    if starter=='load-build':return divider()
    if starter in ('divider','loaded-divider','hierarchy'):
        return divider(starter=='loaded-divider',starter=='hierarchy')
    if starter in ('rc','rc-ac'):
        p=example('rc');p['analysis'].update(stop='60u',step='100n')
        p['cells'][0]['devices'][0]['source']['period']='200u'
        if starter=='rc-ac':p['analysis'].update(type='ac',start='10',end='1meg',points=240)
        return validate(p)
    if starter in ('current_mirror','differential_pair','amplifier'):
        from .project_templates import create as template
        p,_,_=template(example('empty')['pdk'],starter)
        if starter=='amplifier':p['analysis'].update(type='ac',start='10',end='100meg',points=200)
        return p
    if starter=='layout':
        from .getting_started import example_copy,examples
        return example_copy(next(e for e in examples() if e['id']=='common-centroid'))
    if starter.startswith('sar'):
        from .sar_example import sar_project
        p=sar_project();c=p['mixed_signal']
        if starter=='sar-hold':c['stimuli']['vin']=[[0,.93],[3.5e-6,.93],[3.501e-6,.2]]
        elif starter=='sar-settling':
            c.update(period=1e-8,rise=1e-10,max_step=1e-10);c['stimuli']['vin']=[[0,.3]]
        elif starter=='sar-weight':next(d for d in p['cells'][0]['devices'] if d['name']=='Rbit3')['value']='20k'
        elif starter=='sar-repeat':
            c.pop('verification');c.update(cycles=18)
            c['inputs'][0]['values']=[int(i<2) for i in range(18)]
            c['inputs'][1]['values']=[int(i in (2,9)) for i in range(18)]
            c['stimuli']['vin']=[[0,.4],[8e-6,.4],[8.001e-6,1.2]]
        return validate(p)
    if starter=='capstone':
        from .student_capstone import project
        p=project()
        # Three explicit repair tasks, one per capstone milestone.
        next(d for d in p['cells'][0]['devices'] if d['name']=='Cfilter')['value']='1n'
        files=p['cells'][1]['digital']['files']
        files[0]['text']=files[0]['text'].replace('if (!cmp)','if (cmp)')
        files[1]['text']=files[1]['text'].replace('>> 2','>> 1')
        return p
    raise ValueError('Unknown student starter: '+starter)
