import sqlite3
import bcrypt
from datetime import datetime

class Database:
    def __init__(self):
        self.conn = sqlite3.connect('penalty_game.db', check_same_thread=False)
        self.create_tables()
    
    def create_tables(self):
        cursor = self.conn.cursor()
        
        # جدول کاربران
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        ''')
        
        # جدول امتیازات
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS scores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            score INTEGER NOT NULL,
            computer_score INTEGER NOT NULL,
            total_rounds INTEGER DEFAULT 5,
            game_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
        ''')
        
        # جدول جلسات
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS sessions (
            session_id TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            expires_at TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
        ''')
        
        self.conn.commit()
    
    def register_user(self, username, email, password):
        cursor = self.conn.cursor()
        hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
        try:
            cursor.execute(
                'INSERT INTO users (username, email, password) VALUES (?, ?, ?)',
                (username, email, hashed_password)
            )
            self.conn.commit()
            return True, "ثبت‌نام موفقیت‌آمیز بود!"
        except sqlite3.IntegrityError:
            return False, "نام کاربری یا ایمیل تکراری است!"
    
    def verify_user(self, username, password):
        cursor = self.conn.cursor()
        cursor.execute('SELECT id, password FROM users WHERE username = ?', (username,))
        user = cursor.fetchone()
        
        if user:
            user_id, hashed_password = user
            if bcrypt.checkpw(password.encode('utf-8'), hashed_password):
                return True, user_id
        return False, None
    
    def save_score(self, user_id, user_score, computer_score):
        cursor = self.conn.cursor()
        cursor.execute(
            '''INSERT INTO scores (user_id, score, computer_score) 
               VALUES (?, ?, ?)''',
            (user_id, user_score, computer_score)
        )
        self.conn.commit()
        return cursor.lastrowid
    
    def get_user_scores(self, user_id, limit=10):
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT score, computer_score, game_date 
            FROM scores 
            WHERE user_id = ? 
            ORDER BY game_date DESC 
            LIMIT ?
        ''', (user_id, limit))
        return cursor.fetchall()
    
    def get_best_score(self, user_id):
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT MAX(score) as best_score 
            FROM scores 
            WHERE user_id = ?
        ''', (user_id,))
        result = cursor.fetchone()
        return result[0] if result[0] else 0
    
    def get_leaderboard(self, limit=20):
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT 
                u.username,
                MAX(s.score) as best_score,
                COUNT(s.id) as games_played,
                AVG(s.score) as avg_score
            FROM users u
            LEFT JOIN scores s ON u.id = s.user_id
            WHERE s.score IS NOT NULL
            GROUP BY u.id
            ORDER BY best_score DESC, avg_score DESC
            LIMIT ?
        ''', (limit,))
        return cursor.fetchall()
    
    def get_user_stats(self, user_id):
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT 
                COUNT(*) as total_games,
                SUM(score) as total_goals,
                AVG(score) as avg_score,
                MAX(score) as best_score
            FROM scores 
            WHERE user_id = ?
        ''', (user_id,))
        return cursor.fetchone()

# نمونه پایگاه داده
db = Database()