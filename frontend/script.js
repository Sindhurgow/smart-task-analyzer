// Smart Task Analyzer Frontend
// API endpoint configuration
const API_BASE_URL = 'http://localhost:8000/api';

// State management
let tasks = [];
let currentStrategy = 'smart_balance';

// DOM Elements
const taskForm = document.getElementById('taskForm');
const bulkInput = document.getElementById('bulkInput');
const loadBulkBtn = document.getElementById('loadBulk');
const analyzeBtn = document.getElementById('analyzeBtn');
const clearBtn = document.getElementById('clearBtn');
const taskList = document.getElementById('taskList');
const taskCount = document.getElementById('taskCount');
const strategySelect = document.getElementById('strategy');
const outputSection = document.getElementById('outputSection');
const resultsList = document.getElementById('resultsList');
const suggestionsDiv = document.getElementById('suggestions');
const loadingOverlay = document.getElementById('loadingOverlay');
const errorMessage = document.getElementById('errorMessage');

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    setupEventListeners();
    updateTaskList();
});

// Event Listeners
function setupEventListeners() {
    taskForm.addEventListener('submit', handleAddTask);
    loadBulkBtn.addEventListener('click', handleLoadBulk);
    analyzeBtn.addEventListener('click', handleAnalyze);
    clearBtn.addEventListener('click', handleClear);
    strategySelect.addEventListener('change', (e) => {
        currentStrategy = e.target.value;
    });
}

// Handle Add Task Form
function handleAddTask(e) {
    e.preventDefault();
    
    const title = document.getElementById('title').value.trim();
    const dueDate = document.getElementById('dueDate').value;
    const estimatedHours = parseFloat(document.getElementById('estimatedHours').value) || 0;
    const importance = parseInt(document.getElementById('importance').value) || 5;
    const dependencies = document.getElementById('dependencies').value
        .split(',')
        .map(d => d.trim())
        .filter(d => d.length > 0);
    
    if (!title) {
        showError('Task title is required');
        return;
    }
    
    const task = {
        id: `task_${Date.now()}`,
        title,
        due_date: dueDate || null,
        estimated_hours: estimatedHours,
        importance: Math.max(1, Math.min(10, importance)),
        dependencies
    };
    
    tasks.push(task);
    updateTaskList();
    taskForm.reset();
    document.getElementById('title').focus();
}

// Handle Bulk Load
function handleLoadBulk() {
    const jsonText = bulkInput.value.trim();
    
    if (!jsonText) {
        showError('Please paste JSON array of tasks');
        return;
    }
    
    try {
        const parsedTasks = JSON.parse(jsonText);
        
        if (!Array.isArray(parsedTasks)) {
            showError('JSON must be an array of tasks');
            return;
        }
        
        // Validate and add IDs if missing
        const validatedTasks = parsedTasks.map((task, index) => ({
            id: task.id || `task_${Date.now()}_${index}`,
            title: task.title,
            due_date: task.due_date || null,
            estimated_hours: task.estimated_hours || 0,
            importance: task.importance || 5,
            dependencies: task.dependencies || []
        }));
        
        tasks = [...tasks, ...validatedTasks];
        updateTaskList();
        bulkInput.value = '';
        showSuccess('Tasks loaded successfully!');
        
    } catch (error) {
        showError(`Invalid JSON: ${error.message}`);
    }
}

// Handle Analyze
async function handleAnalyze() {
    if (tasks.length === 0) {
        showError('Please add at least one task');
        return;
    }
    
    showLoading(true);
    hideError();
    
    try {
        const response = await fetch(`${API_BASE_URL}/tasks/analyze/`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                tasks: tasks,
                strategy: currentStrategy
            })
        });
        
        const data = await response.json();
        
        if (!response.ok) {
            throw new Error(data.error || data.details || 'Analysis failed');
        }
        
        displayResults(data.tasks);
        await fetchSuggestions();
        
    } catch (error) {
        showError(`Analysis failed: ${error.message}`);
        console.error('Analysis error:', error);
    } finally {
        showLoading(false);
    }
}

// Fetch Suggestions
async function fetchSuggestions() {
    try {
        const response = await fetch(`${API_BASE_URL}/tasks/suggest/?tasks=${encodeURIComponent(JSON.stringify(tasks))}&strategy=${currentStrategy}`, {
            method: 'GET',
            headers: {
                'Content-Type': 'application/json',
            }
        });
        
        const data = await response.json();
        
        if (response.ok && data.suggestions) {
            displaySuggestions(data.suggestions);
        }
    } catch (error) {
        console.error('Failed to fetch suggestions:', error);
    }
}

