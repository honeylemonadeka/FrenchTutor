import unittest
import json
import tempfile
import os
from app import app, get_level, get_weak_areas, get_study_plan, ANSWER_KEY, QUESTIONS

class TestFrenchTutor(unittest.TestCase):
    def setUp(self):
        """Set up test client."""
        app.config['TESTING'] = True
        self.client = app.test_client()
        
    def test_home_page(self):
        """Test that home page loads correctly."""
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'FrenchTutor', response.data)
        self.assertIn(b'10 Questions', response.data)
    
    def test_get_level(self):
        """Test level classification."""
        self.assertEqual(get_level(0), "Beginner")
        self.assertEqual(get_level(3), "Beginner")
        self.assertEqual(get_level(4), "Intermediate")
        self.assertEqual(get_level(7), "Intermediate")
        self.assertEqual(get_level(8), "Advanced")
        self.assertEqual(get_level(10), "Advanced")
    
    def test_get_weak_areas(self):
        """Test weak area identification."""
        # All correct answers
        correct_answers = ANSWER_KEY.copy()
        weak = get_weak_areas(correct_answers)
        self.assertEqual(weak, [])
        
        # Some wrong answers
        wrong_answers = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0]  # All wrong
        weak = get_weak_areas(wrong_answers)
        self.assertGreater(len(weak), 0)
        # Should identify multiple weak areas
        self.assertIsInstance(weak, list)
        
        # Mixed answers
        mixed_answers = [ANSWER_KEY[0], 0, ANSWER_KEY[2], 0, ANSWER_KEY[4], 0, ANSWER_KEY[6], 0, ANSWER_KEY[8], 0]
        weak = get_weak_areas(mixed_answers)
        self.assertIsInstance(weak, list)
    
    def test_get_study_plan(self):
        """Test study plan generation."""
        # Test beginner plan
        plan = get_study_plan("Beginner", [])
        self.assertIn("daily", plan)
        self.assertIn("resources", plan)
        self.assertIn("grammar_topics", plan)
        self.assertIn("vocabulary_lists", plan)
        self.assertEqual(len(plan["daily"]), 4)
        
        # Test with weak areas
        weak_areas = ["Vocabulary (plurals)", "Verb conjugation (aller)"]
        plan = get_study_plan("Intermediate", weak_areas)
        self.assertIn("personalized_note", plan)
        self.assertIn("Vocabulary (plurals)", plan["personalized_note"])
        
        # Test invalid level
        plan = get_study_plan("InvalidLevel", [])
        self.assertIsNotNone(plan)
    
    def test_exam_submission(self):
        """Test exam submission."""
        # Prepare form data
        data = {'user_name': 'TestUser'}
        for i in range(len(QUESTIONS)):
            data[f'q{i}'] = str(ANSWER_KEY[i])  # All correct
        
        response = self.client.post('/exam', data=data, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'TestUser', response.data)
        self.assertIn(b'Advanced', response.data)  # Should be advanced with all correct
    
    def test_history_page(self):
        """Test history page loads."""
        response = self.client.get('/history')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Exam History', response.data)
    
    def test_api_stats(self):
        """Test stats API endpoint."""
        response = self.client.get('/api/stats')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn('total_tests', data)
        self.assertIn('avg_score', data)
        self.assertIn('level_distribution', data)
    
    def test_dashboard(self):
        """Test dashboard loads."""
        response = self.client.get('/dashboard')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Analytics Dashboard', response.data)

class TestDatabase(unittest.TestCase):
    def setUp(self):
        """Set up test database."""
        self.db_fd, self.db_path = tempfile.mkstemp()
        app.config['DATABASE'] = self.db_path
        
        # Import and initialize database
        import app as app_module
        app_module.init_db()
        
    def tearDown(self):
        """Clean up test database."""
        os.close(self.db_fd)
        os.unlink(self.db_path)
    
    def test_db_connection(self):
        """Test database connection."""
        import sqlite3
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = cursor.fetchall()
        table_names = [t[0] for t in tables]
        self.assertIn('exam_results', table_names)
        self.assertIn('analytics', table_names)
        conn.close()

if __name__ == '__main__':
    unittest.main()