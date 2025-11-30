# Smart Task Analyzer

A comprehensive task management system that intelligently scores and prioritizes tasks based on multiple factors including urgency, importance, effort, and dependencies.

## Overview

The Smart Task Analyzer helps users identify which tasks they should work on first by using sophisticated scoring algorithms that balance competing priorities. The system supports multiple sorting strategies and provides detailed explanations for task prioritization.

## Features

- **Intelligent Priority Scoring**: Multi-factor algorithm considering urgency, importance, effort, and dependencies
- **Multiple Sorting Strategies**: 
  - Smart Balance (default): Balanced weighting of all factors
  - Fastest Wins: Prioritizes low-effort tasks
  - High Impact: Prioritizes importance over other factors
  - Deadline Driven: Prioritizes based on due dates
- **Circular Dependency Detection**: Automatically detects and flags circular dependencies
- **Task Suggestions**: Get top 3 task recommendations with explanations
- **Modern UI**: Clean, responsive interface with visual priority indicators
- **Bulk Import**: Support for JSON array input for quick task loading

## Project Structure

```
task-analyzer/
├── backend/
│   ├── manage.py
│   ├── task_analyzer/
│   │   ├── __init__.py
│   │   ├── settings.py
│   │   ├── urls.py
│   │   └── wsgi.py
│   ├── tasks/
│   │   ├── __init__.py
│   │   ├── models.py
│   │   ├── views.py
│   │   ├── serializers.py
│   │   ├── scoring.py          # Core algorithm implementation
│   │   ├── urls.py
│   │   └── tests.py            # Unit tests
│   └── requirements.txt
├── frontend/
│   ├── index.html
│   ├── styles.css
│   └── script.js
└── README.md
```

## Setup Instructions

### Prerequisites

- Python 3.8 or higher
- pip (Python package manager)

### Installation Steps

1. **Clone or navigate to the project directory**
   ```bash
   cd task-analyzer
   ```

2. **Create a virtual environment (recommended)**
   ```bash
   python -m venv venv
   
   # On Windows:
   venv\Scripts\activate
   
   # On macOS/Linux:
   source venv/bin/activate
   ```

3. **Install backend dependencies**
   ```bash
   cd backend
   pip install -r requirements.txt
   ```

4. **Run database migrations**
   ```bash
   python manage.py migrate
   ```

5. **Start the Django development server**
   ```bash
   python manage.py runserver
   ```
   The API will be available at `http://localhost:8000`

6. **Open the frontend**
   - Open `frontend/index.html` in your web browser
   - Or serve it using a simple HTTP server:
     ```bash
     # From the frontend directory
     python -m http.server 8080
     ```
   - Then open `http://localhost:8080` in your browser

### Running Tests

```bash
cd backend
python manage.py test tasks.tests
```

## Algorithm Explanation

The priority scoring algorithm is the core of this application. It calculates a priority score (0-1 scale) for each task by considering multiple factors:

### Component Scores

1. **Urgency Score (0-1)**: Based on due date proximity
   - Past-due tasks: Exponential increase (0.7-1.0) based on how overdue
   - Due today: 0.95
   - Due tomorrow: 0.85
   - Due in 2-3 days: 0.70
   - Due in a week: 0.50
   - Due in 2 weeks: 0.30
   - Far future: 0.15
   - No due date: 0.10

2. **Importance Score (0-1)**: Normalized from user-provided rating (1-10 scale)
   - Direct linear mapping: importance / 10

3. **Effort Score (0-1)**: Inverse relationship (lower effort = higher score)
   - 1 hour: 1.0
   - 2 hours: 0.9
   - 4 hours: 0.7
   - 8 hours: 0.5
   - 16 hours: 0.3
   - 16+ hours: 0.1

4. **Dependency Score (0-1)**: Based on how many tasks depend on this one
   - 0 blocking: 0.3
   - 1-2 blocking: 0.6
   - 3-4 blocking: 0.8
   - 5+ blocking: 1.0

### Strategy Weighting

**Smart Balance (Default)**:
- Urgency: 35%
- Importance: 30%
- Effort: 20%
- Dependencies: 15%

**Fastest Wins**:
- Effort: 70%
- Importance: 20%
- Urgency: 10%

**High Impact**:
- Importance: 70%
- Urgency: 20%
- Dependencies: 10%

**Deadline Driven**:
- Urgency: 70%
- Importance: 20%
- Dependencies: 10%

### Edge Case Handling

- **Past-due tasks**: Receive exponentially increasing urgency scores
- **Missing data**: Tasks with missing fields use sensible defaults (importance=5, hours=0)
- **Circular dependencies**: Detected using DFS algorithm and flagged in results
- **Invalid inputs**: Validation ensures importance is 1-10, hours are non-negative

## Design Decisions

### Algorithm Design

1. **Exponential urgency for overdue tasks**: Past-due tasks get increasingly urgent scores to ensure they're prioritized, but with diminishing returns to prevent extreme skewing.

