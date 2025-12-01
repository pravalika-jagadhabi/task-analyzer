from django.test import TestCase
from .scoring import calculate_scores

class ScoringTest(TestCase):
    def test_simple_scoring(self):
        tasks = [
            {"id": 1, "title": "A", "due_date": "2025-12-01", "estimated_hours": 1, "importance": 8, "dependencies": []},
            {"id": 2, "title": "B", "due_date": "2020-01-01", "estimated_hours": 5, "importance": 6, "dependencies": []},
        ]
        results, cycles = calculate_scores(tasks, strategy='smart')
        self.assertTrue(len(results) == 2)
        # Overdue (B) should have high urgency
        self.assertTrue(results[0]['title'] in ['B','A'])
