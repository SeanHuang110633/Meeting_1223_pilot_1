"""Finite control-token exploration for the documented pilot subset, not full UML."""
import ast
import collections
import copy
import json
import re
import html
import shutil
import subprocess
from pathlib import Path

TYPES = {"start", "end", "action", "decision", "merge", "fork", "join"}


def validate(graph):
    errors = []
    if not isinstance(graph, dict) or not isinstance(graph.get("nodes"), list) or not isinstance(graph.get("edges"), list):
        return ["schema: nodes and edges must be arrays"]
    nodes = graph["nodes"]
    edges = graph["edges"]
    if not all(isinstance(n, dict) and isinstance(n.get("id"), str) and isinstance(n.get("label"), str) and n.get("type") in TYPES for n in nodes):
        return ["schema: each node needs string id, label and supported type"]
    ids = [n["id"] for n in nodes]
    if len(ids) != len(set(ids)):
        errors.append("duplicate_id")
    if not all(isinstance(e, dict) and e.get("source") in ids and e.get("target") in ids and isinstance(e.get("guard", ""), str) for e in edges):
        return errors + ["edge: invalid source, target or guard"]
    starts = [n["id"] for n in nodes if n["type"] == "start"]
    ends = [n["id"] for n in nodes if n["type"] == "end"]
    if len(starts) != 1:
        errors.append("start_count: pilot requires exactly one start")
    if not ends:
        errors.append("end_count: at least one activity final is required")
    incoming = collections.Counter(e["target"] for e in edges)
    outgoing = collections.Counter(e["source"] for e in edges)
    for n in nodes:
        key, typ = n["id"], n["type"]
        i, o = incoming[key], outgoing[key]
        valid = {
            "start": i == 0 and o == 1,
            "end": i >= 1 and o == 0,
            "action": i == 1 and o == 1,
            "decision": i == 1 and o >= 2,
            "merge": i >= 1 and o == 1,
            "fork": i == 1 and o >= 2,
            "join": i >= 2 and o == 1,
        }[typ]
        if not valid:
            errors.append("degree: " + key + " (" + typ + ")")
        outs = [e for e in edges if e["source"] == key]
        if typ == "decision" and any(not e.get("guard", "").strip() for e in outs):
            errors.append("guard_missing: " + key)
        if typ != "decision" and any(e.get("guard", "").strip() for e in outs):
            errors.append("guard_on_unsupported_node: " + key)
    if len(starts) == 1:
        reached = set(starts)
        for _ in nodes:
            reached |= {e["target"] for e in edges if e["source"] in reached}
        if set(ids) - reached:
            errors.append("unreachable: " + ", ".join(sorted(set(ids) - reached)))
        finishing = set(ends)
        for _ in nodes:
            finishing |= {e["source"] for e in edges if e["target"] in finishing}
        if set(ids) - finishing:
            errors.append("no_path_to_final: " + ", ".join(sorted(set(ids) - finishing)))
    return errors


def guard_value(expression, values):
    """Only literal boolean expressions/comparisons; never eval generated code."""
    def walk(node):
        if isinstance(node, ast.Expression):
            return walk(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (bool, int, float)):
            return node.value
        if isinstance(node, ast.Name) and node.id in values:
            return values[node.id]
        if isinstance(node, ast.Name) and node.id.lower() in ("true", "false"):
            return node.id.lower() == "true"
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            return not walk(node.operand)
        if isinstance(node, ast.BoolOp):
            xs = [bool(walk(v)) for v in node.values]
            if isinstance(node.op, ast.And):
                return all(xs)
            if isinstance(node.op, ast.Or):
                return any(xs)
        if isinstance(node, ast.Compare):
            left = walk(node.left)
            for op, right_node in zip(node.ops, node.comparators):
                right = walk(right_node)
                if isinstance(op, ast.Gt): good = left > right
                elif isinstance(op, ast.GtE): good = left >= right
                elif isinstance(op, ast.Lt): good = left < right
                elif isinstance(op, ast.LtE): good = left <= right
                elif isinstance(op, ast.Eq): good = left == right
                elif isinstance(op, ast.NotEq): good = left != right
                else: raise ValueError("unsupported comparison")
                if not good: return False
                left = right
            return True
        raise ValueError("unsupported guard or missing variable")
    return bool(walk(ast.parse(expression, mode="eval")))


