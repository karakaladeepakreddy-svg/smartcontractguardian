"""Exercise real frontend HTTP endpoints and record real agent/LLM outputs.

Run from the project root with the project's virtualenv. No agent is mocked.
"""
import argparse
import functools
import json
import logging
import os
from pathlib import Path
import sys
import threading
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)
os.environ['PATH'] = str(ROOT / '.venv' / 'Scripts') + os.pathsep + os.environ['PATH']

import requests
from werkzeug.serving import make_server
from frontend_poc import app as backend
from llm_agents.ollama_client import OllamaCompletions


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('contracts', nargs='+')
    parser.add_argument('--label', required=True)
    parser.add_argument('--no-rag', action='store_true')
    args = parser.parse_args()
    evidence = ROOT / 'reports' / 'stabilization' / args.label
    evidence.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(level=logging.INFO)
    logging.getLogger('werkzeug').setLevel(logging.ERROR)
    current = {'case': ''}
    lock = threading.Lock()

    def record(kind, data):
        with lock:
            with (evidence / 'events.jsonl').open('a', encoding='utf-8') as stream:
                stream.write(json.dumps({'time': time.time(), **current, 'kind': kind, 'data': data}, default=str) + '\n')

    def observe(cls, method):
        original = getattr(cls, method)

        @functools.wraps(original)
        def wrapped(self, *positional, **keywords):
            started = time.monotonic()
            record(cls.__name__ + '.' + method + '.request', {'args': positional, 'kwargs': keywords})
            try:
                result = original(self, *positional, **keywords)
                data = result
                if cls is OllamaCompletions:
                    data = {'response': result.choices[0].message.content,
                            'prompt_tokens': result.usage.prompt_tokens,
                            'completion_tokens': result.usage.completion_tokens,
                            'base_url': self.base_url}
                record(cls.__name__ + '.' + method + '.response', {'seconds': time.monotonic() - started, 'result': data})
                return result
            except Exception as exc:
                record(cls.__name__ + '.' + method + '.error', {'error': repr(exc)})
                raise
        setattr(cls, method, wrapped)

    from llm_agents.agents.analyzer import AnalyzerAgent
    from llm_agents.agents.skeptic import SkepticAgent
    from llm_agents.agents.exploiter import ExploiterAgent
    from llm_agents.agents.generator import GeneratorAgent
    from llm_agents.agents.runner import ExploitRunner
    for cls, method in [(OllamaCompletions, 'create'), (AnalyzerAgent, 'analyze'),
                        (SkepticAgent, 'audit_vulnerabilities'), (ExploiterAgent, 'plan_exploit'),
                        (GeneratorAgent, 'generate_poc'), (ExploitRunner, 'run_and_fix_exploit')]:
        observe(cls, method)
    original_emit = backend.socketio.emit

    def emit(event, data=None, *positional, **keywords):
        record('socket.' + event, data)
        return original_emit(event, data, *positional, **keywords)
    backend.socketio.emit = emit
    server = make_server('127.0.0.1', 3000, backend.app, threaded=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = 'http://127.0.0.1:3000'

    def api(method, path, **kwargs):
        response = requests.request(method, base + path, timeout=30, **kwargs)
        try:
            data = response.json()
        except ValueError:
            data = response.text[:200]
        record('http', {'method': method, 'path': path, 'request_json': kwargs.get('json'), 'status': response.status_code, 'response': data})
        response.raise_for_status()
        return data

    try:
        record('ollama.tags', requests.get('http://localhost:11434/api/tags', timeout=10).json())
        record('frontend', {'status': requests.get(base, timeout=10).status_code})
        for filename in args.contracts:
            source = ROOT / filename
            current['case'] = source.name
            with source.open('rb') as stream:
                uploaded = api('POST', '/api/upload-contract', files={'file': (source.name, stream, 'text/plain')})
            job = uploaded['job_id']
            api('POST', '/api/analyze', json={'job_id': job, 'use_rag': not args.no_rag, 'auto_run': True, 'max_retries': 3})
            deadline = time.monotonic() + 1800
            previous = None
            while time.monotonic() < deadline:
                status = requests.get(base + '/api/status/' + job, timeout=10).json()
                if status != previous:
                    record('status', status)
                    print(source.name, status, flush=True)
                    previous = status
                if status['status'] in ('completed', 'error'):
                    break
                time.sleep(1)
            else:
                raise TimeoutError(f'Job {job} exceeded 30 minutes')
            result = api('GET', '/api/results/' + job) if status['status'] == 'completed' else status
            (evidence / (source.stem + '.json')).write_text(json.dumps(result, indent=2), encoding='utf-8')
            print('RESULT', source.name, json.dumps(result.get('results', {}).get('poc_status', status)), flush=True)
    finally:
        server.shutdown()


if __name__ == '__main__':
    main()
