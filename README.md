# Meeting_1223_pilot_1

Small pilot preparation for UML activity-diagram evaluation and evidence-guided repair.

- [Case candidates and review boundaries](CASE_SELECTION.md)
- [Fixed source versions and hashes](source_manifest.json)
- [Pilot protocol](docs/PILOT_PROTOCOL.md)
- [Evaluation definitions and limits](docs/EVALUATION.md)
- [Gold draft gallery](review.html)
- [Preparation status and remaining review](docs/PREPARATION_STATUS.md)

## Local model

Install and open Ollama on macOS, then download the local model:

```sh
ollama pull gemma3:4b
```

Run the setup check from this directory:

```sh
python3 tools/smoke_local_model.py
```

This sends two independent requests to `127.0.0.1:11434` and saves the exact
requests, responses, model metadata, timing, PlantUML source, JSON graph, and
loaded-model GPU state under `setup_check/`.
The library-return example is unrelated to the selected pilot cases. It checks
connectivity, basic output, and the JSON graph profile; it is not a formal pilot run or a full UML
validator. No Python packages or paid API keys are required.

If the server is not running, this command starts it, downloads any missing model
layers, and performs the setup check:

```sh
sh tools/start_local_model.sh
```

## Prepare and review

Graph rendering uses local `dot` when available; a standard-library SVG fallback
also works without extra packages. Graphviz (`brew install graphviz`) is optional.
Original dataset files stay in ignored `private_sources/` because redistribution
permission is not yet established. Retrieve and verify fixed source files:

```sh
python3 tools/fetch_sources.py
python3 tools/prepare_cases.py
python3 tools/build_review.py
python3 -m unittest discover -s tests -v
```

Open `review.html` locally and record decisions in `docs/gold_review.csv`.
The authored graphs and requirements are review drafts, not approved Gold.

## Plan and execute

```sh
python3 tools/run_pilot.py
```

The default only lists the planned 18 starting graphs and three arms; it makes no
model calls. After user approval of Gold and the protocol:

```sh
python3 tools/run_pilot.py --execute --review-approved
python3 tools/export_human_review.py runs/BATCH_ID
python3 tools/summarize_human.py runs/BATCH_ID
```

Complete the exported worksheet before summarizing. Keep `blind_key.json` separate
from the reviewer. Transport errors stop the batch; they are not silently retried.
Actual runs are ignored by Git by default to preserve raw outputs locally until
reviewed for publication.

## Optional modified B-Match comparison

The core tools use Python's standard library. The earlier modified matcher uses
the existing embedding environment and cache, without another installation:

```sh
../Meeting_1124/BPMN_BMatch_Pilot_AgentPack/.venv/bin/python tools/bmatch_adapter.py cases/P02/gold.graph.json cases/P02/equivalent.graph.json --output /tmp/pilot_bmatch.json
```

This adapted one-to-one node/edge matcher is supplementary; it is not the original
LADEX B-Match and its score is not a final semantic verdict.