def normalize(text):
    return re.sub(r"[^a-z0-9]+", "", text.lower())


def explore(graph, scenario, aliases, max_states=20000, max_steps=100, *, policy=None):
    nodes, edges = graph["nodes"], graph["edges"]
    by_id = {n["id"]: n for n in nodes}
    inc = {n["id"]: [i for i,e in enumerate(edges) if e["target"] == n["id"]] for n in nodes}
    out = {n["id"]: [i for i,e in enumerate(edges) if e["source"] == n["id"]] for n in nodes}
    names = {normalize(v): k for k, vs in aliases.items() for v in vs}
    mapping = {n["id"]: names.get(normalize(n["label"])) for n in nodes if n["type"] == "action"}
    config = policy or {}
    notes = {}
    implicit = config.get("decision_action")
    for nid, node in by_id.items():
        label = node["label"]
        if node["type"] == "action":
            if label in config.get("ordered_actions", {}):
                ordered = config["ordered_actions"][label]
                if not ordered or not set(ordered) <= aliases.keys():
                    raise ValueError("Invalid ordered action mapping")
                notes[nid] = dict(kind="ordered_actions", actions=ordered)
            elif label in config.get("context_only", []):
                notes[nid] = dict(kind="context_only", actions=[])
        elif implicit and node["type"] == "decision" and label == implicit["label"]:
            source = edges[inc[nid][0]]["source"]
            guards = [edges[i]["guard"] for i in out[nid]]
            var = implicit["variable"]
            if mapping.get(source) == implicit["after"] and all(
                    re.search(r"\b" + re.escape(var) + r"\b", g) for g in guards):
                notes[nid] = dict(kind="decision_action", actions=[implicit["action"]])
    unresolved = [by_id[k]["label"] for k,v in mapping.items() if v is None and k not in notes]
    repeated = set()
    # An artificial input token enables the initial node exactly once.
    start = next(n["id"] for n in nodes if n["type"] == "start")
    queue = collections.deque([(tuple([0]*len(edges)), (), (), 0, False)])
    seen, complete, deadlocks, unknown, enabled_sets = set(), [], [], [], []
    while queue:
        if len(seen) >= max_states:
            unknown.append("state_limit"); break
        marking, trace, counts_tuple, steps, started = queue.popleft()
        counts = dict(counts_tuple)
        signature = (marking, trace, counts_tuple, started)
        if signature in seen: continue
        seen.add(signature)
        enabled = sorted({a for k in by_id if any(marking[i] for i in inc[k])
                          for a in notes.get(k, {}).get("actions", [mapping.get(k)])[:1] if a})
        if enabled and enabled not in enabled_sets:
            enabled_sets.append(enabled)
        if steps >= max_steps:
            unknown.append("step_limit"); continue
        advanced = False
        for nid, node in by_id.items():
            typ = node["type"]
            if typ == "start":
                inputs = [[]] if nid == start and not started else []
            elif typ == "join":
                inputs = [inc[nid]] if all(marking[i] > 0 for i in inc[nid]) else []
            else:
                inputs = [[i] for i in inc[nid] if marking[i] > 0]
            for consumed in inputs:
                branches = [out[nid]]
                next_counts = dict(counts)
                if typ == "decision":
                    local_values = dict(scenario.get("values", {}))
                    for key, sequence in scenario.get("sequences", {}).items():
                        anchor = config.get("cycle_start", {}).get(key)
                        index = trace.count(anchor) - 1 if anchor else counts.get(nid, 0)
                        if anchor and any(re.search(r"\b" + re.escape(key) + r"\b", edges[i]["guard"]) for i in out[nid]):
                            marker = ("cycle", key, index)
                            if marker in counts:
                                repeated.add(nid)
                            next_counts[marker] = 1
                        if not 0 <= index < len(sequence):
                            local_values.pop(key, None)
                        else:
                            local_values[key] = sequence[index]
                    try:
                        branches = [[i] for i in out[nid] if guard_value(edges[i]["guard"], local_values)]
                    except (ValueError, SyntaxError, TypeError):
                        unknown.append("unsupported_or_exhausted_guard: " + nid)
                        advanced = True
                        continue
                    if len(branches) != 1:
                        # The selected deterministic scenarios require disjoint/exhaustive guards.
                        unknown.append("nonexclusive_or_uncovered_guard: " + nid)
                        advanced = True
                        continue
                    next_counts[nid] = counts.get(nid, 0) + 1
                for produced in branches:
                    advanced = True
                    new_trace = trace
                    if nid in notes:
                        new_trace += tuple(notes[nid]["actions"])
                    elif typ == "action": new_trace += (mapping.get(nid) or "UNMAPPED:" + node["label"],)
                    if typ == "end":
                        complete.append(list(new_trace))
                        continue  # UML activity final stops all remaining tokens.
                    tokens = list(marking)
                    for i in consumed: tokens[i] -= 1
                    for i in produced: tokens[i] += 1
                    if max(tokens, default=0) > 2:
                        unknown.append("token_limit"); continue
                    queue.append((tuple(tokens), new_trace, tuple(sorted(next_counts.items(), key=repr)), steps+1, True))
        if not advanced:
            deadlocks.append(list(trace))
    return {"complete_paths": complete, "deadlocks": deadlocks, "unknown": sorted(set(unknown)),
            "interpretations": notes, "repeated_decisions": sorted(repeated),
            "unmapped_actions": unresolved, "enabled_action_sets":enabled_sets, "states": len(seen)}


