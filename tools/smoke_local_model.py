"""Check local Ollama and save one unrelated PlantUML smoke-test response."""

import json
import time
import urllib.request
from pathlib import Path
from activity import parse_response, validate


BASE_URL = "http://127.0.0.1:11434/api"
MODEL = "gemma3:4b"
OUT = Path(__file__).resolve().parents[1] / "setup_check"


def request(path, data=None):
    payload = None if data is None else json.dumps(data).encode()
    req = urllib.request.Request(
        BASE_URL + path, payload, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=600) as response:
        return json.load(response)


def main():
    OUT.mkdir(exist_ok=True)
    version = request("/version")
    tags = request("/tags")
    details = request("/show", {"model": MODEL})
    prompt = (
        "Generate only PlantUML activity diagram source, including @startuml and "
        "@enduml. Describe exactly this workflow: A library receives a book return, "
        "records the return, and then ends. Use a start node, two separate actions, "
        "and a stop node. Do not add other actions or explanation."
    )
    body = {
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "keep_alive": "5m",
        "options": {"temperature": 0, "seed": 42, "num_ctx": 4096, "num_predict": 512},
    }
    start = time.monotonic()
    response = request("/chat", body)
    elapsed = time.monotonic() - start
    (OUT / "request.json").write_text(json.dumps(body, indent=2) + "\n")
    (OUT / "response.json").write_text(json.dumps(response, indent=2) + "\n")
    (OUT / "environment.json").write_text(
        json.dumps({"version": version, "tags": tags, "details": details}, indent=2) + "\n"
    )
    text = response.get("message", {}).get("content", "")
    (OUT / "model_output.txt").write_text(text + "\n")
    if "@startuml" in text and "@enduml" in text:
        source = text[text.index("@startuml") : text.index("@enduml") + len("@enduml")]
        (OUT / "library_return.puml").write_text(source + "\n")
    tokens = response.get("eval_count", 0)
    duration = response.get("eval_duration", 0) / 1e9
    summary = {
        "model": MODEL,
        "elapsed_seconds": round(elapsed, 2),
        "done": response.get("done"),
        "done_reason": response.get("done_reason"),
        "generated_tokens": tokens,
        "generation_tokens_per_second": round(tokens / duration, 2) if duration else None,
        "has_plantuml_markers": "@startuml" in text and "@enduml" in text,
        "scope": "Setup check only; not a pilot experiment or UML syntax validation",
    }
    if not response.get("done") or not text.strip():
        raise SystemExit("The model did not complete a nonempty response.")
    # A second fresh request tests the actual pilot representation, using no pilot case.
    fmt=(OUT.parent/'prompts/format.txt').read_text()
    json_body=dict(body,messages=[{'role':'user','content':
        'Workflow: A library receives a book return, records the return, and ends. No condition variables.\n'+fmt}])
    json_start=time.monotonic()
    json_response=request('/chat',json_body)
    (OUT/'json_request.json').write_text(json.dumps(json_body,indent=2)+'\n')
    (OUT/'json_response.json').write_text(json.dumps(json_response,indent=2)+'\n')
    try:
        graph=parse_response(json_response.get('message',{}).get('content',''))
        errors=validate(graph)
        (OUT/'library_return.graph.json').write_text(json.dumps(graph,indent=2)+'\n')
    except (ValueError,TypeError) as exc:
        errors=['json_parse: '+str(exc)]
    summary['json_check']={'elapsed_seconds':round(time.monotonic()-json_start,2),'profile_errors':errors,
                           'done':json_response.get('done'),'done_reason':json_response.get('done_reason')}
    summary['json_check_passed']=not errors and bool(json_response.get('done')) and json_response.get('done_reason')!='length'
    (OUT/'inference_state.json').write_text(json.dumps(request('/ps'),indent=2)+'\n')
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))
    print(text)
    if not summary['json_check_passed']:
        raise SystemExit('The JSON profile check did not pass; preserve outputs and inspect before pilot execution.')


if __name__ == "__main__":
    main()
