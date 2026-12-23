"""Two-port measurements for scattering waves with a common real reference."""
import math

SIGNATURES={
    'stability_k':'stability_k(S(1,1), S(1,2), S(2,1), S(2,2))',
    'stability_mu':'stability_mu(S(1,1), S(1,2), S(2,1), S(2,2))',
    'maximum_gain':'maximum_gain(S(1,1), S(1,2), S(2,1), S(2,2))',
    'transducer_gain':'transducer_gain(S(1,1), S(1,2), S(2,1), S(2,2), 0, 0)',
    'available_gain':'available_gain(S(1,1), S(1,2), S(2,1), S(2,2), 0)',
    'operating_gain':'operating_gain(S(1,1), S(1,2), S(2,1), S(2,2), 0)',
}


def measure(name,args):
    from .wavecalc import Signal,ONE,finite
    from .wave_functions import axis
    first=args[0]
    axis(first,name,'frequency')
    columns=[]
    for i,arg in enumerate(args):
        if not isinstance(arg,Signal) or arg.unit!=ONE:raise ValueError('Use dimensionless scattering or reflection coefficients.')
        if arg.x is None and i>=4:values=arg.values*len(first.x)
        elif arg.domain=='frequency' and arg.x==first.x:values=arg.values
        else:raise ValueError('The two-port entries must share the frequency axis.')
        if i>=4 and any(abs(v)>=1 for v in values):raise ValueError('Select passive terminations with |Γ| < 1.')
        columns.append(values)
    out=[]
    for a,b,c,d,*loads in zip(*columns):
        product=b*c;delta=a*d-product
        if name in ('stability_k','maximum_gain'):
            if name=='maximum_gain' and b==0 and abs(a)<1 and abs(d)<1:
                out.append(finite(abs(c)**2/((1-abs(a)**2)*(1-abs(d)**2))))
                continue
            k=(1-abs(a)**2-abs(d)**2+abs(delta)**2)/(2*abs(product))
            if name=='stability_k':value=k
            elif k>1 and abs(delta)<1:value=abs(c/b)/(k+math.sqrt(k*k-1))
            elif k<=1:value=abs(c/b)
            else:raise ValueError('No passive simultaneous match for this two-port.')
        elif name=='stability_mu':
            value=(1-abs(a)**2)/(abs(d-delta*a.conjugate())+abs(product))
        elif name=='transducer_gain':
            gs,gl=loads
            value=(1-abs(gs)**2)*abs(c)**2*(1-abs(gl)**2)/abs((1-a*gs)*(1-d*gl)-product*gs*gl)**2
        elif name=='available_gain':
            gs=loads[0];gout=d+product*gs/(1-a*gs)
            if abs(gout)>=1:raise ValueError('Available gain is undefined for this output reflection coefficient.')
            value=(1-abs(gs)**2)*abs(c)**2/(abs(1-a*gs)**2*(1-abs(gout)**2))
        else:
            gl=loads[0];gin=a+product*gl/(1-d*gl)
            if abs(gin)>=1:raise ValueError('Operating gain is undefined for this input reflection coefficient.')
            value=abs(c)**2*(1-abs(gl)**2)/(abs(1-d*gl)**2*(1-abs(gin)**2))
        out.append(finite(value))
    return Signal(out,first.x,ONE,'frequency')
