"""
Unit tests for task scoring algorithm.
"""
from django.test import TestCase
from datetime import date, timedelta
from .scoring import TaskScorer


class TaskScoringTestCase(TestCase):
    """Test cases for task scoring algorithm."""
    
    def setUp(self):
        """Set up test data."""
        self.today = date.today()
        self.tomorrow = self.today + timedelta(days=1)
        self.next_week = self.today + timedelta(days=7)
        self.last_week = self.today - timedelta(days=7)
    
    def test_urgency_score_past_due(self):
        """Test that past-due tasks get high urgency scores."""
        task = {
            'title': 'Overdue task',
            'due_date': self.last_week.isoformat(),
            'importance': 5,
            'estimated_hours': 2,
            'dependencies': []
        }
        
        result = TaskScorer.score_task(task, [task], strategy='deadline_driven')
        self.assertGreater(result['score'], 0.7)
        self.assertGreater(result['breakdown']['urgency'], 0.7)
    
    def test_urgency_score_due_today(self):
        """Test that tasks due today get very high urgency."""
        task = {
            'title': 'Due today',
            'due_date': self.today.isoformat(),
            'importance': 5,
            'estimated_hours': 2,
            'dependencies': []
        }
        
        result = TaskScorer.score_task(task, [task], strategy='deadline_driven', today=self.today)
        self.assertGreater(result['breakdown']['urgency'], 0.9)
    
    def test_urgency_score_far_future(self):
        """Test that far-future tasks get low urgency scores."""
        task = {
            'title': 'Future task',
            'due_date': (self.today + timedelta(days=30)).isoformat(),
            'importance': 5,
            'estimated_hours': 2,
            'dependencies': []
        }
        
        result = TaskScorer.score_task(task, [task], strategy='deadline_driven', today=self.today)
        self.assertLess(result['breakdown']['urgency'], 0.3)
    
    def test_importance_score_normalization(self):
        """Test that importance is properly normalized."""
        high_importance_task = {
            'title': 'Important',
            'importance': 10,
            'estimated_hours': 2,
            'dependencies': []
        }
        
        low_importance_task = {
            'title': 'Not important',
            'importance': 1,
            'estimated_hours': 2,
            'dependencies': []
        }
        
        high_result = TaskScorer.score_task(high_importance_task, [high_importance_task], strategy='high_impact')
        low_result = TaskScorer.score_task(low_importance_task, [low_importance_task], strategy='high_impact')
        
        self.assertEqual(high_result['breakdown']['importance'], 1.0)
        self.assertEqual(low_result['breakdown']['importance'], 0.1)
        self.assertGreater(high_result['score'], low_result['score'])
    
    def test_effort_score_quick_wins(self):
        """Test that low-effort tasks get higher effort scores."""
        quick_task = {
            'title': 'Quick task',
            'importance': 5,
            'estimated_hours': 1,
            'dependencies': []
        }
        
        long_task = {
            'title': 'Long task',
            'importance': 5,
            'estimated_hours': 16,
            'dependencies': []
        }
        
        quick_result = TaskScorer.score_task(quick_task, [quick_task], strategy='fastest_wins')
        long_result = TaskScorer.score_task(long_task, [long_task], strategy='fastest_wins')
        
        self.assertGreater(quick_result['breakdown']['effort'], long_result['breakdown']['effort'])
        self.assertGreater(quick_result['score'], long_result['score'])
    
    def test_dependency_score_blocking(self):
        """Test that tasks blocking others get higher dependency scores."""
        blocking_task = {
            'id': 'task1',
            'title': 'Blocking task',
            'importance': 5,
            'estimated_hours': 2,
            'dependencies': []
        }
        
        dependent_task1 = {
            'id': 'task2',
            'title': 'Dependent 1',
            'importance': 5,
            'estimated_hours': 2,
            'dependencies': ['task1']
        }
        
        dependent_task2 = {
            'id': 'task3',
            'title': 'Dependent 2',
            'importance': 5,
            'estimated_hours': 2,
            'dependencies': ['task1']
        }
        
        all_tasks = [blocking_task, dependent_task1, dependent_task2]
        
        blocking_result = TaskScorer.score_task(blocking_task, all_tasks)
        dependent_result = TaskScorer.score_task(dependent_task1, all_tasks)
        
        self.assertGreater(blocking_result['breakdown']['dependencies'], dependent_result['breakdown']['dependencies'])
    
    def test_circular_dependency_detection(self):
        """Test detection of circular dependencies."""
        task1 = {'id': 'task1', 'title': 'Task 1', 'dependencies': ['task2']}
        task2 = {'id': 'task2', 'title': 'Task 2', 'dependencies': ['task1']}
        
        circular = TaskScorer.detect_circular_dependencies([task1, task2])
        self.assertIn('task1', circular)
        self.assertIn('task2', circular)
    
    def test_smart_balance_strategy(self):
        """Test that smart balance considers all factors."""
        task = {
            'title': 'Balanced task',
            'due_date': self.tomorrow.isoformat(),
            'importance': 8,
            'estimated_hours': 2,
            'dependencies': []
        }
        
        result = TaskScorer.score_task(task, [task], strategy='smart_balance', today=self.today)
        
        # Should have scores for all components
        self.assertIn('urgency', result['breakdown'])
        self.assertIn('importance', result['breakdown'])
        self.assertIn('effort', result['breakdown'])
        self.assertIn('dependencies', result['breakdown'])
        
        # Score should be a weighted combination
        self.assertGreater(result['score'], 0)
        self.assertLessEqual(result['score'], 1.0)
    
    def test_fastest_wins_strategy(self):
        """Test that fastest wins prioritizes low effort."""
        quick_task = {
            'title': 'Quick',
            'importance': 3,
            'estimated_hours': 1,
            'dependencies': []
        }
        
        important_task = {
            'title': 'Important',
            'importance': 10,
            'estimated_hours': 8,
            'dependencies': []
        }
        
        quick_result = TaskScorer.score_task(quick_task, [quick_task], strategy='fastest_wins')
        important_result = TaskScorer.score_task(important_task, [important_task], strategy='fastest_wins')
        
        # Quick task should score higher despite lower importance
        self.assertGreater(quick_result['score'], important_result['score'])
    
    def test_high_impact_strategy(self):
        """Test that high impact prioritizes importance."""
        quick_low_importance = {
            'title': 'Quick but low',
            'importance': 2,
            'estimated_hours': 1,
            'dependencies': []
        }
        
        slow_high_importance = {
            'title': 'Slow but high',
            'importance': 10,
            'estimated_hours': 16,
            'dependencies': []
        }
        
        quick_result = TaskScorer.score_task(quick_low_importance, [quick_low_importance], strategy='high_impact')
        slow_result = TaskScorer.score_task(slow_high_importance, [slow_high_importance], strategy='high_impact')
        
        # High importance should score higher despite higher effort
        self.assertGreater(slow_result['score'], quick_result['score'])
    
    def test_deadline_driven_strategy(self):
        """Test that deadline driven prioritizes urgency."""
        far_future_important = {
            'title': 'Future important',
            'due_date': (self.today + timedelta(days=30)).isoformat(),
            'importance': 10,
            'estimated_hours': 2,
            'dependencies': []
        }
        
        urgent_low_importance = {
            'title': 'Urgent low',
            'due_date': self.today.isoformat(),
            'importance': 2,
            'estimated_hours': 2,
            'dependencies': []
        }
        
        future_result = TaskScorer.score_task(far_future_important, [far_future_important], strategy='deadline_driven', today=self.today)
        urgent_result = TaskScorer.score_task(urgent_low_importance, [urgent_low_importance], strategy='deadline_driven', today=self.today)
        
        # Urgent task should score higher despite lower importance
        self.assertGreater(urgent_result['score'], future_result['score'])
    
    def test_task_validation(self):
        """Test task validation catches invalid data."""
        invalid_importance = {
            'title': 'Invalid',
            'importance': 15,  # Out of range
            'estimated_hours': 2,
            'dependencies': []
        }
        
        result = TaskScorer.score_task(invalid_importance, [invalid_importance])
        self.assertFalse(result['is_valid'])
        self.assertIn('error', result['explanation'].lower() or '')
    
    def test_analyze_tasks_sorts_correctly(self):
        """Test that analyze_tasks returns sorted list."""
        tasks = [
            {'title': 'Low priority', 'importance': 1, 'estimated_hours': 2, 'dependencies': []},
            {'title': 'High priority', 'due_date': self.today.isoformat(), 'importance': 10, 'estimated_hours': 2, 'dependencies': []},
            {'title': 'Medium priority', 'importance': 5, 'estimated_hours': 2, 'dependencies': []},
        ]
        
        analyzed = TaskScorer.analyze_tasks(tasks, strategy='smart_balance')
        
        # Should be sorted by score (descending)
        scores = [t['priority_score'] for t in analyzed]
        self.assertEqual(scores, sorted(scores, reverse=True))
        
        # High priority should be first
        self.assertEqual(analyzed[0]['title'], 'High priority')
    
    def test_missing_due_date_handling(self):
        """Test that tasks without due dates are handled gracefully."""
        task = {
            'title': 'No due date',
            'importance': 5,
            'estimated_hours': 2,
            'dependencies': []
        }
        
        result = TaskScorer.score_task(task, [task])
        self.assertTrue(result['is_valid'])
        self.assertLess(result['breakdown']['urgency'], 0.2)  # Low urgency for no due date


