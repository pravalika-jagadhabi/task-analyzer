import json
from django.http import JsonResponse, HttpResponseBadRequest
from django.views.decorators.csrf import csrf_exempt
from .scoring import calculate_scores, detect_circular_dependencies, parse_date
from datetime import date

def _validate_task_object(obj, idx):
    """
    Validate minimal required fields and return (is_valid, errors).
    We are tolerant: missing fields get defaults but we warn.
    """
    errors = []
    if not isinstance(obj, dict):
        return False, ["Task must be an object/dictionary."]
    if obj.get('title') in (None, ''):
        errors.append("Missing title.")
    # due_date optional (we treat missing as far future)
    dd = obj.get('due_date')
    if dd is not None:
        if parse_date(dd) is None:
            errors.append("Invalid due_date format. Use YYYY-MM-DD.")
    # importance optional but when present must be 1-10
    imp = obj.get('importance')
    if imp is not None:
        try:
            imp = int(imp)
            if not (1 <= imp <= 10):
                errors.append("importance must be between 1 and 10.")
        except Exception:
            errors.append("importance must be an integer 1-10.")
    # estimated_hours optional
    est = obj.get('estimated_hours')
    if est is not None:
        try:
            est = int(est)
            if est < 0:
                errors.append("estimated_hours must be non-negative.")
        except Exception:
            errors.append("estimated_hours must be an integer.")
    return (len(errors) == 0), errors

@csrf_exempt
def analyze_tasks(request):
    """
    POST /api/tasks/analyze/
    Accepts JSON array of task objects and optional parameter 'strategy' in query or body.
    Returns sorted tasks with scores and detected cycles.
    """
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required.'}, status=405)
    try:
        payload = json.loads(request.body.decode('utf-8') or '[]')
    except Exception:
        return JsonResponse({'error': 'Invalid JSON payload.'}, status=400)

    # Payload can be dict with key 'tasks' or a raw list
    if isinstance(payload, dict) and 'tasks' in payload:
        tasks = payload['tasks']
        strategy = payload.get('strategy', request.GET.get('strategy', 'smart'))
    else:
        tasks = payload
        strategy = request.GET.get('strategy', 'smart')

    if not isinstance(tasks, list):
        return JsonResponse({'error': 'Expecting a list of tasks.'}, status=400)

    # Validate tasks (collect warnings)
    warnings = []
    for i, t in enumerate(tasks):
        valid, errs = _validate_task_object(t, i)
        if not valid:
            warnings.append({'index': i, 'errors': errs})

    results, cycles = calculate_scores(tasks, strategy=strategy)

    response = {
        'strategy': strategy,
        'warnings': warnings,
        'cycles': cycles,
        'results': results,
    }
    return JsonResponse(response, safe=False)

from django.views.decorators.http import require_GET

@require_GET
def suggest_tasks(request):
    """
    GET /api/tasks/suggest/
    Returns top 3 tasks for 'today' and explanation why selected.
    Accepts optional 'strategy' query param.
    """
    # For suggest, we accept tasks via query param 'tasks' as JSON or via POST body — but assignment asked GET. To keep simple:
    tasks_param = request.GET.get('tasks')
    if not tasks_param:
        return JsonResponse({'error': 'Please provide tasks via "tasks" query parameter as JSON.'}, status=400)
    try:
        tasks = json.loads(tasks_param)
    except Exception:
        return JsonResponse({'error': 'Invalid tasks JSON in query param.'}, status=400)
    strategy = request.GET.get('strategy', 'smart')

    results, cycles = calculate_scores(tasks, strategy=strategy)

    # Choose top 3
    top3 = results[:3]
    suggestions = []
    for r in top3:
        reasons = []
        # Compose natural-language explanation
        if r['raw_score_components']['urgency'] >= 0.9:
            reasons.append('Urgent / due very soon or overdue.')
        if r['raw_score_components']['importance_norm'] >= 0.75:
            reasons.append('High impact (importance).')
        if r['raw_score_components']['effort_norm'] > 0.6:
            reasons.append('Quick win (low effort).')
        if 'Blocks' in r['explanation']:
            reasons.append('Blocks other tasks.')
        if not reasons:
            reasons.append('Balanced priority by algorithm.')

        suggestions.append({
            'id': r['id'],
            'title': r['title'],
            'score': r['score'],
            'explanation': '; '.join(reasons),
            'details': {
                'due_date': r['due_date'],
                'estimated_hours': r['estimated_hours'],
                'importance': r['importance'],
                'dependencies': r['dependencies'],
            }
        })
    return JsonResponse({'strategy': strategy, 'cycles': cycles, 'suggestions': suggestions})
