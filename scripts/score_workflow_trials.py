"""Score paired workflow trials against tasks/PROTOCOL.md. Reads one local file.

The input is JSON: {"schema": 1, "kind": "studio-workflow-trials", "attempts": [...]}.
Each attempt has these fields:

  id, release, job (amplifier or layout), participant, evaluator
  pair, variant        matched design pair, and the design used with this tool
  reference, tool      the comparator of this pair, and "studio" or that comparator
  version, build       tool version, and package SHA-256 (Studio) or build identity
  order                1 or 2, the position of this tool in the pair
  conditions           equal within a pair and must include timeout_seconds
  outcome, seconds     complete, failed, timeout or abandoned, and elapsed time
  assisted             true if the participant received help
  checks               engineering, faults_detected, no_false_pass, no_lost_edit
  evidence, rehearsal  evidence reference, and true for author practice

Speed never outweighs correctness. Bad records are reported and block a verdict.
"""
import argparse
import json
import math
import re
import sys
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
from statistics import median

JOBS = ('amplifier', 'layout')
OUTCOMES = ('complete', 'failed', 'timeout', 'abandoned')
CHECKS = ('engineering', 'faults_detected', 'no_false_pass', 'no_lost_edit')
SAFETY = CHECKS[1:]
TEXT = ('id', 'release', 'job', 'participant', 'evaluator', 'pair', 'variant', 'reference', 'tool', 'version', 'build', 'evidence')
PARTICIPANTS, PAIRS_EACH, REQUIRED = 6, 2, 11
PARITY, LEAD = Fraction(11, 10), Fraction(3, 4)


def exact(value):
    """Keep recorded decimals exact, so a limit of 1.10 includes 1.10."""
    return Fraction(str(value))


def number(value):
    return type(value) in (int, float) and math.isfinite(value)


def problems(row):
    """List what makes one record unusable."""
    found = [f'{key} is missing' for key in TEXT if not isinstance(row.get(key), str) or not row[key].strip()]
    if found:
        return found
    if row['job'] not in JOBS:
        found.append('unknown job')
    if row['reference'] == 'studio' or row['tool'] not in ('studio', row['reference']):
        found.append('tool is neither studio nor the named reference')
    if row['tool'] == 'studio' and not re.fullmatch('[0-9a-f]{64}', row['build']):
        found.append('Studio needs the package SHA-256 as its build')
    if row.get('order') not in (1, 2) or type(row['order']) is not int:
        found.append('order must be 1 or 2')
    if row['evaluator'] == row['participant']:
        found.append('the evaluator is the participant')
    limit = row.get('conditions', {}).get('timeout_seconds') if isinstance(row.get('conditions'), dict) else None
    if not number(limit) or limit <= 0:
        found.append('conditions need a positive timeout_seconds')
    if row.get('outcome') not in OUTCOMES:
        found.append('unknown outcome')
    if type(row.get('assisted')) is not bool:
        found.append('assisted must be true or false')
    checks = row.get('checks')
    if not isinstance(checks, dict) or set(checks) != set(CHECKS) or any(type(v) is not bool for v in checks.values()):
        found.append('all four checks must be true or false')
    seconds = row.get('seconds')
    if row.get('outcome') == 'complete' or seconds is not None:
        if not number(seconds) or seconds <= 0:
            found.append('elapsed seconds must be a positive number')
        elif number(limit) and row.get('outcome') == 'complete' and seconds > limit:
            found.append('completed after the timeout')
    return found


def succeeded(row):
    return row['outcome'] == 'complete' and not row['assisted'] and all(row['checks'].values())


def tally(rows):
    wins = [row for row in rows if succeeded(row)]
    return dict(attempts=len(rows), unassisted_successes=len(wins),
                assisted=sum(row['assisted'] for row in rows),
                quality_failures=sum(row['outcome'] == 'complete' and not all(row['checks'].values()) for row in rows),
                timeouts=sum(row['outcome'] == 'timeout' for row in rows),
                failed_or_abandoned=sum(row['outcome'] in ('failed', 'abandoned') for row in rows),
                median_success_seconds=float(median(exact(r['seconds']) for r in wins)) if wins else None)


