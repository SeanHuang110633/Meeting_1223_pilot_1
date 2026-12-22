"""Offline control-flow subset. Adapted from activity.explore and score_valid; no model calls."""
import collections
import copy
import re
import activity as v1
from activity import normalize, guard_value, check_rule, local_status

def explore(graph, scenario, aliases, max_states=20000, max_steps=100, *, policy=None, formal=False):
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
        elif implicit and inc[nid] and node["type"] == "decision" and label == implicit["label"]:
            source = edges[inc[nid][0]]["source"]
            guards = [edges[i]["guard"] for i in out[nid]]
            var = implicit["variable"]
            if mapping.get(source) == implicit["after"] and all(
                    re.search(r"\b" + re.escape(var) + r"\b", g) for g in guards):
                notes[nid] = dict(kind="decision_action", actions=[implicit["action"]])
    unresolved = [by_id[k]["label"] for k,v in mapping.items() if v is None and k not in notes]
    blocked = []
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
        enabled = sorted({a for k in by_id if inc[k] and (all if by_id[k]["type"] in ("action","join") else any)(marking[i] for i in inc[k])
                          for a in notes.get(k, {}).get("actions", [mapping.get(k)])[:1] if a})
        if enabled and enabled not in enabled_sets:
            enabled_sets.append(enabled)
        if steps >= max_steps:
            unknown.append("step_limit"); continue
        stalled = []
        advanced = False
        for nid, node in by_id.items():
            typ = node["type"]
            if typ == "start":
                inputs = [[]] if nid == start and not started else []
            elif typ in ("action","join"):
                inputs = [inc[nid]] if inc[nid] and all(marking[i] > 0 for i in inc[nid]) else []
            else:
                inputs = [[i] for i in inc[nid] if marking[i] > 0]
            for consumed in inputs:
                branches = [out[nid]]
                next_counts = dict(counts)
                if typ == "decision" or any(edges[i].get("guard","").strip() for i in out[nid]):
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
                        allowed = [i for i in out[nid] if not edges[i]["guard"].strip() or guard_value(edges[i]["guard"], local_values)]
                        branches = [[i] for i in allowed] if typ=="decision" else [allowed] if allowed else []
                    except (ValueError, SyntaxError, TypeError):
                        unknown.append("unsupported_or_exhausted_guard: " + nid)
                        advanced = True
                        continue
                    if not branches and formal:
                        stalled.append(nid)
                        continue
                    if not branches:
                        blocked.append(dict(node=nid,reason="no_enabled_exit"))
                        deadlocks.append(list(trace))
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
            if started and not any(marking):
                # All flows finished without requiring an explicit ActivityFinal.
                complete.append(list(trace))
            else:
                deadlocks.append(list(trace))
                blocked.extend(dict(node=k,reason="no_enabled_exit") for k in stalled)
                for k, incoming in inc.items():
                    if k in stalled: continue
                    if any(marking[i] for i in incoming):
                        blocked.append(dict(node=k,reason="waiting_for_all_inputs",
                            arrived=[edges[i]["source"] for i in incoming if marking[i]],
                            missing=[edges[i]["source"] for i in incoming if not marking[i]]))
    return {"blocked":blocked, "complete_paths": complete, "deadlocks": deadlocks, "unknown": sorted(set(unknown)),
            "interpretations": notes, "repeated_decisions": sorted(repeated),
            "unmapped_actions": unresolved, "enabled_action_sets":enabled_sets, "states": len(seen)}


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


def preflight(graph):
    errors = v1.validate(graph)
    for error in errors:
        if error.startswith(('schema:', 'duplicate_id', 'edge:')):
            return dict(state='invalid', layer='data', evidence=errors)
    graph = copy.deepcopy(graph)
    inc, out = collections.Counter(), collections.Counter()
    for e in graph['edges']:
        e.setdefault('guard', '')
        inc[e['target']] += 1
        out[e['source']] += 1
    structural, unsupported = [], []
    for n in graph['nodes']:
        k,t = n['id'],n['type']
        i,o = inc[k],out[k]
        if ((t=='start' and i) or (t=='end' and o)
            or (t in ('join','merge') and o!=1) or (t=='fork' and i!=1)
            or (t=='decision' and (i!=1 or o<1))):
            structural.append([k,t,i,o])
        if not i and t!='start':
            unsupported.append(k)
    if structural:
        return dict(state='invalid',layer='structure',evidence=structural)
    if unsupported or any(e.startswith(('start_count','end_count')) for e in errors):
        return dict(state='pending',layer='scope',warnings=errors,evidence=unsupported)
    return dict(state="ready",graph=graph,warnings=errors)


def evaluate(graph, spec, matches=None):
    initial=preflight(graph)
    if initial['state']!='ready': return initial
    graph,errors=initial['graph'],initial['warnings']
    aliases=copy.deepcopy(spec['aliases'])
    for key,m in (matches or {}).items():
        if m.get('match') in aliases:
            assert any(n['id']==key and n['label']==m['label'] for n in graph['nodes'])
            aliases[m['match']].append(m['label'])
    ev=score_valid(graph,spec,aliases,matches or {})
    sims=ev['simulations']
    stops={k:s['deadlocks'] for k,s in sims.items() if s['deadlocks']}
    bad=v1.repair_evidence(ev)['violations']
    unknown={k:s['unknown'] for k,s in sims.items() if s['unknown']}
    if stops:
        state,layer='failed','behavior'
    elif bad:
        state,layer='failed','requirements'
    elif unknown or any(r['status']=='pending' for r in ev['requirements']):
        state,layer='pending','unresolved'
    else:
        state,layer='pass','tested'
    return dict(state=state,layer=layer,warnings=errors,evidence=stops or bad,
                blocked={k:s['blocked'] for k,s in sims.items() if s['blocked']},unknown=unknown,unmapped=next(iter(sims.values()))['unmapped_actions'],
                requirements=ev['requirements'])
