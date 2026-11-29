"""Bounded teaching calculations for SRAM, calibration, power and design review."""
import math

from . import student_workshop_package as package


SETTINGS = {
    'sram-hold': ('pull_down', 'Normalized pull-down strength', .3, .1, 5),
    'sram-read': ('access', 'Normalized access-transistor strength', 4, .1, 6),
    'sram-write': ('pull_up', 'Normalized pull-up strength', 3, .1, 5),
    'sram-size': ('resize', 'Pull-down scale for the alternate cell', 1, .35, 1.2),
    'trim-measure': ('offset_mv', 'Estimated input offset (mV)', 0, -100, 100),
    'trim-dac': ('step_mv', 'DAC step (mV)', 6, .1, 8),
    'trim-search': ('rounds', 'Bisection decisions (0 to 7)', 3, 0, 7),
    'trim-validate': ('residual_mv', 'Reported worst residual (mV)', 0, 0, 10),
    'buck-cycle': ('duty_pct', 'PWM duty cycle (%)', 10, 1, 99),
    'buck-filter': ('inductance_uh', 'Inductor (µH)', 2, 1, 30),
    'buck-dcm': ('boundary_ma', 'Predicted CCM/DCM boundary (mA)', 0, 0, 600),
    'buck-load': ('slew_a_us', 'Available load recovery slew (A/µs)', .02, .005, 1),
    'clocks-generated': ('divide', 'Generated clock divide factor', 2, 1, 10),
    'clocks-related': ('slack_ns', 'Predicted worst setup slack (ns)', 0, -40, 40),
    'clocks-audit': ('exception', 'Exception (0 none, 1 broad, 2 first synchronizer D only)', 1, 0, 2),
    'clocks-coverage': ('output_delay', 'Constrain tx output (0 no, 1 yes)', 0, 0, 1),
    'handoff-freeze': ('locked', 'Release profile (0 draft, 1 lock revision and pin map)', 0, 0, 1),
    'handoff-evidence': ('fresh', 'Evidence source (0 prior revision, 1 current fixture)', 0, 0, 1),
    'handoff-reopen': ('intact', 'Reopen copy (0 altered stream, 1 original bundle)', 0, 0, 1),
    'handoff-reproduce': ('stable', 'Stable export metadata (0 wall clock, 1 pinned)', 0, 0, 1),
}
SECONDARY = {'buck-filter': ('capacitance_uf', 'Output capacitance (µF)', 8, 1, 100)}
DISCRETE = {'rounds', 'divide', 'exception', 'output_delay', 'locked', 'fresh', 'intact', 'stable'}
CONTEXT = {
    'sram': 'Six-transistor teaching cell with long-channel MOS currents. The read and write checks use single-node current balance at fixed word-line and bit-line levels.',
    'trim': 'A signed, monotonic comparator trim DAC. Static offset is modeled independently from noise or metastability.',
    'buck': 'Ideal 5 V to 1.2 V, 500 kHz buck fixture. Ripple neglects ESR. The load-step estimate uses a current slew limit.',
    'clocks': 'Small retained teaching paths with declared setup budgets and a generated-clock relationship. Use the UART path for live OpenSTA.',
    'handoff': 'Teaching handoff with a pinned profile, pin table, GDS geometry and checksummed evidence. It is separate from foundry qualification.',
}


def _mos(beta, vgs, vds):
    overdrive = max(vgs-.25, 0)
    effective = min(vds, overdrive)
    return beta*(overdrive*effective-.5*effective**2)


def _equilibrium(current):
    lo, hi = 0, .9
    for _ in range(35):
        middle = (lo+hi)/2
        if current(middle)>0:
            lo = middle
        else:
            hi = middle
    return (lo+hi)/2


def cell_read(pd, ax):
    return _equilibrium(lambda q: _mos(ax,.9-q,.9-q)-_mos(pd,.9,q))


def cell_write(pu, ax):
    return _equilibrium(lambda q: _mos(pu,.9,.9-q)-_mos(ax,.9,q))


def cell_trip(pd, pu):
    return (math.sqrt(pd)*.25+math.sqrt(pu)*.65)/(math.sqrt(pd)+math.sqrt(pu))