def check_rule(rule, trace, scenario):
    kind = rule["kind"]
    a = rule.get("a")
    if kind == "occurs": return a in trace
    if kind == "absent": return a not in trace
    if kind == "precedence":
        b = rule["b"]
        return all(a in trace[:i] for i,v in enumerate(trace) if v == b)
    if kind == "conditional_occurs":
        wanted = guard_value(rule["condition"], scenario.get("values", {}))
        return (a in trace) == wanted
    if kind == "count": return trace.count(a) == rule["n"]
    if kind == "per_cycle":
        # Every repeated entry must traverse the specified segment before the next entry/final.
        starts = [i for i,v in enumerate(trace) if v == a]
        for left,right in zip(starts, starts[1:] + [len(trace)]):
            segment = trace[left:right]
            expected = rule["segment"]
            if [v for v in segment if v in expected] != expected: return False
        return bool(starts)
    raise ValueError("unsupported rule: " + kind)


def evaluate(graph, specification, *, embedding=False, luna=None):
    """Preserve raw format failures, additionally diagnose safe single-token merges."""
    errors = validate(graph)
    if errors:
        result = {"format_status":"invalid", "format_errors":errors, "requirements":[], "needs_human_review":True}
        if not all(e.startswith("degree: ") for e in errors):
            return result
        if any(n["type"] in ("fork","join") for n in graph["nodes"]):
            return result
        fixed = copy.deepcopy(graph)
        ids = {n["id"] for n in graph["nodes"]}
        repairs = []
        for node in graph["nodes"]:
            nid = node["id"]
            incoming = [e for e in fixed["edges"] if e["target"] == nid]
            if node["type"] != "action" or len(incoming)<2:
                continue
            mid = "merge_" + nid
            while mid in ids:
                mid += "_"
            ids.add(mid)
            for edge in incoming:
                edge["target"] = mid
            fixed["nodes"].append({"id":mid,"type":"merge","label":""})
            fixed["edges"].append({"source":mid,"target":nid,"guard":""})
            repairs.append({"before":nid,"merge":mid})
        if repairs and not validate(fixed):
            result["format_recheck"] = dict(repairs=repairs, graph=fixed,
                evaluation=evaluate(fixed, specification, embedding=embedding, luna=luna))
        return result
    aliases = copy.deepcopy(specification["aliases"])
    matches = {}
    if embedding and luna is not None:
        raise ValueError("Select one semantic matcher")
    if embedding or luna is not None:
        from semantic import suggest
        known = {normalize(v) for vs in aliases.values() for v in vs}
        for node in graph["nodes"]:
            label = node["label"]
            if node["type"] != "action" or normalize(label) in known:
                continue
            if luna is None:
                suggestion = suggest(label, specification["aliases"])
            else:
                suggestion = dict(luna.get(label, {"match":None,"reason":"missing"}), label=label, model="gpt-5.6-luna")
                if suggestion["match"] is not None and suggestion["match"] not in aliases:
                    raise ValueError("Unknown matched action")
            matches[node["id"]] = suggestion
            if suggestion["match"]:
                aliases[suggestion["match"]].append(label)
    return score_valid(graph, specification, aliases, matches)