// Display Results
function displayResults(analyzedTasks) {
    outputSection.style.display = 'block';
    resultsList.innerHTML = '';
    
    analyzedTasks.forEach((task, index) => {
        const priorityClass = getPriorityClass(task.priority_score);
        const item = document.createElement('div');
        item.className = `result-item ${priorityClass}`;
        
        const breakdown = task.score_breakdown || {};
        const circularWarning = task.has_circular_dependency 
            ? '<div class="circular-warning">⚠️ This task has circular dependencies</div>' 
            : '';
        
        item.innerHTML = `
            <div class="result-header">
                <div class="result-title">${escapeHtml(task.title)}</div>
                <div class="result-score">Score: ${task.priority_score.toFixed(3)}</div>
            </div>
            <div class="result-explanation">${escapeHtml(task.explanation)}</div>
            ${circularWarning}
            <div class="result-breakdown">
                <div class="breakdown-item">
                    <div class="breakdown-label">Urgency</div>
                    <div class="breakdown-value">${(breakdown.urgency || 0).toFixed(2)}</div>
                </div>
                <div class="breakdown-item">
                    <div class="breakdown-label">Importance</div>
                    <div class="breakdown-value">${(breakdown.importance || 0).toFixed(2)}</div>
                </div>
                <div class="breakdown-item">
                    <div class="breakdown-label">Effort</div>
                    <div class="breakdown-value">${(breakdown.effort || 0).toFixed(2)}</div>
                </div>
                <div class="breakdown-item">
                    <div class="breakdown-label">Dependencies</div>
                    <div class="breakdown-value">${(breakdown.dependencies || 0).toFixed(2)}</div>
                </div>
            </div>
            <div class="result-details">
                <strong>Due Date:</strong> ${task.due_date || 'Not set'} | 
                <strong>Hours:</strong> ${task.estimated_hours || 0}h | 
                <strong>Importance:</strong> ${task.importance || 5}/10
                ${task.dependencies && task.dependencies.length > 0 
                    ? ` | <strong>Dependencies:</strong> ${task.dependencies.join(', ')}` 
                    : ''}
            </div>
        `;
        
        resultsList.appendChild(item);
    });
    
    // Scroll to results
    outputSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

// Display Suggestions
function displaySuggestions(suggestions) {
    suggestionsDiv.innerHTML = '<h3>💡 Top 3 Suggestions for Today</h3>';
    
    suggestions.forEach(suggestion => {
        const priorityClass = getPriorityClass(suggestion.priority_score);
        const card = document.createElement('div');
        card.className = `suggestion-card ${priorityClass}`;
        
        card.innerHTML = `
            <div class="suggestion-rank">#${suggestion.rank}</div>
            <div class="suggestion-title">${escapeHtml(suggestion.title)}</div>
            <div class="suggestion-explanation">${escapeHtml(suggestion.explanation)}</div>
            <div class="suggestion-why">${escapeHtml(suggestion.why_this_task)}</div>
            <div class="suggestion-details">
                <div class="suggestion-detail">
                    <strong>Priority Score:</strong> ${suggestion.priority_score.toFixed(3)}
                </div>
                <div class="suggestion-detail">
                    <strong>Due:</strong> ${suggestion.due_date || 'Not set'}
                </div>
                <div class="suggestion-detail">
                    <strong>Effort:</strong> ${suggestion.estimated_hours || 0}h
                </div>
            </div>
        `;
        
        suggestionsDiv.appendChild(card);
    });
}

// Update Task List
function updateTaskList() {
    taskList.innerHTML = '';
    taskCount.textContent = tasks.length;
    
    if (tasks.length === 0) {
        taskList.innerHTML = '<p style="color: #666; text-align: center; padding: 20px;">No tasks added yet</p>';
        analyzeBtn.disabled = true;
        return;
    }
    
    analyzeBtn.disabled = false;
    
    tasks.forEach((task, index) => {
        const item = document.createElement('div');
        item.className = 'task-item';
        
        const details = [
            task.due_date ? `Due: ${task.due_date}` : 'No due date',
            `${task.estimated_hours}h`,
            `Importance: ${task.importance}/10`
        ].join(' • ');
        
        item.innerHTML = `
            <div class="task-item-info">
                <div class="task-item-title">${escapeHtml(task.title)}</div>
                <div class="task-item-details">${details}</div>
            </div>
            <button class="task-item-remove" onclick="removeTask(${index})">Remove</button>
        `;
        
        taskList.appendChild(item);
    });
}

// Remove Task
function removeTask(index) {
    tasks.splice(index, 1);
    updateTaskList();
}

// Clear All Tasks
function handleClear() {
    if (tasks.length === 0) return;
    
    if (confirm('Are you sure you want to clear all tasks?')) {
        tasks = [];
        updateTaskList();
        outputSection.style.display = 'none';
        suggestionsDiv.innerHTML = '';
    }
}

// Get Priority Class
function getPriorityClass(score) {
    if (score >= 0.7) return 'high';
    if (score >= 0.4) return 'medium';
    return 'low';
}

// Utility Functions
function showLoading(show) {
    loadingOverlay.style.display = show ? 'flex' : 'none';
}

function showError(message) {
    errorMessage.textContent = message;
    errorMessage.style.display = 'block';
    setTimeout(() => {
        hideError();
    }, 5000);
}

function hideError() {
    errorMessage.style.display = 'none';
}

function showSuccess(message) {
    // Simple success notification (could be enhanced)
    const successDiv = document.createElement('div');
    successDiv.className = 'error-message';
    successDiv.style.background = '#28a745';
    successDiv.textContent = message;
    document.body.appendChild(successDiv);
    
    setTimeout(() => {
        successDiv.remove();
    }, 3000);
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Make removeTask available globally
window.removeTask = removeTask;


