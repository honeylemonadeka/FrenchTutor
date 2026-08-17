import sqlite3
import json
from datetime import datetime, timedelta
from collections import defaultdict
import pandas as pd
import matplotlib.pyplot as plt
import io
import base64

class AnalyticsEngine:
    def __init__(self, db_path='users.db'):
        self.db_path = db_path
    
    def get_connection(self):
        return sqlite3.connect(self.db_path)
    
    def get_user_progress(self, user_name=None):
        """Get progress for a specific user or all users."""
        conn = self.get_connection()
        c = conn.cursor()
        
        if user_name:
            c.execute(
                "SELECT timestamp, score, level FROM exam_results WHERE user_name = ? ORDER BY timestamp",
                (user_name,)
            )
        else:
            c.execute("SELECT timestamp, score, level FROM exam_results ORDER BY timestamp")
        
        results = c.fetchall()
        conn.close()
        
        if not results:
            return None
        
        # Convert to DataFrame
        df = pd.DataFrame(results, columns=['timestamp', 'score', 'level'])
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df['date'] = df['timestamp'].dt.date
        
        return df
    
    def get_daily_stats(self, days=30):
        """Get daily statistics for the last N days."""
        conn = self.get_connection()
        c = conn.cursor()
        
        c.execute(
            "SELECT date, total_tests, avg_score, beginner_count, intermediate_count, advanced_count "
            "FROM analytics ORDER BY date DESC LIMIT ?",
            (days,)
        )
        
        results = c.fetchall()
        conn.close()
        
        if not results:
            return None
        
        df = pd.DataFrame(results, columns=['date', 'total_tests', 'avg_score', 
                                           'beginner_count', 'intermediate_count', 'advanced_count'])
        df['date'] = pd.to_datetime(df['date'])
        return df
    
    def get_weak_area_trends(self, days=30):
        """Get trends for weak areas."""
        conn = self.get_connection()
        c = conn.cursor()
        
        # Get results from last N days
        cutoff = (datetime.now() - timedelta(days=days)).isoformat()
        c.execute(
            "SELECT timestamp, weak_areas FROM exam_results WHERE timestamp > ? ORDER BY timestamp",
            (cutoff,)
        )
        
        results = c.fetchall()
        conn.close()
        
        if not results:
            return None
        
        # Process weak areas over time
        data = []
        for timestamp, weak_areas_json in results:
            if weak_areas_json:
                areas = json.loads(weak_areas_json)
                for area in areas:
                    data.append({
                        'date': timestamp[:10],  # YYYY-MM-DD
                        'area': area
                    })
        
        if not data:
            return None
        
        df = pd.DataFrame(data)
        df['date'] = pd.to_datetime(df['date'])
        
        # Pivot to get counts per area per day
        pivot = df.groupby(['date', 'area']).size().unstack(fill_value=0)
        
        return pivot
    
    def generate_progress_chart(self, user_name=None):
        """Generate a progress chart as base64 image."""
        df = self.get_user_progress(user_name)
        if df is None:
            return None
        
        fig, ax = plt.subplots(figsize=(10, 6))
        
        # Plot individual scores
        ax.scatter(df['timestamp'], df['score'], alpha=0.6, label='Scores')
        
        # Plot moving average
        if len(df) > 1:
            df['ma'] = df['score'].rolling(window=min(3, len(df)), min_periods=1).mean()
            ax.plot(df['timestamp'], df['ma'], 'r-', label='Moving Average', linewidth=2)
        
        ax.set_xlabel('Date')
        ax.set_ylabel('Score (out of 10)')
        ax.set_title('French Progress Over Time')
        ax.legend()
        ax.grid(True, alpha=0.3)
        ax.set_ylim(0, 10)
        
        # Convert to base64
        buf = io.BytesIO()
        plt.savefig(buf, format='png', dpi=100, bbox_inches='tight')
        buf.seek(0)
        image_base64 = base64.b64encode(buf.read()).decode()
        plt.close()
        
        return image_base64
    
    def get_insights(self):
        """Get key insights from the data."""
        conn = self.get_connection()
        c = conn.cursor()
        
        # Total tests
        c.execute("SELECT COUNT(*) FROM exam_results")
        total_tests = c.fetchone()[0]
        
        if total_tests == 0:
            conn.close()
            return {"message": "Not enough data for insights"}
        
        # Best and worst performers
        c.execute("SELECT user_name, MAX(score) FROM exam_results GROUP BY user_name ORDER BY MAX(score) DESC LIMIT 1")
        best = c.fetchone()
        
        c.execute("SELECT user_name, AVG(score) FROM exam_results GROUP BY user_name ORDER BY AVG(score) ASC LIMIT 1")
        worst = c.fetchone()
        
        # Most common level
        c.execute("SELECT level, COUNT(*) FROM exam_results GROUP BY level ORDER BY COUNT(*) DESC LIMIT 1")
        most_common_level = c.fetchone()
        
        # Improvement over time
        c.execute("""
            WITH ranked AS (
                SELECT user_name, score, ROW_NUMBER() OVER (PARTITION BY user_name ORDER BY timestamp) as rn
                FROM exam_results
            )
            SELECT user_name, 
                   MAX(CASE WHEN rn = 1 THEN score END) as first_score,
                   MAX(CASE WHEN rn = (SELECT MAX(rn) FROM ranked r2 WHERE r2.user_name = ranked.user_name) THEN score END) as last_score
            FROM ranked
            GROUP BY user_name
            HAVING COUNT(*) > 1
        """)
        improvements = c.fetchall()
        
        avg_improvement = 0
        if improvements:
            diffs = [last - first for _, first, last in improvements]
            avg_improvement = sum(diffs) / len(diffs)
        
        conn.close()
        
        return {
            'total_tests': total_tests,
            'best_user': best[0] if best else None,
            'best_score': best[1] if best else None,
            'worst_user': worst[0] if worst else None,
            'worst_avg': round(worst[1], 2) if worst else None,
            'most_common_level': most_common_level[0] if most_common_level else None,
            'level_percentage': round((most_common_level[1] / total_tests) * 100, 1) if most_common_level else 0,
            'avg_improvement': round(avg_improvement, 2),
            'users_with_improvement': len(improvements)
        }

        def get_user_count(self):
    """Get total number of unique users."""
    conn = self.get_connection()
    c = conn.cursor()
    c.execute("SELECT COUNT(DISTINCT user_name) FROM exam_results WHERE user_name IS NOT NULL AND user_name != 'Anonymous'")
    count = c.fetchone()[0]
    conn.close()
    return count

    def get_level_distribution(self):
        """Get distribution of levels."""
        conn = self.get_connection()
        c = conn.cursor()
        c.execute("SELECT level, COUNT(*) FROM exam_results GROUP BY level")
        results = {level: count for level, count in c.fetchall()}
        conn.close()
        return results