def repair_evidence(evaluation):
    recheck = evaluation.get("format_recheck")
    scored = recheck["evaluation"] if recheck else evaluation
    evidence = {"format_errors":evaluation.get("format_errors", []),
                "violations":[r for r in scored.get("requirements", []) if r["status"]=="violated"]}
    evidence["violations"].extend(scored.get("decision_violations", []))
    if recheck:
        evidence["tested_after_inserting_merges"] = recheck["repairs"]
    return evidence


def local_status(rule, scenario, sim, bad):
    """Only settle rules whose outcome cannot change with an unknown action."""
    yes = "supported_on_tested_paths"
    if rule["kind"] == "concurrent_enable":
        return ("pending", None) if bad or sim["unknown"] or sim["deadlocks"] or not sim["complete_paths"] else (yes, None)
    pending = bool(sim["unknown"] or sim["deadlocks"] or not sim["complete_paths"])
    for path in sim["complete_paths"]:
        ok = check_rule(rule, path, scenario)
        if any(x.startswith("UNMAPPED:") for x in path):
            kind, a = rule["kind"], rule["a"]
            if kind in ("occurs", "absent", "conditional_occurs") and a in path:
                pass
            elif kind == "count" and path.count(a) > rule["n"]:
                pass
            elif kind == "precedence" and a in path and not any(
                    x.startswith("UNMAPPED:") for x in path[:path.index(a)]):
                pass
            else:
                pending = True
                continue
        if not ok:
            return "violated", path
    return ("pending" if pending else yes), None


def score_valid(graph, specification, aliases, matches):
    simulations, results = {}, []
    for scenario in specification["scenarios"]:
        simulations[scenario["id"]] = explore(graph, scenario, aliases, policy=specification.get("policy"))
    for rule in specification["rules"]:
        scenario = next(s for s in specification["scenarios"] if s["id"] == rule["scenario"])
        sim = simulations[scenario["id"]]
        paths = sim["complete_paths"]
        if rule['kind']=='concurrent_enable':
            pair = {rule['a'],rule['b']}
            found = any(pair.issubset(set(s)) for s in sim['enabled_action_sets'])
            bad = None if found else {"missing_enabled_pair":sorted(pair)}
        else:
            bad = next((p for p in paths if not check_rule(rule,p,scenario)), None)
        status = "violated" if bad is not None else "supported_on_tested_paths"
        if bad is None and (not paths or sim["unknown"] or sim["unmapped_actions"] or sim["deadlocks"]): status = "pending"
        if sim["unmapped_actions"]: status = "pending"  # A name mismatch is not proof of omission.
        if rule['kind']=='concurrent_enable' and bad is not None and sim['unknown']: status='pending'
        if "policy" in specification and sim["unmapped_actions"]:
            status, bad = local_status(rule, scenario, sim, bad)
        results.append({"id":rule["id"], "status":status, "witness":bad, "scenario":scenario["id"]})
    extra = {}
    policy = specification.get("policy", {})
    if policy.get("stable_across"):
        from redundancy import detect
        extra["decision_violations"] = list(detect(graph, aliases, policy, simulations, guard_value, normalize))
    return {**extra,"action_matches":matches,"format_status":"valid", "format_errors":[], "requirements":results, "simulations":simulations,
            "needs_human_review":True, "scope":"Finite test scenarios; not full semantic correctness or soundness proof"}