def sram(step, v, out):
    pd, ax, pu = (v[key] for key in ('pull_down','access','pull_up'))
    # The first two checkpoints use sized nominal load devices. Later
    # checkpoints carry both selected access and pull-up strengths.
    if step=='sram-hold':
        trip = cell_trip(pd,1.1)
        out.add('Inverter switching point at 0.9 V',trip,'V',low=.38,high=.47)
        out.add('Distance from ground to trip',trip,'V')
        out.add('Distance from trip to supply',.9-trip,'V')
        out.add('Smaller distance from the switching point to a rail',min(trip,.9-trip),'V',low=.38)
    elif step=='sram-read':
        disturb = cell_read(pd,ax)
        out.add('Low-node read disturb',disturb,'V',high=.195)
        out.add('Distance from read node to inverter trip',cell_trip(pd,1.1)-disturb,'V',low=.21)
    elif step=='sram-write':
        out.add('Node held by write-low bit line',cell_write(pu,ax),'V')
        out.add('Write-low margin to trip',cell_trip(pd,pu)-cell_write(pu,ax),'V',low=.07)
    else:
        resized = pd*v['resize']
        trip = cell_trip(resized,pu)
        area_improvement = 100*(pd-resized)/(pd+ax+pu)
        out.add('Baseline read margin',cell_trip(pd,pu)-cell_read(pd,ax),'V')
        out.add('Alternate read margin',trip-cell_read(resized,ax),'V',low=.21)
        out.add('Alternate write margin',trip-cell_write(pu,ax),'V',low=.07)
        out.add('Normalized cell-width reduction',area_improvement,'%',low=5)


