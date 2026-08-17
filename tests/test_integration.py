import unittest
import json
import time
from app import app

class TestIntegration(unittest.TestCase):
    def setUp(self):
        """Set up test client."""
        app.config['TESTING'] = True
        self.client = app.test_client()
        self.base_url = 'http://localhost:5000'
    
    def test_full_user_flow(self):
        """Test complete user journey from exam to history."""
        # 1. Load home page
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'FrenchTutor', response.data)
        
        # 2. Submit exam
        data = {'user_name': 'IntegrationTest'}
        for i in range(10):
            data[f'q{i}'] = str(i % 4)  # Mixed answers
        
        response = self.client.post('/exam', data=data, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Your Personalized Study Plan', response.data)
        
        # 3. Check history
        response = self.client.get('/history')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'IntegrationTest', response.data)
        
        # 4. Check dashboard
        response = self.client.get('/dashboard')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Analytics Dashboard', response.data)
        
        # 5. Check API stats
        response = self.client.get('/api/stats')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertGreater(data['total_tests'], 0)
    
    def test_multiple_users(self):
        """Test multiple users taking the exam."""
        users = ['Alice', 'Bob', 'Charlie']
        
        for user in users:
            data = {'user_name': user}
            for i in range(10):
                data[f'q{i}'] = str(ANSWER_KEY[i] if i % 2 == 0 else (ANSWER_KEY[i] + 1) % 4)
            
            response = self.client.post('/exam', data=data, follow_redirects=True)
            self.assertEqual(response.status_code, 200)
            self.assertIn(user.encode(), response.data)
        
        # Check analytics
        response = self.client.get('/api/stats')
        data = json.loads(response.data)
        self.assertGreaterEqual(data['total_tests'], 3)
    
    def test_clear_history(self):
        """Test clearing history."""
        # First, add some data
        data = {'user_name': 'DeleteTest'}
        for i in range(10):
            data[f'q{i}'] = '0'
        
        self.client.post('/exam', data=data)
        
        # Check data exists
        response = self.client.get('/history')
        self.assertIn(b'DeleteTest', response.data)
        
        # Clear history
        response = self.client.post('/clear_history', follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        
        # Verify data is gone
        response = self.client.get('/history')
        self.assertNotIn(b'DeleteTest', response.data)
    
    def test_analytics_generation(self):
        """Test that analytics are generated after each exam."""
        # Submit exam
        data = {'user_name': 'AnalyticsTest'}
        for i in range(10):
            data[f'q{i}'] = str(ANSWER_KEY[i])
        
        self.client.post('/exam', data=data)
        
        # Check dashboard for analytics
        response = self.client.get('/dashboard')
        self.assertEqual(response.status_code, 200)
        
        # Check API for analytics
        response = self.client.get('/api/stats')
        data = json.loads(response.data)
        self.assertIn('total_tests', data)
        self.assertIn('avg_score', data)

# Import ANSWER_KEY for multiple_users test
from app import ANSWER_KEY

if __name__ == '__main__':
    unittest.main()