2. **Inverse effort scoring**: Lower effort tasks get higher scores to encourage "quick wins" that can boost productivity momentum.

3. **Dependency blocking detection**: Tasks that block others are prioritized, but not excessively (max 15% weight in default strategy) to avoid over-prioritizing infrastructure tasks.

4. **Normalized component scores**: All components use 0-1 scale for consistent weighting across strategies.

### Code Architecture

1. **Separation of concerns**: Scoring logic isolated in `scoring.py`, API logic in `views.py`, validation in serializers.

2. **Strategy pattern**: Easy to add new sorting strategies by extending the `score_task` method.

3. **Comprehensive validation**: Task validation happens at multiple levels (serializer, scoring function) to catch errors early.

4. **Error handling**: Graceful degradation with informative error messages for users.

### Frontend Design

1. **Progressive enhancement**: Works without JavaScript for basic functionality, enhanced with JS.

2. **Visual feedback**: Color-coded priority indicators (red=high, yellow=medium, green=low) for quick scanning.

3. **Responsive design**: Grid layout adapts to different screen sizes.

4. **User experience**: Loading states, error messages, and success notifications keep users informed.

## API Endpoints

### POST `/api/tasks/analyze/`

Analyze and sort tasks by priority.

**Request Body**:
```json
{
  "tasks": [
    {
      "title": "Fix login bug",
      "due_date": "2025-11-30",
      "estimated_hours": 3,
      "importance": 8,
      "dependencies": []
    }
  ],
  "strategy": "smart_balance",
  "weights": {
    "urgency": 0.35,
    "importance": 0.30,
    "effort": 0.20,
    "dependencies": 0.15
  }
}
```

**Response**:
```json
{
  "tasks": [
    {
      "title": "Fix login bug",
      "priority_score": 0.756,
      "score_breakdown": {
        "urgency": 0.85,
        "importance": 0.8,
        "effort": 0.7,
        "dependencies": 0.3
      },
      "explanation": "urgent, important, quick win",
      "has_circular_dependency": false
    }
  ],
  "strategy": "smart_balance",
  "total_tasks": 1
}
```

### GET `/api/tasks/suggest/`

Get top 3 task suggestions for today.

**Query Parameters**:
- `tasks`: JSON array of tasks (URL encoded)
- `strategy`: Sorting strategy (optional, default: "smart_balance")

**Response**:
```json
{
  "suggestions": [
    {
      "rank": 1,
      "title": "Fix login bug",
      "priority_score": 0.756,
      "explanation": "urgent, important, quick win",
      "why_this_task": "This task ranks #1 because it's due on 2025-11-30, high importance, quick win."
    }
  ],
  "strategy": "smart_balance"
}
```

## Time Breakdown

- **Backend Development**: ~2.5 hours
  - Django project setup: 15 minutes
  - Scoring algorithm design and implementation: 1.5 hours
  - API endpoints: 30 minutes
  - Unit tests: 30 minutes
  - Edge case handling: 15 minutes

- **Frontend Development**: ~1.5 hours
  - HTML structure: 20 minutes
  - CSS styling: 30 minutes
  - JavaScript functionality: 40 minutes

- **Documentation**: ~30 minutes
  - README writing: 20 minutes
  - Code comments: 10 minutes

**Total**: Approximately 4.5 hours

## Testing

The project includes comprehensive unit tests covering:

- Urgency score calculations (past-due, due today, far future)
- Importance score normalization
- Effort score calculations (quick wins)
- Dependency score calculations (blocking tasks)
- Circular dependency detection
- All four sorting strategies
- Task validation
- Task analysis and sorting

Run tests with:
```bash
python manage.py test tasks.tests
```

## Future Improvements

Given more time, I would implement:

1. **Dependency Graph Visualization**: Visual representation of task dependencies with D3.js or similar library, highlighting circular dependencies.

2. **Date Intelligence**: Consider weekends and holidays when calculating urgency. Tasks due on weekends might be less urgent if work doesn't happen then.

3. **Eisenhower Matrix View**: Display tasks on a 2D grid (Urgent vs Important) for visual prioritization.

4. **Learning System**: Allow users to mark if suggested tasks were helpful and adjust algorithm weights based on feedback.

5. **Task Templates**: Pre-defined task templates for common scenarios.

6. **Export/Import**: Save and load task lists to/from files.

7. **Task History**: Track completed tasks and analyze patterns.

8. **Collaborative Features**: Share task lists and priorities with team members.

9. **Mobile App**: Native mobile application for on-the-go task management.

10. **Integration**: Connect with calendar apps, project management tools, etc.

## Technical Notes

- **Database**: Uses SQLite (Django default) for simplicity. Can be easily switched to PostgreSQL/MySQL for production.

- **CORS**: CORS headers are enabled for development. Should be restricted in production.

- **Security**: No authentication system implemented as per requirements. Should be added for production use.

- **Performance**: Algorithm is O(n²) for dependency calculation. Could be optimized with better data structures for large task lists.

## License

This project is created as an assignment submission.

## Contact

For questions or issues, please refer to the project repository.