def trim_code(offset, step, rounds):
    lo, hi = 0, 127
    for _ in range(int(rounds)):
        middle = (lo+hi)//2
        if offset+(middle-64)*step<0:
            lo = middle+1
        else:
            hi = middle
    promising = [(lo+hi)//2, max(0,(lo+hi)//2-1)]
    return min(promising, key=lambda code: abs(offset+(code-64)*step))


def trim(step, v, out):
    dac_step = v['step_mv']
    if step=='trim-measure':
        rising, falling = 24, 20
        midpoint = (rising+falling)/2
        out.add('Rising input crossing',rising,'mV')
        out.add('Falling input crossing',falling,'mV')
        out.add('Trip midpoint',midpoint,'mV')
        out.add('Hysteresis span',rising-falling,'mV')
        out.add('Estimated trip error',abs(v['offset_mv']-midpoint),'mV',high=.5)
    elif step=='trim-dac':
        out.add('Bipolar correction span',63*dac_step,'mV',low=45)
        out.add('Half-LSB correction limit',dac_step/2,'mV',high=.5)
    elif step=='trim-search':
        code = trim_code(v['offset_mv'],dac_step,v['rounds'])
        out.add('Selected startup code',code,'code')
        out.add('Residual near the measured trip point',abs(22+(code-64)*dac_step),'mV',high=.55)
    else:
        errors = []
        for offset in (-38.3,-11.4,17.2,42.7):
            code = trim_code(offset,dac_step,v['rounds'])
            error = abs(offset+(code-64)*dac_step)
            errors.append(error)
            out.add(f'Residual at {offset:g} mV offset',error,'mV',high=.5)
        out.add('Worst-case margin estimate error',abs(max(errors)-v['residual_mv']),'mV',high=.08)


def buck(step, v, out):
    frequency = 500e3
    period = 1/frequency
    duty = v['duty_pct']/100
    inductance, capacitance = v['inductance_uh']*1e-6,v['capacitance_uf']*1e-6
    rising = (5-1.2)*duty*period/inductance
    falling = 1.2*(1-duty)*period/inductance
    if step=='buck-cycle':
        out.add('Average switch voltage',5*duty,'V',low=1.195,high=1.205)
        out.add('On-interval inductor-current change',rising*1000,'mA')
        out.add('Off-interval inductor-current change',-falling*1000,'mA')
        out.add('Inductor-current change over one cycle',abs(rising-falling)*1000,'mA',high=6)
    elif step=='buck-filter':
        out.add('Ideal inductor ripple',rising*1000,'mA',low=100,high=240)
        out.add('Ideal capacitor ripple (no ESR)',rising/(8*frequency*capacitance)*1000,'mV',high=4)
    elif step=='buck-dcm':
        boundary = rising*500
        out.add('Boundary if output remains at 1.2 V',boundary,'mA')
        out.add('Estimated boundary error',abs(boundary-v['boundary_ma']),'mA',high=3)
        out.add('80 mA load falls below the boundary',int(80<boundary),low=1)
    else:
        delta_load = .22
        recovery_us = delta_load/v['slew_a_us']
        charge = .5*delta_load*recovery_us*1e-6
        out.add('Estimated load-step sag',1000*charge/capacitance,'mV',high=25)
        out.add('Time to replace the additional load current',recovery_us,'µs',high=6)


def timing_paths(v):
    """Reconcile the fixture endpoints against the current teaching constraints."""
    broad = v['exception']==1
    scoped = v['exception']==2
    return (
        ('async_request → u_sync0/D', 'Excluded' if broad or scoped else 'Unconstrained'),
        ('u_sync0/Q → u_sync1/D', 'Excluded' if broad else 'Timed'),
        ('u_source/Q → u_shift/D', 'Excluded' if broad else 'Timed'),
        ('u_shift/Q → tx', 'Excluded' if broad else 'Timed' if v['output_delay'] else 'Unconstrained'),
        ('tx_data → u_source/D', 'Timed'),
    )


def clocks(step, v, out):
    generated = v['divide']*10
    paths = dict(timing_paths(v))
    if step=='clocks-generated':
        out.add('Master period',10,'ns')
        out.add('Generated period',generated,'ns',low=40,high=40)
    elif step=='clocks-related':
        arrival, setup = 33.7, 1.2
        slack = generated-arrival-setup
        out.add('Selected capture edge',generated,'ns')
        out.add('Data arrival',arrival,'ns')
        out.add('Setup plus uncertainty',setup,'ns')
        out.add('Related-clock setup slack',slack,'ns')
        out.add('Predicted slack error',abs(slack-v['slack_ns']),'ns',high=.1)
    elif step=='clocks-audit':
        out.add('Asynchronous entry path excluded',int(paths['async_request → u_sync0/D']=='Excluded'),low=1)
        out.add('Synchronizer second-stage path retained',int(paths['u_sync0/Q → u_sync1/D']=='Timed'),low=1)
        out.add('Related-clock functional path retained',int(paths['u_source/Q → u_shift/D']=='Timed'),low=1)
    else:
        output = paths['u_shift/Q → tx']
        out.add('Output endpoints with missing timing',int(output=='Unconstrained'),high=0)
        out.add('Output endpoints retained for timing',int(output=='Timed'),low=1)
        count = sum(status=='Timed' for name,status in paths.items() if name!='u_shift/Q → tx')
        out.add('Clock and input paths retained',count,low=3)


def handoff(step, v, out):
    if step=='handoff-freeze':
        out.add('Release pin map has four unique pins',4,low=4)
        out.add('Process and pin identities locked',int(bool(v['locked'])),low=1)
    elif step=='handoff-evidence':
        out.add('Reports bound to the selected source',3 if v['locked'] and v['fresh'] else 0,low=3)
        out.add('Required reports present',3 if v['fresh'] else 2,low=3)
    elif step=='handoff-reopen':
        data = package.bundle(v)
        if not v['intact']:
            data = package.with_altered_stream(data)
        try:
            found = package.inspect(data)
        except ValueError:
            found = None
        out.add('Bundle digest and geometry recheck',int(found is not None),low=1)
        if found is not None:
            out.add('Reopened boundary vertices',found['vertices'],low=5,high=5)
    else:
        first = package.bundle(v, run_label='run-1')
        second = package.bundle(v, run_label='run-2')
        out.add('Clean export matches original bytes',int(first==second),low=1)
        try:
            verified=package.inspect(first)['members']
        except ValueError:
            verified=0
        out.add('Number of checked bundle members',verified,low=5)


MODELS = {'sram':sram, 'trim':trim, 'buck':buck, 'clocks':clocks, 'handoff':handoff}