def portable_svg(graph,target):
    """Simple local layout fallback; layout does not participate in evaluation."""
    ids=[n['id'] for n in graph['nodes']];adj={k:[] for k in ids}
    for e in graph['edges']:adj[e['source']].append(e['target'])
    visited,active,back=set(),set(),set()
    def visit(n):
        visited.add(n);active.add(n)
        for child in adj[n]:
            if child in active:back.add((n,child))
            elif child not in visited:visit(child)
        active.remove(n)
    for n in ids:
        if n not in visited:visit(n)
    rank={n:0 for n in ids};degree={n:0 for n in ids}
    for e in graph['edges']:
        if (e['source'],e['target']) not in back:degree[e['target']]+=1
    queue=collections.deque(n for n in ids if degree[n]==0)
    while queue:
        n=queue.popleft()
        for child in adj[n]:
            if (n,child) in back:continue
            rank[child]=max(rank[child],rank[n]+1);degree[child]-=1
            if degree[child]==0:queue.append(child)
    groups=collections.defaultdict(list)
    for n in ids:groups[rank[n]].append(n)
    width=max(620,max(len(v) for v in groups.values())*300+180);height=(max(rank.values())+1)*130+80
    pos={n:((j+1)*width/(len(group)+1),60+r*130) for r,group in groups.items() for j,n in enumerate(group)}
    shapes={n['id']:n['type'] for n in graph['nodes']}
    half=lambda n: 28 if shapes[n] in ['action','decision'] else 5 if shapes[n] in ['fork','join'] else 12
    side=lambda n:110 if shapes[n] in ['action','fork','join'] else 45 if shapes[n] in ['decision','merge'] else 12
    esc=lambda s:html.escape(str(s))
    parts=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
           '<defs><marker id="arrow" markerWidth="10" markerHeight="8" refX="9" refY="4" orient="auto"><path d="M0,0 L10,4 L0,8Z" fill="#222"/></marker></defs>',
           '<rect width="100%" height="100%" fill="white"/>']
    pairs=collections.Counter((e['source'],e['target']) for e in graph['edges'])
    pair_seen=collections.Counter()
    for i,e in enumerate(graph['edges']):
        a,b=e['source'],e['target'];x1,y1=pos[a];x2,y2=pos[b]
        if pairs[(a,b)]>1:
            direction=-1 if pair_seen[(a,b)]%2==0 else 1
            pair_seen[(a,b)]+=1
            outer=x1+direction*140
            path=f'M{x1+direction*side(a)},{y1} H{outer} V{y2} H{x2+direction*side(b)}'
            tx,ty=outer+5,(y1+y2)/2
        elif rank[b]<=rank[a]:
            outer=30+(i%3)*15
            path=f'M{x1-side(a)},{y1} H{outer} V{y2} H{x2-side(b)}'
            tx,ty=outer+8,(y1+y2)/2
        elif rank[b]>rank[a]+1:
            outer=width-30-(i%2)*15
            path=f'M{x1+side(a)},{y1} H{outer} V{y2} H{x2+side(b)}'
            tx,ty=outer-145,(y1+y2)/2
        else:
            y1+=half(a);y2-=half(b);mid=(y1+y2)/2
            path=f'M{x1},{y1} C{x1},{mid} {x2},{mid} {x2},{y2}'
            tx,ty=(x1+x2)/2+8,mid-8
        parts.append(f'<path d="{path}" fill="none" stroke="#222" stroke-width="1.5" marker-end="url(#arrow)"/>')
        if e.get('guard'):parts.append(f'<text x="{tx}" y="{ty}" font-family="sans-serif" font-size="12">{esc(e["guard"])}</text>')
    import textwrap
    for n in graph['nodes']:
        x,y=pos[n['id']];typ=n['type']
        if typ=='action':parts.append(f'<rect x="{x-110}" y="{y-28}" width="220" height="56" rx="12" fill="white" stroke="#222" stroke-width="2"/>')
        elif typ in ['decision','merge']:parts.append(f'<polygon points="{x},{y-28} {x+45},{y} {x},{y+28} {x-45},{y}" fill="white" stroke="#222" stroke-width="2"/>')
        elif typ in ['fork','join']:parts.append(f'<rect x="{x-110}" y="{y-4}" width="220" height="8" fill="#222"/>')
        elif typ=='start':parts.append(f'<circle cx="{x}" cy="{y}" r="9" fill="#222"/>')
        else:parts.append(f'<circle cx="{x}" cy="{y}" r="12" fill="white" stroke="#222" stroke-width="2"/><circle cx="{x}" cy="{y}" r="8" fill="#222"/>')
        if typ=='action':
            lines=textwrap.wrap(n['label'],30) or ['']
            for j,line in enumerate(lines):parts.append(f'<text x="{x}" y="{y+5+(j-(len(lines)-1)/2)*16}" text-anchor="middle" font-family="sans-serif" font-size="13">{esc(line)}</text>')
        elif typ=='decision':parts.append(f'<text x="{x+55}" y="{y-10}" font-family="sans-serif" font-size="12">{esc(n["label"])}</text>')
    Path(target).write_text('\n'.join(parts+['</svg>']))


