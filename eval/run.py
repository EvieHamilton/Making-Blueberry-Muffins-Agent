"""Run the muffin skill and its Hermes tool schema against local Ollama."""

import argparse
import hashlib
import importlib.util
import json
import time
from pathlib import Path
from urllib.request import Request, urlopen

from checks import check_handoff, check_ingredients, check_tool_use


ROOT = Path(__file__).resolve().parents[1]
URL = 'http://127.0.0.1:11434/api/chat'
TEMPERATURE = 0.3


def load_tool():
    path = ROOT / 'tools/blueberry-muffin-scaler/__init__.py'
    spec = importlib.util.spec_from_file_location('muffin_scaler', path)
    plugin = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(plugin)
    return plugin


def run_case(case, skill, plugin, model):
    messages = [{'role': 'system', 'content': skill}, {'role': 'user', 'content': case['prompt']}]
    calls = []
    for _ in range(4):
        payload = {
            'model': model, 'messages': messages, 'stream': False, 'think': False,
            'tools': [{'type': 'function', 'function': plugin.SCHEMA}],
            'options': {'temperature': TEMPERATURE, 'num_ctx': 4096, 'num_predict': 512},
        }
        request = Request(URL, data=json.dumps(payload).encode(), headers={'Content-Type': 'application/json'})
        with urlopen(request, timeout=180) as response:
            reply = json.load(response)['message']
        messages.append(reply)
        if not reply.get('tool_calls'):
            return {'answer': reply.get('content', ''), 'calls': calls, 'messages': messages[1:]}
        for call in reply['tool_calls']:
            function = call['function']
            name, args = function['name'], function['arguments']
            if name == plugin.SCHEMA['name'] and isinstance(args, dict):
                result = plugin.handle_scale(args)
            else:
                result = json.dumps({'error': 'Invalid or unavailable tool.'})
            calls.append({'name': name, 'args': args, 'result': json.loads(result)})
            messages.append({'role': 'tool', 'tool_name': name, 'content': result})
    return {'answer': '', 'calls': calls, 'messages': messages[1:], 'error': 'Turn limit exceeded'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model', default='qwen3.5:4b')
    parser.add_argument('--repeat', type=int, default=3)
    parser.add_argument('--case', action='append', help='Select one or more case IDs')
    parser.add_argument('--skill', type=Path, default=ROOT / 'skill/SKILL.md')
    parser.add_argument('--out', type=Path, required=True, help='Trace file')
    parser.add_argument('--resume', action='store_true', help='Skip trials already saved in the trace')
    args = parser.parse_args()
    cases = json.loads((ROOT / 'eval/cases.json').read_text(encoding='utf-8'))
    if args.case:
        cases = [case for case in cases if case['id'] in args.case]
    if args.repeat < 1 or not cases:
        parser.error('Select at least one matching case and a positive repeat count.')
    skill = args.skill.read_text(encoding='utf-8')
    skill_hash = hashlib.sha256(skill.encode()).hexdigest()
    plugin = load_tool()
    completed = set()
    if args.resume and args.out.exists():
        with args.out.open(encoding='utf-8') as saved:
            for line in saved:
                trace = json.loads(line)
                if (trace['model'] != args.model or trace['temperature'] != TEMPERATURE
                        or trace.get('skill_sha256', skill_hash) != skill_hash):
                    parser.error('Existing traces use a different model, temperature, or skill.')
                completed.add((trace['case_id'], trace['repeat']))
    mode = 'a' if args.resume else 'x'
    with args.out.open(mode, encoding='utf-8') as output:
        for repeat in range(1, args.repeat + 1):
            for case in cases:
                if (case['id'], repeat) in completed:
                    continue
                start = time.monotonic()
                trace = run_case(case, skill, plugin, args.model)
                trace.update(case_id=case['id'], repeat=repeat, model=args.model, skill_sha256=skill_hash,
                             temperature=TEMPERATURE, elapsed_seconds=round(time.monotonic() - start, 2))
                trace['checks'] = {check.__name__: check(case, trace)
                                   for check in (check_tool_use, check_ingredients, check_handoff)}
                trace['pass'] = not trace.get('error') and all(
                    outcome for outcome in trace['checks'].values() if outcome is not None)
                output.write(json.dumps(trace, ensure_ascii=False) + '\n')
                output.flush()
                print(f"{case['id']} {repeat}: {'pass' if trace['pass'] else 'fail'}", flush=True)


if __name__ == '__main__':
    main()
