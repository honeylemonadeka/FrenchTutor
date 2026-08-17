import unittest
import json
import tempfile
import os
import sqlite3
from datetime import datetime, timedelta
import pandas as pd
import sys
from pathlib import Path

# Add the parent directory to the path so we can import app
sys.path.insert(0, str(Path(__file__).parent.parent))

from app import app, init_db, get_level, get_weak_areas, get_study_plan
from analytics import AnalyticsEngine

class TestAnalyticsEngine(unittest.TestCase):
    def setUp(self):
        """Set up test database and analytics engine."""
        # Create a temporary database for testing
        self.db_fd, self.db_path = tempfile.mkstemp()
        self.analytics = AnalyticsEngine(self.db_path)
        
        # Initialize the database with tables
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        # Create tables
        c.execute('''
            CREATE TABLE IF NOT EXISTS exam_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_name TEXT,
                score INTEGER,
                level TEXT,
                timestamp TEXT,
                session_id TEXT,
                question_answers TEXT,
                weak_areas TEXT
            )
        ''')
        
        c.execute('''
            CREATE TABLE IF NOT EXISTS analytics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT,
                total_tests INTEGER,
                avg_score REAL,
                beginner_count INTEGER,
                intermediate_count INTEGER,
                advanced_count INTEGER,
                most_common_weak_area TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
        
        # Insert test data
        self._insert_test_data()
    
    def tearDown(self):
        """Clean up test database."""
        os.close(self.db_fd)
        os.unlink(self.db_path)
    
    def _insert_test_data(self):
        """Insert sample data for testing."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        # Sample test results
        test_data = [
            ('Alice', 9, 'Advanced', datetime.now() - timedelta(days=1), ['Vocabulary', 'Grammar']),
            ('Bob', 5, 'Intermediate', datetime.now() - timedelta(days=2), ['Verb conjugation']),
            ('Charlie', 2, 'Beginner', datetime.now() - timedelta(days=3), ['Articles', 'Vocabulary']),
            ('Alice', 10, 'Advanced', datetime.now() - timedelta(days=4), []),
            ('David', 6, 'Intermediate', datetime.now() - timedelta(days=5), ['Grammar', 'Verb conjugation']),
            ('Eve', 3, 'Beginner', datetime.now() - timedelta(days=6), ['Vocabulary', 'Articles']),
        ]
        
        for user, score, level, timestamp, weak_areas in test_data:
            c.execute(
                "INSERT INTO exam_results (user_name, score, level, timestamp, weak_areas) VALUES (?, ?, ?, ?, ?)",
                (user, score, level, timestamp.isoformat(), json.dumps(weak_areas))
            )
        
        conn.commit()
        conn.close()
    
    def test_get_user_progress(self):
        """Test getting user progress data."""
        # Test specific user
        df = self.analytics.get_user_progress('Alice')
        self.assertIsNotNone(df)
        self.assertEqual(len(df), 2)  # Alice has 2 entries
        self.assertIn('score', df.columns)
        self.assertIn('level', df.columns)
        self.assertEqual(df['level'].iloc[0], 'Advanced')
        
        # Test all users
        df_all = self.analytics.get_user_progress()
        self.assertIsNotNone(df_all)
        self.assertEqual(len(df_all), 6)  # Total 6 entries
        
        # Test non-existent user
        df_none = self.analytics.get_user_progress('NonExistent')
        self.assertIsNone(df_none)
    
    def test_get_daily_stats(self):
        """Test getting daily statistics."""
        df = self.analytics.get_daily_stats(days=30)
        self.assertIsNotNone(df)
        self.assertIn('date', df.columns)
        self.assertIn('total_tests', df.columns)
        self.assertIn('avg_score', df.columns)
        self.assertIn('beginner_count', df.columns)
        self.assertIn('intermediate_count', df.columns)
        self.assertIn('advanced_count', df.columns)
        
        # Test with fewer days
        df_limited = self.analytics.get_daily_stats(days=1)
        self.assertIsNotNone(df_limited)
    
    def test_get_weak_area_trends(self):
        """Test weak area trends analysis."""
        df = self.analytics.get_weak_area_trends(days=30)
        self.assertIsNotNone(df)
        
        # Check that we have data
        self.assertGreater(len(df.columns), 0)
        
        # Check specific weak areas
        if 'Vocabulary' in df.columns:
            self.assertIsInstance(df['Vocabulary'], pd.Series)
        
        # Test with limited days
        df_limited = self.analytics.get_weak_area_trends(days=1)
        self.assertIsNotNone(df_limited)
    
    def test_generate_progress_chart(self):
        """Test progress chart generation."""
        # Test with specific user
        image = self.analytics.generate_progress_chart('Alice')
        self.assertIsNotNone(image)
        self.assertIsInstance(image, str)
        self.assertTrue(len(image) > 0)
        
        # Test with all users
        image_all = self.analytics.generate_progress_chart()
        self.assertIsNotNone(image_all)
        self.assertIsInstance(image_all, str)
        
        # Test with non-existent user
        image_none = self.analytics.generate_progress_chart('NonExistent')
        self.assertIsNone(image_none)
    
    def test_get_insights(self):
        """Test getting insights from data."""
        insights = self.analytics.get_insights()
        self.assertIsNotNone(insights)
        
        # Check expected keys
        expected_keys = [
            'total_tests', 'best_user', 'best_score', 
            'worst_user', 'worst_avg', 'most_common_level',
            'level_percentage', 'avg_improvement', 'users_with_improvement'
        ]
        
        for key in expected_keys:
            self.assertIn(key, insights)
        
        # Check values
        self.assertEqual(insights['total_tests'], 6)
        self.assertEqual(insights['best_user'], 'Alice')
        self.assertEqual(insights['best_score'], 10)
        self.assertEqual(insights['most_common_level'], 'Advanced')
    
    def test_empty_database(self):
        """Test analytics with empty database."""
        # Create new analytics instance with empty DB
        empty_db_fd, empty_db_path = tempfile.mkstemp()
        empty_analytics = AnalyticsEngine(empty_db_path)
        
        # Initialize empty database
        conn = sqlite3.connect(empty_db_path)
        c = conn.cursor()
        c.execute('''
            CREATE TABLE IF NOT EXISTS exam_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_name TEXT,
                score INTEGER,
                level TEXT,
                timestamp TEXT,
                session_id TEXT,
                question_answers TEXT,
                weak_areas TEXT
            )
        ''')
        c.execute('''
            CREATE TABLE IF NOT EXISTS analytics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT,
                total_tests INTEGER,
                avg_score REAL,
                beginner_count INTEGER,
                intermediate_count INTEGER,
                advanced_count INTEGER,
                most_common_weak_area TEXT
            )
        ''')
        conn.commit()
        conn.close()
        
        # Test various methods with empty data
        self.assertIsNone(empty_analytics.get_user_progress('AnyUser'))
        self.assertIsNone(empty_analytics.get_daily_stats())
        self.assertIsNone(empty_analytics.get_weak_area_trends())
        self.assertIsNone(empty_analytics.generate_progress_chart())
        
        insights = empty_analytics.get_insights()
        self.assertEqual(insights['message'], "Not enough data for insights")
        
        # Clean up
        os.close(empty_db_fd)
        os.unlink(empty_db_path)
    
    def test_dataframe_structures(self):
        """Test that dataframes have correct structures."""
        df = self.analytics.get_user_progress()
        self.assertIsNotNone(df)
        
        # Check data types
        self.assertTrue(pd.api.types.is_datetime64_any_dtype(df['timestamp']))
        self.assertTrue(pd.api.types.is_numeric_dtype(df['score']))
        self.assertTrue(pd.api.types.is_string_dtype(df['level']))
        
        # Check score range
        self.assertTrue((df['score'] >= 0).all())
        self.assertTrue((df['score'] <= 10).all())
    
    def test_weak_area_analysis(self):
        """Test weak area analysis functionality."""
        df = self.analytics.get_weak_area_trends()
        
        if df is not None:
            # Check that all values are numeric (counts)
            for col in df.columns:
                self.assertTrue(pd.api.types.is_numeric_dtype(df[col]))
            
            # Check that all values are non-negative
            self.assertTrue((df >= 0).all().all())
    
    def test_user_progress_with_dates(self):
        """Test user progress with date filtering."""
        # Get all progress
        df_all = self.analytics.get_user_progress()
        self.assertIsNotNone(df_all)
        
        # Check date ordering
        if len(df_all) > 1:
            timestamps = df_all['timestamp'].values
            self.assertTrue((timestamps[1:] >= timestamps[:-1]).all() or 
                          (timestamps[1:] <= timestamps[:-1]).all())

class TestAnalyticsIntegration(unittest.TestCase):
    def setUp(self):
        """Set up test client."""
        app.config['TESTING'] = True
        app.config['DATABASE'] = 'test_users.db'
        self.client = app.test_client()
        
        # Override the app's database path for testing
        self.test_db_path = 'test_users.db'
        
        # Initialize test database
        init_db()
        
        # Insert some test data
        conn = sqlite3.connect(self.test_db_path)
        c = conn.cursor()
        
        test_data = [
            ('TestUser1', 8, 'Advanced', datetime.now().isoformat(), json.dumps(['Grammar'])),
            ('TestUser2', 4, 'Intermediate', datetime.now().isoformat(), json.dumps(['Vocabulary'])),
            ('TestUser3', 2, 'Beginner', datetime.now().isoformat(), json.dumps(['Articles', 'Verb conjugation'])),
        ]
        
        for user, score, level, timestamp, weak_areas in test_data:
            c.execute(
                "INSERT INTO exam_results (user_name, score, level, timestamp, weak_areas) VALUES (?, ?, ?, ?, ?)",
                (user, score, level, timestamp, weak_areas)
            )
        
        conn.commit()
        conn.close()
    
    def tearDown(self):
        """Clean up test database."""
        if os.path.exists(self.test_db_path):
            os.remove(self.test_db_path)
    
    def test_api_stats_endpoint(self):
        """Test the /api/stats endpoint."""
        response = self.client.get('/api/stats')
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertIn('total_tests', data)
        self.assertIn('avg_score', data)
        self.assertIn('max_score', data)
        self.assertIn('min_score', data)
        self.assertIn('level_distribution', data)
        self.assertIn('top_weak_areas', data)
        
        # Check values
        self.assertEqual(data['total_tests'], 3)
        self.assertGreater(data['avg_score'], 0)
    
    def test_dashboard_endpoint(self):
        """Test the /dashboard endpoint."""
        response = self.client.get('/dashboard')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Analytics Dashboard', response.data)
        self.assertIn(b'Total Tests Taken', response.data)
        self.assertIn(b'Average Score', response.data)
    
    def test_analytics_after_exam(self):
        """Test that analytics are updated after taking an exam."""
        # Submit exam
        data = {'user_name': 'AnalyticsTestUser'}
        for i in range(10):
            data[f'q{i}'] = str(i % 4)
        
        response = self.client.post('/exam', data=data, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        
        # Check that analytics were generated
        response = self.client.get('/api/stats')
        data = json.loads(response.data)
        self.assertGreater(data['total_tests'], 3)  # Should include the new test
    
    def test_clear_history_clears_analytics(self):
        """Test that clearing history also clears analytics."""
        # Get initial stats
        response = self.client.get('/api/stats')
        initial_data = json.loads(response.data)
        initial_total = initial_data['total_tests']
        
        # Clear history
        response = self.client.post('/clear_history', follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        
        # Check that stats are reset
        response = self.client.get('/api/stats')
        data = json.loads(response.data)
        self.assertEqual(data['total_tests'], 0)

class TestAnalyticsPerformance(unittest.TestCase):
    def setUp(self):
        """Set up test with larger dataset."""
        self.db_fd, self.db_path = tempfile.mkstemp()
        self.analytics = AnalyticsEngine(self.db_path)
        
        # Initialize database
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute('''
            CREATE TABLE IF NOT EXISTS exam_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_name TEXT,
                score INTEGER,
                level TEXT,
                timestamp TEXT,
                session_id TEXT,
                question_answers TEXT,
                weak_areas TEXT
            )
        ''')
        c.execute('''
            CREATE TABLE IF NOT EXISTS analytics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT,
                total_tests INTEGER,
                avg_score REAL,
                beginner_count INTEGER,
                intermediate_count INTEGER,
                advanced_count INTEGER,
                most_common_weak_area TEXT
            )
        ''')
        conn.commit()
        
        # Insert 100 test records
        weak_areas_options = [
            ['Vocabulary', 'Grammar'],
            ['Verb conjugation'],
            ['Articles', 'Vocabulary'],
            ['Grammar', 'Verb conjugation'],
            ['Vocabulary', 'Articles', 'Grammar'],
            [],
            ['Verb conjugation', 'Grammar'],
        ]
        
        for i in range(100):
            user = f'User{i % 10}'
            score = i % 10
            level = get_level(score)
            timestamp = datetime.now() - timedelta(days=i % 30)
            weak_areas = weak_areas_options[i % len(weak_areas_options)]
            
            c.execute(
                "INSERT INTO exam_results (user_name, score, level, timestamp, weak_areas) VALUES (?, ?, ?, ?, ?)",
                (user, score, level, timestamp.isoformat(), json.dumps(weak_areas))
            )
        
        conn.commit()
        conn.close()
    
    def tearDown(self):
        """Clean up test database."""
        os.close(self.db_fd)
        os.unlink(self.db_path)
    
    def test_performance_with_large_dataset(self):
        """Test performance with larger dataset."""
        import time
        
        # Test get_user_progress
        start = time.time()
        df = self.analytics.get_user_progress()
        elapsed = time.time() - start
        self.assertLess(elapsed, 1.0)  # Should complete in under 1 second
        self.assertEqual(len(df), 100)
        
        # Test get_daily_stats
        start = time.time()
        df_daily = self.analytics.get_daily_stats(days=30)
        elapsed = time.time() - start
        self.assertLess(elapsed, 1.0)
        
        # Test get_weak_area_trends
        start = time.time()
        df_weak = self.analytics.get_weak_area_trends(days=30)
        elapsed = time.time() - start
        self.assertLess(elapsed, 1.0)
        
        # Test generate_progress_chart
        start = time.time()
        chart = self.analytics.generate_progress_chart()
        elapsed = time.time() - start
        self.assertLess(elapsed, 2.0)  # Chart generation might take longer
        self.assertIsNotNone(chart)

if __name__ == '__main__':
    unittest.main()