def render(graph, target):
    """Render the explicit graph as UML-style control nodes through local Graphviz."""
    lines = ["digraph activity {", 'rankdir=TB; bgcolor="white"; node [fontname="Helvetica"];']
    quote = lambda x: json.dumps(str(x))
    for n in graph["nodes"]:
        typ = n["type"]
        attributes = {"action": 'shape=box,style=rounded', "start": 'shape=circle,style=filled,fillcolor=black,width=0.15,label=""',
                      "end": 'shape=doublecircle,width=0.2,label=""', "decision": 'shape=diamond', "merge": 'shape=diamond',
                      "fork": 'shape=rect,style=filled,fillcolor=black,height=0.06,width=1,label=""',
                      "join": 'shape=rect,style=filled,fillcolor=black,height=0.06,width=1,label=""'}[typ]
        label = ',label='+quote(n["label"]) if typ in {"action","decision"} else (',label=""' if typ=="merge" else '')
        lines.append(quote(n["id"])+" ["+attributes+label+"];")
    for e in graph["edges"]:
        lines.append(quote(e["source"])+" -> "+quote(e["target"])+" [label="+quote(e.get("guard", ""))+"];")
    lines.append("}")
    dot = "\n".join(lines)
    Path(target).with_suffix(".dot").write_text(dot)
    if shutil.which('dot'):
        subprocess.run(["dot", "-Tsvg", "-o", str(target)], input=dot.encode(), check=True)
    else:
        portable_svg(graph,target)


def parse_response(text):
    # Accept only one whole JSON object, optionally surrounded by a Markdown fence.
    text = text.strip()
    if text.startswith("```") and text.endswith("```"):
        text = "\n".join(text.splitlines()[1:-1])
    return json.loads(text)