def score_group(rows, errors):
    """Score one release, job and comparator. errors already block a verdict."""
    errors = list(errors)
    pairs = defaultdict(dict)
    for row in rows:
        side = 'studio' if row['tool'] == 'studio' else 'reference'
        slot = pairs[(row['participant'], row['pair'])]
        if side in slot:
            errors.append(f"{row['id']}: a second {side} attempt for {row['participant']} / {row['pair']}")
        else:
            slot[side] = row
    omissions = Counter()
    complete = []
    for (person, name), slot in sorted(pairs.items()):
        label = f'{person} / {name}'
        missing = {'studio', 'reference'} - set(slot)
        if missing:
            omissions.update(missing)
            errors.append(f"{label}: no {missing.pop()} attempt")
            continue
        a, b = slot['studio'], slot['reference']
        if a['conditions'] != b['conditions']:
            errors.append(f'{label}: the two attempts used different conditions')
        if a['variant'] == b['variant']:
            errors.append(f'{label}: both tools used the same design variant')
        if {a['order'], b['order']} != {1, 2}:
            errors.append(f'{label}: the tool order is not recorded as 1 and 2')
        complete.append((a, b))
    people = Counter(person for person, _ in pairs)
    if len(people) != PARTICIPANTS or any(n != PAIRS_EACH for n in people.values()):
        errors.append(f'the protocol needs {PARTICIPANTS} participants with {PAIRS_EACH} pairs each, found '
                      f'{len(people)} participants and {len(pairs)} pairs')
    first = Counter(a['participant'] for a, _ in complete if a['order'] == 1)
    if any(first[person] != 1 for person in people):
        errors.append('each participant must start once with each tool')
    for side in ('studio', 'reference'):
        builds = {(r['version'], r['build']) for r in rows if (r['tool'] == 'studio') == (side == 'studio')}
        if len(builds) > 1:
            errors.append(f'the {side} attempts used {len(builds)} different builds')
    studio, reference = (tally([r for r in rows if (r['tool'] == 'studio') == own]) for own in (True, False))
    studio['omitted'], reference['omitted'] = omissions['studio'], omissions['reference']
    ratios = sorted(exact(a['seconds']) / exact(b['seconds']) for a, b in complete if succeeded(a) and succeeded(b))
    middle = median(ratios) if ratios else None
    own = [r for r in rows if r['tool'] == 'studio']
    broken = {name: sum(not r['checks'][name] for r in own) for name in SAFETY}
    gates = [
        ('valid records', not errors, f'{len(errors)} problem(s)'),
        ('every fault detected, no false pass, no lost edit', not any(broken.values()),
         ', '.join(f'{n} {name}' for name, n in broken.items() if n) or 'no violations'),
        ('engineering checks', not any(r['outcome'] == 'complete' and not r['checks']['engineering'] for r in own),
         f"{studio['quality_failures']} completed attempt(s) with a failed check"),
        (f'at least {REQUIRED} unassisted Studio successes', studio['unassisted_successes'] >= REQUIRED,
         f"{studio['unassisted_successes']} of {studio['attempts']}"),
        ('no fewer successes than the reference', studio['unassisted_successes'] >= reference['unassisted_successes'],
         f"{studio['unassisted_successes']} against {reference['unassisted_successes']}"),
    ]
    correct = all(passed for _, passed, _ in gates)
    detail = f'{float(middle):.4f} over {len(ratios)} pair(s)' if ratios else 'no pair succeeded with both tools'
    parity = ('median time ratio at most 1.10', middle is not None and middle <= PARITY, detail)
    lead = ('median time ratio at most 0.75', middle is not None and middle <= LEAD, detail)
    return dict(studio=studio, reference=reference, errors=errors,
                ratio=dict(pairs=len(ratios), median=float(middle) if ratios else None,
                           low=float(ratios[0]) if ratios else None, high=float(ratios[-1]) if ratios else None),
                gates=[dict(name=n, passed=bool(p), detail=d) for n, p, d in (*gates, parity, lead)],
                parity=bool(correct and parity[1]), meets_lead_ratio=bool(correct and lead[1]))


