"""Read-only RF and clocked mixed-signal checks over saved simulation data."""
import math
from .engineering_metrics import two_port
from .model import digest,scalar


def rf(result):
    """For real equal reference impedances, max power ratio is sigma_max(S)^2."""
    points=two_port(result)
    s=result['rf_network']['matrices']['S']
    output=[]
    for i,(hz,gain,k,det,mu,delay,status) in enumerate(points):
        trace=math.fsum(abs(complex(*values[i]))**2 for values in s.values())
        max_ratio=(trace+math.sqrt(max(0.,trace**2-4*det**2)))/2
        if not math.isfinite(max_ratio):
            raise ValueError('Invalid two-port power ratio.')
        reflection=abs(complex(*s['S11'][i]))
        vswr=(1+reflection)/(1-reflection) if reflection<1 else None
        output.append((hz,gain,k,mu,delay,vswr,max_ratio,'Above unity' if max_ratio>1+1e-9 else '≤ unity'))
    return output


def margins(job,result):
    cfg=job['project']['mixed_signal']
    data=result['mixed_signal']
    if digest(cfg)!=data.get('config_hash') or len(data['samples'])!=cfg['cycles']:
        raise ValueError('Mixed-signal configuration or edge count changed.')
    output=[]
    for i,sample in enumerate(data['samples']):
        if sample['edge']!=i:
            raise ValueError('Clock edges are missing or out of order.')
        for port in cfg['inputs']:
            name=port['port']
            if 'node' not in port or not sample['sampled'][name]:
                continue
            value=sample['analog'][port['node']]
            bit=sample['inputs'][name]
            if bit not in (0,1) or not math.isfinite(value):
                raise ValueError('Invalid sampled logic or analog level.')
            threshold=scalar(port['high' if bit else 'low'])
            margin=value-threshold if bit else threshold-value
            output.append((sample['time'],i,name,port['node'],bit,value,threshold,margin))
    if not output:
        raise ValueError('No enabled analog input samples.')
    return output
