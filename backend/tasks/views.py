"""
API views for task analysis.
"""
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from datetime import date
from .scoring import TaskScorer
from .serializers import TaskAnalysisSerializer, TaskSerializer


@api_view(['POST'])
def analyze_tasks(request):
    """
    Analyze and sort tasks by priority.
    
    POST /api/tasks/analyze/
    Body: {
        "tasks": [...],
        "strategy": "smart_balance" | "fastest_wins" | "high_impact" | "deadline_driven",
        "weights": {...}  # optional, for smart_balance
    }
    """
    serializer = TaskAnalysisSerializer(data=request.data)
    
    if not serializer.is_valid():
        return Response(
            {'error': 'Invalid request data', 'details': serializer.errors},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    tasks = serializer.validated_data['tasks']
    strategy = serializer.validated_data.get('strategy', 'smart_balance')
    weights = serializer.validated_data.get('weights')
    
    # Validate tasks
    validated_tasks = []
    errors = []
    
    for i, task in enumerate(tasks):
        task_serializer = TaskSerializer(data=task)
        if task_serializer.is_valid():
            validated_tasks.append(task_serializer.validated_data)
        else:
            errors.append(f"Task {i+1}: {task_serializer.errors}")
    
    if errors:
        return Response(
            {'error': 'Some tasks are invalid', 'details': errors},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Add IDs if missing (use title as fallback)
    for task in validated_tasks:
        if 'id' not in task or not task['id']:
            task['id'] = task['title']
    
    # Analyze tasks
    try:
        analyzed_tasks = TaskScorer.analyze_tasks(validated_tasks, strategy, weights)
        
        return Response({
            'tasks': analyzed_tasks,
            'strategy': strategy,
            'total_tasks': len(analyzed_tasks),
        }, status=status.HTTP_200_OK)
    
    except Exception as e:
        return Response(
            {'error': 'Analysis failed', 'details': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
def suggest_tasks(request):
    """
    Get top 3 task suggestions for today.
    
    GET /api/tasks/suggest/?tasks=[...]&strategy=...
    """
    # Get tasks from query params or request body
    tasks_data = request.GET.get('tasks')
    strategy = request.GET.get('strategy', 'smart_balance')
    
    if not tasks_data:
        # Try to get from request body if it's a POST
        if request.method == 'POST':
            tasks_data = request.data.get('tasks')
        else:
            return Response(
                {'error': 'Tasks parameter is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    # Parse tasks (assuming JSON string in query param)
    import json
    try:
        if isinstance(tasks_data, str):
            tasks = json.loads(tasks_data)
        else:
            tasks = tasks_data
    except (json.JSONDecodeError, TypeError):
        return Response(
            {'error': 'Invalid tasks format. Expected JSON array.'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    if not isinstance(tasks, list):
        return Response(
            {'error': 'Tasks must be a list'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Validate and add IDs
    validated_tasks = []
    for task in tasks:
        task_serializer = TaskSerializer(data=task)
        if task_serializer.is_valid():
            validated_task = task_serializer.validated_data
            if 'id' not in validated_task or not validated_task['id']:
                validated_task['id'] = validated_task['title']
            validated_tasks.append(validated_task)
    
    if not validated_tasks:
        return Response(
            {'error': 'No valid tasks provided'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Analyze and get top 3
    try:
        analyzed_tasks = TaskScorer.analyze_tasks(validated_tasks, strategy)
        top_3 = analyzed_tasks[:3]
        
        suggestions = []
        for i, task in enumerate(top_3, 1):
            suggestions.append({
                'rank': i,
                'title': task['title'],
                'priority_score': task['priority_score'],
                'explanation': task['explanation'],
                'due_date': task.get('due_date'),
                'estimated_hours': task.get('estimated_hours', 0),
                'importance': task.get('importance', 5),
                'why_this_task': _generate_suggestion_explanation(task, i)
            })
        
        return Response({
            'suggestions': suggestions,
            'strategy': strategy,
        }, status=status.HTTP_200_OK)
    
    except Exception as e:
        return Response(
            {'error': 'Suggestion generation failed', 'details': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


def _generate_suggestion_explanation(task: dict, rank: int) -> str:
    """Generate a human-readable explanation for why this task was suggested."""
    reasons = []
    
    score_breakdown = task.get('score_breakdown', {})
    urgency = score_breakdown.get('urgency', 0)
    importance = score_breakdown.get('importance', 0)
    effort = score_breakdown.get('effort', 0)
    dependencies = score_breakdown.get('dependencies', 0)
    
    if urgency > 0.7:
        due_date = task.get('due_date')
        if due_date:
            reasons.append(f"due on {due_date}")
        else:
            reasons.append("time-sensitive")
    
    if importance > 0.7:
        reasons.append("high importance")
    
    if effort > 0.7:
        reasons.append("quick win")
    
    if dependencies > 0.7:
        reasons.append("blocks other tasks")
    
    if not reasons:
        reasons.append("balanced priority across all factors")
    
    return f"This task ranks #{rank} because it's {', '.join(reasons)}."


