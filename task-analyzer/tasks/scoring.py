from datetime import date, datetime, timedelta
from typing import List, Dict, Tuple, Any, Optional
import math

def parse_date(value):
    """Try to parse strings or date objects; return date or None."""
    if value is None:
        return None
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        for fmt in ('%Y-%m-%d', '%d-%m-%Y', '%Y/%m/%d', '%d/%m/%Y'):
            try:
                return datetime.strptime(value, fmt).date()
            except Exception:
                continue
    return None

def detect_circular_dependencies(tasks: List[Dict]) -> List[List[int]]:
    """
    Detect cycles among tasks that reference each other by index or 'id' field.
    Returns list of cycles (as lists of task indices).
    We'll normalize: each task may have an 'id' field; otherwise use its index.
    """
    # map id -> index
    id_to_idx = {}
    for i, t in enumerate(tasks):
        tid = t.get('id', i)
        id_to_idx[tid] = i

    # build adjacency
    adj = {i: [] for i in range(len(tasks))}
    for i, t in enumerate(tasks):
        deps = t.get('dependencies') or []
        if not isinstance(deps, list):
            continue
        for d in deps:
            if d in id_to_idx:
                adj[i].append(id_to_idx[d])

    cycles = []
    visited = [0]*len(tasks)  # 0=unseen,1=visiting,2=done
    stack = []

    def dfs(u):
        if visited[u] == 1:
            # found a cycle: capture from stack
            if u in stack:
                idx = stack.index(u)
                cycles.append(stack[idx:] + [u])
            return
        if visited[u] == 2:
            return
        visited[u] = 1
        stack.append(u)
        for v in adj.get(u, []):
            dfs(v)
        stack.pop()
        visited[u] = 2

    for i in range(len(tasks)):
        if visited[i] == 0:
            dfs(i)
    return cycles

def calculate_scores(tasks: List[Dict], strategy: str = 'smart') -> Tuple[List[Dict], List[List[int]]]:
    """
    Compute scores for each task and return modified tasks and cycles detected.
    strategy: 'smart' (balanced), 'fastest' (favor low effort), 'impact' (favor importance), 'deadline' (favor urgency)
    """
    today = date.today()
    cycles = detect_circular_dependencies(tasks)

    # Preprocess: normalize fields and compute base metrics
    normalized = []
    for i, t in enumerate(tasks):
        title = t.get('title') or f'Untitled {i+1}'
        due = parse_date(t.get('due_date'))
        est = t.get('estimated_hours')
        imp = t.get('importance')
        deps = t.get('dependencies') or []
        # Coerce types & defaults
        try:
            est = int(est) if est is not None else 1
            if est < 0: est = abs(est)
        except Exception:
            est = 1
        try:
            imp = int(imp) if imp is not None else 5
            imp = max(1, min(10, imp))
        except Exception:
            imp = 5

        # days until due: negative if overdue
        if due:
            days_until = (due - today).days
        else:
            # If no due date, treat as far future
            days_until = 365 * 10

        normalized.append({
            'orig_index': i,
            'id': t.get('id', i),
            'title': title,
            'due_date': due.isoformat() if due else None,
            'days_until': days_until,
            'estimated_hours': est,
            'importance': imp,
            'dependencies': deps,
            'raw': t,
        })

    # Precompute dependency weight: tasks that are depended-upon by many tasks get bonus
    dep_count = {i: 0 for i in range(len(normalized))}
    id_to_idx = {n['id']: n['orig_index'] for n in normalized}
    for n in normalized:
        for d in n['dependencies']:
            if d in id_to_idx:
                dep_count[id_to_idx[d]] = dep_count.get(id_to_idx[d], 0) + 1

    # Scoring weights per strategy
    strategies = {
        'smart': {'urgency': 0.35, 'importance': 0.35, 'effort': 0.15, 'dependency': 0.15},
        'fastest': {'urgency': 0.25, 'importance': 0.2, 'effort': 0.45, 'dependency': 0.1},
        'impact': {'urgency': 0.2, 'importance': 0.6, 'effort': 0.1, 'dependency': 0.1},
        'deadline': {'urgency': 0.6, 'importance': 0.2, 'effort': 0.1, 'dependency': 0.1},
    }
    w = strategies.get(strategy, strategies['smart'])

    results = []
    for n in normalized:
        score = 0.0
        reasons = []

        # Urgency score: overdue huge score; closer due -> more urgent.
        if n['days_until'] < 0:
            urgency = 1.0 + min(1.0, abs(n['days_until']) / 30.0)  # overdue -> between 1.0 and 2.0
            reasons.append('Overdue (past due date)')
        elif n['days_until'] <= 3:
            urgency = 0.95
            reasons.append('Due very soon')
        elif n['days_until'] <= 14:
            urgency = 0.7
            reasons.append('Due within two weeks')
        elif n['days_until'] <= 60:
            urgency = 0.4
        else:
            urgency = 0.1

        # Importance normalized (1-10) -> 0..1
        importance_norm = n['importance'] / 10.0

        # Effort: lower hours -> treat as quick win -> score inversely proportional
        effort_norm = 1.0 / (1 + math.log(1 + n['estimated_hours']))  # between ~1 and small

        # Dependency: tasks that block many others -> higher
        dependency_norm = min(1.0, dep_count.get(n['orig_index'], 0) / max(1, len(tasks)))

        # Combine with weights (weighted sum)
        score = (w['urgency'] * urgency) + (w['importance'] * importance_norm) + (w['effort'] * effort_norm) + (w['dependency'] * dependency_norm)

        # Normalize to 0-100 for readability
        score_numeric = round(score * 100, 2)

        # Compose explanation
        explanation = []
        explanation.append(f"Urgency: {round(urgency*100,2)}%")
        explanation.append(f"Importance: {n['importance']}/10")
        explanation.append(f"Effort: {n['estimated_hours']}h (quick-win factor {round(effort_norm,2)})")
        if dep_count.get(n['orig_index'], 0) > 0:
            explanation.append(f"Blocks {dep_count[n['orig_index']]} other task(s)")

        results.append({
            'id': n['id'],
            'title': n['title'],
            'due_date': n['due_date'],
            'estimated_hours': n['estimated_hours'],
            'importance': n['importance'],
            'dependencies': n['dependencies'],
            'score': score_numeric,
            'raw_score_components': {
                'urgency': round(urgency, 3),
                'importance_norm': round(importance_norm, 3),
                'effort_norm': round(effort_norm, 3),
                'dependency_norm': round(dependency_norm, 3),
            },
            'explanation': '; '.join(explanation),
            'orig_index': n['orig_index'],
        })

    # Sort by score descending, tie-breaker by urgency (lower days_until is more urgent)
    results.sort(key=lambda r: (r['score'], - (0 if r['due_date'] is None else 1/(1+int(r['raw_score_components']['urgency']*100)))), reverse=True)

    return results, cycles
