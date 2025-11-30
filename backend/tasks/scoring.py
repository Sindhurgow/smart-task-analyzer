"""
Priority scoring algorithm for tasks.

This module implements multiple scoring strategies to prioritize tasks
based on urgency, importance, effort, and dependencies.
"""
from datetime import date, datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple
import math


class TaskScorer:
    """Handles priority scoring for tasks using various strategies."""
    
    # Default weights for Smart Balance strategy
    DEFAULT_WEIGHTS = {
        'urgency': 0.35,
        'importance': 0.30,
        'effort': 0.20,
        'dependencies': 0.15,
    }
    
    @staticmethod
    def validate_task(task: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        """
        Validate task data.
        
        Returns:
            (is_valid, error_message)
        """
        required_fields = ['title']
        for field in required_fields:
            if field not in task:
                return False, f"Missing required field: {field}"
        
        # Validate importance (1-10)
        importance = task.get('importance', 5)
        if not isinstance(importance, (int, float)) or importance < 1 or importance > 10:
            return False, "Importance must be between 1 and 10"
        
        # Validate estimated_hours (non-negative)
        estimated_hours = task.get('estimated_hours', 0)
        if not isinstance(estimated_hours, (int, float)) or estimated_hours < 0:
            return False, "Estimated hours must be non-negative"
        
        # Validate dependencies (list)
        dependencies = task.get('dependencies', [])
        if not isinstance(dependencies, list):
            return False, "Dependencies must be a list"
        
        return True, None
    
    @staticmethod
    def calculate_urgency_score(task: Dict[str, Any], today: date = None) -> float:
        """
        Calculate urgency score based on due date.
        
        Past-due tasks get high scores, near-future tasks get medium-high scores.
        Returns a score between 0 and 1.
        """
        if today is None:
            today = date.today()
        
        due_date = task.get('due_date')
        if not due_date:
            # No due date = low urgency
            return 0.1
        
        # Parse date if it's a string
        if isinstance(due_date, str):
            try:
                due_date = datetime.strptime(due_date, '%Y-%m-%d').date()
            except ValueError:
                return 0.1
        
        days_until_due = (due_date - today).days
        
        if days_until_due < 0:
            # Past due: exponential increase based on how overdue
            # Max score of 1.0 for tasks overdue by 7+ days
            return min(1.0, 0.7 + (abs(days_until_due) * 0.05))
        elif days_until_due == 0:
            # Due today: very high priority
            return 0.95
        elif days_until_due <= 1:
            # Due tomorrow: high priority
            return 0.85
        elif days_until_due <= 3:
            # Due in 2-3 days: medium-high
            return 0.70
        elif days_until_due <= 7:
            # Due in a week: medium
            return 0.50
        elif days_until_due <= 14:
            # Due in 2 weeks: medium-low
            return 0.30
        else:
            # Far future: low urgency
            return 0.15
    
    @staticmethod
    def calculate_importance_score(task: Dict[str, Any]) -> float:
        """
        Normalize importance (1-10) to 0-1 scale.
        """
        importance = task.get('importance', 5)
        return importance / 10.0
    
    @staticmethod
    def calculate_effort_score(task: Dict[str, Any]) -> float:
        """
        Calculate effort score. Lower effort = higher score (quick wins).
        
        Uses inverse relationship: tasks with fewer hours get higher scores.
        """
        estimated_hours = task.get('estimated_hours', 0)
        
        if estimated_hours == 0:
            # Unknown effort = neutral score
            return 0.5
        
        # Inverse relationship: 1 hour = 1.0, 8 hours = 0.2, 16+ hours = 0.1
        # Using logarithmic scale for better distribution
        if estimated_hours <= 1:
            return 1.0
        elif estimated_hours <= 2:
            return 0.9
        elif estimated_hours <= 4:
            return 0.7
        elif estimated_hours <= 8:
            return 0.5
        elif estimated_hours <= 16:
            return 0.3
        else:
            return 0.1
    
    @staticmethod
    def calculate_dependency_score(task: Dict[str, Any], all_tasks: List[Dict[str, Any]]) -> float:
        """
        Calculate dependency score. Tasks that block others get higher scores.
        
        Returns:
            Score between 0 and 1, where 1 means this task blocks many others.
        """
        task_id = task.get('id') or task.get('title')  # Use title as fallback ID
        
        if not task_id:
            return 0.5
        
        # Count how many tasks depend on this one
        blocking_count = 0
        for other_task in all_tasks:
            other_dependencies = other_task.get('dependencies', [])
            if task_id in other_dependencies:
                blocking_count += 1
        
        # Normalize: 0 blocking = 0.3, 1-2 = 0.6, 3-4 = 0.8, 5+ = 1.0
        if blocking_count == 0:
            return 0.3
        elif blocking_count <= 2:
            return 0.6
        elif blocking_count <= 4:
            return 0.8
        else:
            return 1.0
    
    @staticmethod
    def detect_circular_dependencies(tasks: List[Dict[str, Any]]) -> List[str]:
        """
        Detect circular dependencies in task list.
        
        Returns:
            List of task IDs/titles involved in circular dependencies.
        """
        # Build dependency graph
        graph = {}
        task_map = {}
        
        for task in tasks:
            task_id = task.get('id') or task.get('title')
            task_map[task_id] = task
            graph[task_id] = task.get('dependencies', [])
        
        # DFS to detect cycles
        visited = set()
        rec_stack = set()
        circular = []
        
        def has_cycle(node):
            visited.add(node)
            rec_stack.add(node)
            
            for dep in graph.get(node, []):
                if dep not in task_map:
                    continue  # Skip invalid dependencies
                
                if dep not in visited:
                    if has_cycle(dep):
                        circular.append(node)
                        return True
                elif dep in rec_stack:
                    circular.append(node)
                    circular.append(dep)
                    return True
            
            rec_stack.remove(node)
            return False
        
        for task_id in graph:
            if task_id not in visited:
                has_cycle(task_id)
        
        return list(set(circular))
    
    @classmethod
    def score_task(
        cls,
        task: Dict[str, Any],
        all_tasks: List[Dict[str, Any]],
        strategy: str = 'smart_balance',
        weights: Optional[Dict[str, float]] = None,
        today: date = None
    ) -> Dict[str, Any]:
        """
        Calculate priority score for a single task.
        
        Args:
            task: Task dictionary
            all_tasks: List of all tasks (for dependency calculation)
            strategy: Scoring strategy ('smart_balance', 'fastest_wins', 'high_impact', 'deadline_driven')
            weights: Custom weights for smart_balance strategy
            today: Reference date for urgency calculation
        
        Returns:
            Dictionary with score, breakdown, and explanation
        """
        if today is None:
            today = date.today()
        
        # Validate task
        is_valid, error = cls.validate_task(task)
        if not is_valid:
            return {
                'score': 0.0,
                'breakdown': {},
                'explanation': f"Invalid task: {error}",
                'is_valid': False
            }
        
        # Calculate component scores
        urgency = cls.calculate_urgency_score(task, today)
        importance = cls.calculate_importance_score(task)
        effort = cls.calculate_effort_score(task)
        dependencies = cls.calculate_dependency_score(task, all_tasks)
        
        # Apply strategy
        if strategy == 'fastest_wins':
            # Prioritize low effort (high effort score)
            score = effort * 0.7 + importance * 0.2 + urgency * 0.1
            explanation = f"Quick win: {task.get('estimated_hours', 0)}h effort"
        
        elif strategy == 'high_impact':
            # Prioritize importance
            score = importance * 0.7 + urgency * 0.2 + dependencies * 0.1
            explanation = f"High importance ({task.get('importance', 5)}/10)"
        
        elif strategy == 'deadline_driven':
            # Prioritize urgency
            score = urgency * 0.7 + importance * 0.2 + dependencies * 0.1
            due_date = task.get('due_date', 'No due date')
            explanation = f"Due date: {due_date}"
        
        else:  # smart_balance
            # Use weighted combination
            if weights is None:
                weights = cls.DEFAULT_WEIGHTS
            
            score = (
                urgency * weights.get('urgency', 0.35) +
                importance * weights.get('importance', 0.30) +
                effort * weights.get('effort', 0.20) +
                dependencies * weights.get('dependencies', 0.15)
            )
            
            # Build explanation
            factors = []
            if urgency > 0.7:
                factors.append("urgent")
            if importance > 0.7:
                factors.append("important")
            if effort > 0.7:
                factors.append("quick win")
            if dependencies > 0.7:
                factors.append("blocks others")
            
            explanation = ", ".join(factors) if factors else "balanced priority"
        
        return {
            'score': round(score, 3),
            'breakdown': {
                'urgency': round(urgency, 3),
                'importance': round(importance, 3),
                'effort': round(effort, 3),
                'dependencies': round(dependencies, 3),
            },
            'explanation': explanation,
            'is_valid': True
        }
    
    @classmethod
    def analyze_tasks(
        cls,
        tasks: List[Dict[str, Any]],
        strategy: str = 'smart_balance',
        weights: Optional[Dict[str, float]] = None
    ) -> List[Dict[str, Any]]:
        """
        Analyze and sort tasks by priority score.
        
        Args:
            tasks: List of task dictionaries
            strategy: Scoring strategy
            weights: Custom weights for smart_balance
        
        Returns:
            List of tasks with scores, sorted by priority (highest first)
        """
        # Detect circular dependencies
        circular = cls.detect_circular_dependencies(tasks)
        
        # Score each task
        scored_tasks = []
        for task in tasks:
            result = cls.score_task(task, tasks, strategy, weights)
            task_with_score = {
                **task,
                'priority_score': result['score'],
                'score_breakdown': result['breakdown'],
                'explanation': result['explanation'],
                'has_circular_dependency': (task.get('id') or task.get('title')) in circular,
            }
            scored_tasks.append(task_with_score)
        
        # Sort by score (descending)
        scored_tasks.sort(key=lambda x: x['priority_score'], reverse=True)
        
        return scored_tasks

