from django.db import models

class Task(models.Model):
    title = models.CharField(max_length=300)
    due_date = models.DateField()
    estimated_hours = models.PositiveIntegerField(default=1)
    importance = models.PositiveSmallIntegerField(default=5)
    dependencies = models.JSONField(default=list, blank=True)

    def __str__(self):
        return self.title
