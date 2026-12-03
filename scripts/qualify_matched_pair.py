"""Check EXP-05 on the bundled GF180 model and replay the largest offset."""
import argparse
import json
from pathlib import Path
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from icstudio import matched_pair
from icstudio.model import example,file_digest


def qualify(executable,work):
    root=ROOT/'icstudio/assets/pdks/gf180mcuC'
    manifest=json.loads((root/'package.json').read_text(encoding='utf-8'))
    project=example('empty')
    project['pdk']=dict(manifest['technology'],package_root=str(root),package_lock={
        name:manifest[name] for name in ('id','revision','files')})
    records={}
    def run(folder,mode,seed,count):
        folder.mkdir()
        job=matched_pair.prepare(project,project['top'],mode,seed,count,executable)
        result=matched_pair.run(job,folder,lambda *_:None)
        matched_pair.verify(result,job,folder)
        return result['matched_pair']
    for mode,count in [('Mismatch only',128),('Process only',12),('Process and mismatch',64)]:
        scope=work/mode.replace(' ','-')
        record=run(scope,mode,101,count)
        trials=record['trials']
        worst=max(trials,key=lambda t:abs(t['offset_V']))
        replay=run(work/(scope.name+'-replay'),mode,worst['seed'],1)['trials'][0]
        if worst['imbalance_A']!=replay['imbalance_A']:
            raise ValueError(f"{mode}: seed {worst['seed']} did not reproduce the differential current sweep.")
        spread=record['sample_sigma_V'];reference=record['reference_mismatch_sigma_V']
        span=max(t['source_V'] for t in trials)-min(t['source_V'] for t in trials)
        if mode=='Process only':
            if spread>1e-8 or span<1e-3:raise ValueError('The symmetric process-only control failed.')
        elif not .70*reference < spread < 1.30*reference:
            raise ValueError('Offset spread falls outside the declared 30% first-order comparison interval.')
        records[mode]=dict(start_seed=101,trials=count,offset_sigma_V=spread,reference_sigma_V=reference,
                           worst_seed=worst['seed'],worst_offset_V=worst['offset_V'],source_voltage_span_V=span,
                           replayed_current_samples=len(replay['imbalance_A']))
    return dict(process='gf180mcuC',revision=manifest['revision'],engine_sha256=file_digest(executable),
                model_sha256=matched_pair.MODELS,temperature_C=27,trials_by_mode=records)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ngspice',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    args=parser.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        report=qualify(str(args.ngspice.resolve()),Path(directory))
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_bytes((json.dumps(report, indent=2) + '\n').encode('utf-8'))
