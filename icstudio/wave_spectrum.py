"""One-sided spectra and coherent ADC measurements on uniform real samples."""
import cmath
import math

WINDOWS = ('rectangular', 'hann', 'hamming', 'blackman')


def radix2(data):
    """In-place transform for a power-of-two buffer."""
    size = len(data)
    j = 0
    for i in range(1,size):
        bit = size >> 1
        while j & bit:
            j ^= bit
            bit >>= 1
        j ^= bit
        if i < j:
            data[i],data[j] = data[j],data[i]
    length = 2
    while length <= size:
        rotation = cmath.exp(-2j*math.pi/length)
        for base in range(0,size,length):
            factor = 1
            for offset in range(length//2):
                left = base+offset
                right = left+length//2
                even,odd = data[left], data[right]*factor
                data[left],data[right] = even+odd,even-odd
                factor *= rotation
        length *= 2


def transform(signal, window):
    if signal.domain != 'time' or signal.x is None:
        raise ValueError('A spectrum requires a time waveform.')
    values = signal.real_values()
    count = len(values)
    if count < 4:
        raise ValueError('A spectrum needs four or more samples.')
    step = (signal.x[-1] - signal.x[0]) / (count - 1)
    if step <= 0 or any(not math.isclose(b-a, step, rel_tol=1e-4) for a,b in zip(signal.x, signal.x[1:])):
        raise ValueError('A spectrum requires uniformly spaced samples. Use resample() on adaptive time data.')
    if window not in WINDOWS:
        raise ValueError('Choose a rectangular, hann, hamming or blackman window.')
    coefficients = {'rectangular': (1,0,0), 'hann': (.5,-.5,0), 'hamming': (.54,-.46,0),
                    'blackman': (.42,-.5,.08)}[window]
    a,b,c = coefficients
    weights = [a + b*math.cos(2*math.pi*i/(count-1)) + c*math.cos(4*math.pi*i/(count-1))
               for i in range(count)]
    size = 1 << (count-1).bit_length()
    data = [complex(v*w) for v,w in zip(values,weights)] + [0j]*(size-count)
    radix2(data)
    return data[:size//2+1], 1/(size*step), sum(weights), sum(w*w for w in weights), 1/step


def spectrum(signal, window, density=False):
    from .wavecalc import Signal
    bins, resolution, gain, energy, rate = transform(signal,window)
    scale = [1]+[2]*(len(bins)-2)+[1]
    if density:
        values = [s*abs(z)**2/(energy*rate) for z,s in zip(bins,scale)]
        unit = (2*signal.unit[0],2*signal.unit[1],2*signal.unit[2]+1)
    else:
        values = [s*abs(z)/gain for z,s in zip(bins,scale)]
        unit = signal.unit
    return Signal(values,[i*resolution for i in range(len(bins))],unit,'frequency')


def converter_metric(name, signal, fundamental, harmonics):
    from .wavecalc import Signal
    count = len(signal.values)
    if count < 8 or count & (count-1):
        raise ValueError('Coherent converter measurements need a power-of-two record of at least eight samples.')
    bins, resolution, _, _, _ = transform(signal,'rectangular')
    k = round(fundamental/resolution)
    last = len(bins)-1
    if not 0 < k < last or not math.isclose(fundamental,k*resolution,rel_tol=1e-8):
        raise ValueError('Choose a fundamental on an interior FFT bin and capture whole cycles.')
    if harmonics!=int(harmonics) or not 2<=harmonics<=64:
        raise ValueError('Choose a highest harmonic from 2 to 64.')
    power = [abs(z)**2*(1 if i in (0,last) else 2) for i,z in enumerate(bins)]
    harmonic_bins = set()
    for h in range(2,int(harmonics)+1):
        folded = h*k % count
        harmonic_bins.add(min(folded,count-folded))
    harmonic_bins -= {0,k}
    signal_power = power[k]
    others = [v for i,v in enumerate(power) if i not in (0,k)]
    noise = math.fsum(v for i,v in enumerate(power) if i not in harmonic_bins and i not in (0,k))
    distortion = math.fsum(power[i] for i in harmonic_bins)
    if name in ('noise_power_bin','noise_density','harmonic_power','peak_harmonic_power'):
        unit=tuple(2*u for u in signal.unit)
        if name in ('noise_power_bin','noise_density'):
            n_noise=len(power)-2-len(harmonic_bins)
            if n_noise<=0:raise ValueError('No unoccupied noise bins remain.')
            value=noise/(n_noise*count**2)
            if name=='noise_density':
                value/=resolution;unit=tuple(u+v for u,v in zip(unit,(0,0,1)))
        else:value=(distortion if name=='harmonic_power' else max((power[i] for i in harmonic_bins),default=0))/count**2
        return Signal([value],unit=unit)
    num,den = {'snr_db':(signal_power,noise),'sndr_db':(signal_power,math.fsum(others)),
               'enob':(signal_power,math.fsum(others)),'sfdr_db':(signal_power,max(others)),
               'thd_db':(distortion,signal_power)}[name]
    if num<=0 or den<=0:
        raise ValueError('The selected power ratio has a zero numerator or denominator.')
    db = 10*math.log10(num/den)
    return Signal([(db-1.76091259)/6.02059991 if name=='enob' else db])

def exact_transform(values):
    """Complex DFT at exactly N bins using a chirp convolution for other sizes."""
    n = len(values)
    if not n & (n-1):
        data = [complex(v) for v in values]
        radix2(data)
        return data
    m = 1 << (2*n-2).bit_length()
    a, b = [0j]*m, [0j]*m
    chirp = [cmath.exp(-1j*math.pi*(k*k % (2*n))/n) for k in range(n)]
    for k in range(n):
        a[k] = values[k]*chirp[k]
        b[k] = chirp[k].conjugate()
        if k:b[-k] = b[k]
    radix2(a);radix2(b)
    c = [(x*y).conjugate() for x,y in zip(a,b)]
    radix2(c)
    return [chirp[k]*c[k].conjugate()/m for k in range(n)]


def complex_dft(signal, inverse=False, origin=0.):
    from .wavecalc import Signal,finite
    n = len(signal.values)
    domain = 'frequency' if inverse else 'time'
    if signal.domain!=domain or not 2<=n<=65536:
        raise ValueError(f'Select 2–65536 equally spaced {domain} samples.')
    step = (signal.x[-1]-signal.x[0])/(n-1)
    if step<=0 or any(not math.isclose(b-a,step,rel_tol=1e-6) for a,b in zip(signal.x,signal.x[1:])):
        raise ValueError('The complex DFT needs equally spaced samples.')
    half=n//2
    if inverse:
        if not math.isclose(signal.x[half],0.,abs_tol=step*1e-7):
            raise ValueError('Inverse DFT needs a full two-sided spectrum centered at DC.')
        bins = signal.values[half:]+signal.values[:half]
        time = exact_transform([complex(v).conjugate() for v in bins])
        # The forward coefficients are normalized by N. The inverse is unscaled.
        return Signal([finite(v.conjugate()) for v in time],
                      [origin+i/(n*step) for i in range(n)],signal.unit,'time')
    bins=exact_transform(signal.values)
    split=n-half
    return Signal([finite(v/n) for v in bins[split:]+bins[:split]],
                  [(i-half)/(n*step) for i in range(n)],signal.unit,'frequency')