def score(data):
    if not isinstance(data, dict) or data.get('schema') != 1 or data.get('kind') != 'studio-workflow-trials' or \
            not isinstance(data.get('attempts'), list) or not all(isinstance(r, dict) for r in data['attempts']):
        raise ValueError('Expected a version 1 studio-workflow-trials file with a list of attempts.')
    if any(type(r.get('rehearsal')) is not bool for r in data['attempts']):
        raise ValueError('Every attempt must say if it is a rehearsal.')
    scored = [r for r in data['attempts'] if not r['rehearsal']]
    identities = Counter(str(r.get('id')) for r in scored)
    groups, errors, loose = defaultdict(list), defaultdict(list), []
    for row in scored:
        found = problems(row)
        if identities[str(row.get('id'))] > 1:
            found.append('duplicate id')
        named = all(isinstance(row.get(k), str) and row[k] for k in ('release', 'job', 'reference'))
        key = (row['release'], row['job'], row['reference']) if named else None
        if found:
            text = f"{row.get('id')}: " + ', '.join(found)
            (errors[key] if key else loose).append(text)
        if key and not found:
            groups[key].append(row)
        elif key:
            groups.setdefault(key, [])
    results = []
    for key in sorted(groups):
        result = score_group(groups[key], errors[key] + loose)
        results.append(dict(zip(('release', 'job', 'comparator'), key), **result))
    # A claimed lead needs two releases, fresh designs and other evaluators.
    leads = []
    for job, reference in sorted({(r['job'], r['comparator']) for r in results}):
        good = [r['release'] for r in results if (r['job'], r['comparator']) == (job, reference) and r['meets_lead_ratio']]
        def used(release, field):
            return {r[field] for r in groups[(release, job, reference)]}
        proven = [(a, b) for i, a in enumerate(good) for b in good[i + 1:]
                  if not used(a, 'pair') & used(b, 'pair') and not used(a, 'evaluator') & used(b, 'evaluator')]
        leads.append(dict(job=job, comparator=reference, releases_meeting_ratio=good, demonstrated=bool(proven),
                          detail='two releases with fresh designs and other evaluators' if proven else
                          'needs two releases that each pass, with fresh designs and other evaluators'))
    return dict(schema=1, kind='studio-workflow-score', attempts=len(scored),
                rehearsals_excluded=len(data['attempts']) - len(scored), unassigned_errors=loose, results=results, leads=leads,
                cadence='measured' if any(r['comparator'].casefold().startswith('cadence') and not r['errors'] for r in results) else 'unmeasured')


def text(report):
    lines = [f"{report['attempts']} attempts scored · {report['rehearsals_excluded']} rehearsals excluded · Cadence {report['cadence']}"]
    lines += ['  Record problem · ' + e for e in report['unassigned_errors']]
    for r in report['results']:
        lines += ['', f"{r['release']} · {r['job']} · Studio against {r['comparator']} · parity {'MET' if r['parity'] else 'NOT MET'}"]
        for side in ('studio', 'reference'):
            lines.append(f"  {side}: " + ', '.join(f"{k.replace('_', ' ')} {v}" for k, v in r[side].items()))
        lines += [f"  {'pass' if g['passed'] else 'FAIL'} · {g['name']} · {g['detail']}" for g in r['gates']]
        lines += ['  Record problem · ' + e for e in r['errors']]
    lines.append('')
    lines += [f"25% lead · {r['job']} against {r['comparator']} · {'DEMONSTRATED' if r['demonstrated'] else 'NOT DEMONSTRATED'} · {r['detail']}"
              for r in report['leads']]
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('trials', type=Path)
    parser.add_argument('--json', action='store_true', help='print the full report as JSON')
    args = parser.parse_args(argv)
    try:
        report = score(json.loads(args.trials.read_text(encoding='utf-8')))
    except (OSError, ValueError) as exc:
        print('Cannot score these trials: ' + str(exc), file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2) if args.json else text(report))
    return 0


if __name__ == '__main__':
    sys.exit(main())
