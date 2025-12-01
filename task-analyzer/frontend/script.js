// Client-side logic to manage tasks list, call API, and render results.

const taskListEl = document.getElementById('taskList');
const addTaskBtn = document.getElementById('addTaskBtn');
const analyzeBtn = document.getElementById('analyzeBtn');
const bulkInput = document.getElementById('bulkInput');
const resultsEl = document.getElementById('results');
const suggestionsEl = document.getElementById('suggestions');
const loadingEl = document.getElementById('loading');
const strategySelect = document.getElementById('strategySelect');

let tasks = [];

function renderTaskList(){
    taskListEl.innerHTML = '';
    tasks.forEach((t, idx) => {
        const li = document.createElement('li');
        li.innerHTML = `<div><strong>${t.title || 'Untitled'}</strong> <small>id:${t.id ?? idx}</small><div style="font-size:12px;color:#6b7280">${t.due_date || 'No due date'} • ${t.estimated_hours}h • imp:${t.importance}</div></div>
        <div>
            <button data-idx="${idx}" class="remove">Remove</button>
        </div>`;
        taskListEl.appendChild(li);
    });
}

taskListEl.addEventListener('click', (e)=>{
    if(e.target.classList.contains('remove')){
        const idx = parseInt(e.target.dataset.idx);
        tasks.splice(idx,1);
        renderTaskList();
    }
});

addTaskBtn.addEventListener('click', ()=>{
    const title = document.getElementById('title').value.trim();
    const due_date = document.getElementById('due_date').value || null;
    const estimated_hours = document.getElementById('estimated_hours').value || 1;
    const importance = document.getElementById('importance').value || 5;
    const depsRaw = document.getElementById('dependencies').value.trim();
    const dependencies = depsRaw ? depsRaw.split(',').map(s => {
        const v = s.trim();
        return isNaN(v) ? v : Number(v);
    }) : [];

    const id = tasks.length ? (Math.max(...tasks.map(t=>t.id || 0))+1) : 1;

    tasks.push({
        id,
        title,
        due_date,
        estimated_hours: Number(estimated_hours),
        importance: Number(importance),
        dependencies
    });
    renderTaskList();

    // reset
    document.getElementById('title').value = '';
    document.getElementById('due_date').value = '';
    document.getElementById('estimated_hours').value = '';
    document.getElementById('importance').value = '';
    document.getElementById('dependencies').value = '';
});

analyzeBtn.addEventListener('click', async ()=>{
    // If bulk JSON provided, override tasks
    if(bulkInput.value.trim()){
        try {
            const parsed = JSON.parse(bulkInput.value);
            if(!Array.isArray(parsed)){
                alert('Bulk input must be a JSON array of tasks.');
                return;
            }
            tasks = parsed;
            renderTaskList();
        } catch(err){
            alert('Invalid JSON in bulk input.');
            return;
        }
    }

    if(tasks.length === 0){
        alert('Add at least one task or paste JSON.');
        return;
    }

    const strategy = strategySelect.value;
    loadingEl.classList.remove('hidden');
    resultsEl.innerHTML = '';
    suggestionsEl.innerHTML = '';

    try {
        const resp = await fetch('/api/tasks/analyze/?strategy=' + strategy, {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(tasks)
        });
        const data = await resp.json();
        loadingEl.classList.add('hidden');
        if(resp.status !== 200){
            alert(data.error || 'Failed to analyze tasks.');
            return;
        }
        displayResults(data.results);
        // Also call suggestions endpoint (GET expects tasks in query param)
        const q = encodeURIComponent(JSON.stringify(tasks));
        const sResp = await fetch(`/api/tasks/suggest/?tasks=${q}&strategy=${strategy}`);
        const sData = await sResp.json();
        if(sResp.status === 200){
            displaySuggestions(sData.suggestions);
        } else {
            suggestionsEl.innerHTML = `<div class="card">No suggestions: ${sData.error || ''}</div>`;
        }
    } catch(err){
        loadingEl.classList.add('hidden');
        console.error(err);
        alert('Error calling API. Is the Django server running?');
    }
});

function displayResults(results){
    resultsEl.innerHTML = '';
    results.forEach(r => {
        const card = document.createElement('div');
        card.className = 'card ' + priorityClass(r.score);
        card.innerHTML = `<div style="display:flex;justify-content:space-between;align-items:center">
            <div>
              <h3 style="margin:0">${r.title}</h3>
              <div style="font-size:12px;color:#6b7280">${r.due_date || 'No due date'} • ${r.estimated_hours}h • imp:${r.importance}</div>
            </div>
            <div style="text-align:right">
              <div style="font-weight:700">${r.score}</div>
              <div style="font-size:12px;color:#6b7280">score</div>
            </div>
          </div>
          <div style="margin-top:8px;font-size:13px;color:#334155">${r.explanation}</div>`;
        resultsEl.appendChild(card);
    });
}

function displaySuggestions(suggestions){
    suggestionsEl.innerHTML = '';
    suggestions.forEach(s => {
        const el = document.createElement('div');
        el.className = 'card priority-high';
        el.innerHTML = `<strong>${s.title} (${s.score})</strong><div style="font-size:13px;color:#6b7280">${s.explanation}</div>`;
        suggestionsEl.appendChild(el);
    });
}

function priorityClass(score){
    if(score >= 80) return 'priority-high';
    if(score >= 50) return 'priority-medium';
    return 'priority-low';
}
