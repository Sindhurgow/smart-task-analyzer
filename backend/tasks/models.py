"""
Task model for storing task information.
"""
from django.db import models


class Task(models.Model):
    """Task model representing a single task."""
    title = models.CharField(max_length=200)
    due_date = models.DateField(null=True, blank=True)
    estimated_hours = models.FloatField(default=0)
    importance = models.IntegerField(default=5)  # 1-10 scale
    dependencies = models.JSONField(default=list, blank=True)  # List of task IDs
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return self.title


