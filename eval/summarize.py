"""Print a Markdown results table for a saved evaluation batch."""

import argparse
import json
from collections import defaultdict
from pathlib import Path

from checks import check_handoff, check_ingredients, check_tool_use


CHECKS = (check_tool_use, check_ingredients, check_handoff)


def score(case, trace):
    checks = [check(case, trace) for check in CHECKS]
    passed = not trace.get('error') and all(result for result in checks if result is not None)
    return checks + [passed]


def cell(values):
    scored = [value for value in values if value is not None]
    if not scored:
        return '—'
    passes = sum(scored)
    flag = ' !' if 0 < passes < len(scored) else ''
    return f'{passes}/{len(scored)}{flag}'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trace', type=Path)
    parser.add_argument('--repeat', type=int, default=3)
    args = parser.parse_args()
    cases = json.loads(Path(__file__).with_name('cases.json').read_text(encoding='utf-8'))
    by_id = {case['id']: case for case in cases}
    results = defaultdict(list)
    with args.trace.open(encoding='utf-8') as trace_file:
        for line in trace_file:
            trace = json.loads(line)
            case = by_id[trace['case_id']]
            results[case['id']].append(score(case, trace))

    print('| Case | Type | Tool use | Ingredients | Handoff | Overall |')
    print('| --- | --- | --- | --- | --- | --- |')
    for case in cases:
        runs = results[case['id']]
        columns = list(zip(*runs)) if runs else [()] * 4
        overall = columns[-1]
        if len(runs) < args.repeat:
            reliability = 'pending'
        elif all(overall):
            reliability = 'reliable'
        elif any(overall):
            reliability = 'inconsistent'
        else:
            reliability = 'always fails'
        checks = ' | '.join(cell(column) for column in columns[:-1])
        print(f"| {case['id']} | {case['type']} | {checks} | {cell(overall)} ({reliability}) |")
    total = [run[-1] for runs in results.values() for run in runs]
    print(f'\nCompleted {len(total)}/{len(cases) * args.repeat} runs. Overall passes {cell(total)}.')


if __name__ == '__main__':
    main()
