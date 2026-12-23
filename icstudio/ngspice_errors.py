"""Name the first actionable cause in an ngspice log. The complete log stays available."""
import re


def _instance(line):
    return line.split()[0] if line.split() else 'a device'


def cause(log):
    """Return one sentence, or an empty string when no known cause is present.

    Input problems come first: ngspice often reports later singular matrices or
    empty circuits that only follow from them.
    """
    if match := re.search(r"could not find include file\s+(\S.*)", log, re.I):
        return f'The file {match[1].strip()} is missing. Relink the model library or restore the file.'
    if match := re.search(r'undefined parameter\s*\[([^\]]+)\]', log, re.I):
        return f'Parameter {match[1]} has no value. Define it in the design variables or correct its name.'
    if match := re.search(r'unknown subckt:\s*(.+)', log, re.I):
        fields = [word for word in match[1].split() if '=' not in word]
        return f'{_instance(match[1])} uses subcircuit {fields[-1]}, which no loaded library defines. Check the name, library and corner.'
    if match := re.search(r"can't find model '([^']+)' from line\s*\n?\s*(.*)", log, re.I):
        return f'{_instance(match[2])} uses model {match[1]}, which no loaded library defines. Check the model name, library and corner.'
    if match := re.search(r"unable to find definition of model\s+'?([^\s']+)", log, re.I):
        return f'No loaded library defines model {match[1]}. Check the model name, library and corner.'
    nodes = list(dict.fromkeys(n.lower() for n in re.findall(r'singular matrix:\s*check nodes?\s+(\S+)', log, re.I)))
    if nodes:
        branches = [n.split('#')[0] for n in nodes if n.endswith('#branch')]
        if branches:
            return f'{branches[0]} is in a loop of ideal voltage sources or inductors. Add series resistance or remove the parallel source.'
        return f'Net {nodes[0]} has no DC path to ground. Check its connections, or add a large resistor to ground.'
    if match := re.search(r'timestep too small(?:;\s*time = ([^,;\s]+))?', log, re.I):
        node = re.search(r'trouble with\s+(?:node\s+)?"?([^\s":]+)', log, re.I)
        place = (f' at {match[1]} s' if match[1] else '') + (f' near {node[1]}' if node else '')
        return f'The solver could not take a small enough step{place}. Use finite rise and fall times, and check the starting bias.'
    if re.search(r'no convergence|failed to converge|iteration limit reached|gmin stepping failed', log, re.I):
        return 'The operating point did not converge. Check supply polarity, device dimensions, corner and bulk connections.'
    return ''
