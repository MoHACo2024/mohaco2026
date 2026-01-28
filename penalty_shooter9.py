import streamlit as st
import random
import time
import sqlite3
import bcrypt
from datetime import datetime

# تنظیمات اولیه
st.set_page_config(
    page_title="پنالتی شوتر",
    page_icon="⚽",
    layout="centered"
)

# ============================================
# سیستم پایگاه داده
# ============================================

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

# ============================================
# سیستم احراز هویت
# ============================================

def show_login_page():
    """نمایش صفحه ورود"""
    st.title("🔐 ورود به حساب کاربری")
    
    with st.form("login_form"):
        username = st.text_input("نام کاربری")
        password = st.text_input("رمز عبور", type="password")
        submit = st.form_submit_button("ورود")
        
        if submit:
            if not username or not password:
                st.error("لطفاً تمام فیلدها را پر کنید!")
            else:
                success, user_id = db.verify_user(username, password)
                if success:
                    st.session_state.logged_in = True
                    st.session_state.user_id = user_id
                    st.session_state.username = username
                    st.success(f"خوش آمدید {username}!")
                    st.rerun()
                else:
                    st.error("نام کاربری یا رمز عبور اشتباه است!")
    
    col1, col2 = st.columns([1, 1])
    with col1:
        if st.button("ثبت‌نام", use_container_width=True):
            st.session_state.show_register = True
            st.rerun()
    with col2:
        if st.button("بازی به عنوان مهمان", use_container_width=True):
            st.session_state.logged_in = True
            st.session_state.user_id = None
            st.session_state.username = "مهمان"
            st.rerun()

def show_register_page():
    """نمایش صفحه ثبت‌نام"""
    st.title("📝 ایجاد حساب کاربری جدید")
    
    with st.form("register_form"):
        username = st.text_input("نام کاربری (حداقل ۳ حرف)")
        email = st.text_input("ایمیل")
        password = st.text_input("رمز عبور", type="password")
        confirm_password = st.text_input("تکرار رمز عبور", type="password")
        submit = st.form_submit_button("ثبت‌نام")
        
        if submit:
            # اعتبارسنجی
            if len(username) < 3:
                st.error("نام کاربری باید حداقل ۳ حرف باشد!")
            elif password != confirm_password:
                st.error("رمزهای عبور مطابقت ندارند!")
            elif len(password) < 6:
                st.error("رمز عبور باید حداقل ۶ حرف باشد!")
            elif '@' not in email:
                st.error("لطفاً ایمیل معتبر وارد کنید!")
            else:
                success, message = db.register_user(username, email, password)
                if success:
                    st.success(message)
                    st.info("حالا می‌توانید وارد شوید!")
                    st.session_state.show_register = False
                    st.rerun()
                else:
                    st.error(message)
    
    if st.button("بازگشت به ورود"):
        st.session_state.show_register = False
        st.rerun()

# ============================================
# توابع کمکی
# ============================================

def show_user_stats(user_id):
    """نمایش آمار کاربر"""
    if user_id:
        stats = db.get_user_stats(user_id)
        best_score = db.get_best_score(user_id)
        recent_scores = db.get_user_scores(user_id, 5)
    else:
        stats = (0, 0, 0, 0)
        best_score = 0
        recent_scores = []
    
    st.subheader("📊 آمار بازی‌های شما")
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("تعداد بازی‌ها", stats[0] if stats[0] else 0)
    with col2:
        st.metric("مجموع گل‌ها", stats[1] if stats[1] else 0)
    with col3:
        avg = stats[2] if stats[2] else 0
        st.metric("میانگین گل", f"{avg:.1f}")
    with col4:
        st.metric("بهترین امتیاز", best_score)
    
    if recent_scores:
        st.subheader("🎯 آخرین بازی‌ها")
        for score in recent_scores:
            user_score, computer_score, date = score
            col1, col2, col3 = st.columns([2, 1, 2])
            with col1:
                st.write(f"{date.split()[0]}")
            with col2:
                st.write(f"**{user_score} - {computer_score}**")
            with col3:
                if user_score > computer_score:
                    st.success("🏆 برنده")
                elif user_score < computer_score:
                    st.error("😔 بازنده")
                else:
                    st.info("🤝 مساوی")

def show_leaderboard():
    """نمایش جدول رهبران"""
    st.subheader("🏆 جدول رهبران")
    
    leaders = db.get_leaderboard(10)
    
    if leaders:
        # ایجاد جدول
        leader_html = """
        <style>
        .leaderboard-table {
            width: 100%;
            border-collapse: collapse;
            margin: 20px 0;
            border-radius: 10px;
            overflow: hidden;
            box-shadow: 0 5px 15px rgba(0,0,0,0.1);
        }
        .leaderboard-table th {
            background-color: #1a237e;
            color: white;
            padding: 12px;
            text-align: center;
        }
        .leaderboard-table td {
            padding: 12px;
            text-align: center;
            border-bottom: 1px solid #ddd;
        }
        .gold { background-color: #FFF8E1; font-weight: bold; }
        .silver { background-color: #F5F5F5; }
        .bronze { background-color: #FFF3E0; }
        .rank-1 { color: #FFD700; font-size: 1.2em; }
        .rank-2 { color: #C0C0C0; }
        .rank-3 { color: #CD7F32; }
        </style>
        
        <table class="leaderboard-table">
            <tr>
                <th>رتبه</th>
                <th>نام کاربری</th>
                <th>بهترین امتیاز</th>
                <th>میانگین</th>
                <th>تعداد بازی</th>
            </tr>
        """
        
        for i, (username, best_score, games_played, avg_score) in enumerate(leaders, 1):
            row_class = "gold" if i == 1 else ("silver" if i == 2 else ("bronze" if i == 3 else ""))
            rank_class = "rank-1" if i == 1 else ("rank-2" if i == 2 else ("rank-3" if i == 3 else ""))
            crown = "👑" if i == 1 else ""
            
            leader_html += f"""
            <tr class="{row_class}">
                <td><span class="{rank_class}">{i}</span></td>
                <td><strong>{username}{crown}</strong></td>
                <td><strong>{best_score}</strong></td>
                <td>{avg_score:.1f}</td>
                <td>{games_played}</td>
            </tr>
            """
        
        leader_html += "</table>"
        st.markdown(leader_html, unsafe_allow_html=True)
    else:
        st.info("هنوز امتیازی ثبت نشده است!")

# ============================================
# CSS اصلی
# ============================================

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Vazirmatn:wght@400;700&display=swap');
    
    * {
        font-family: 'Vazirmatn', sans-serif;
    }
    
    .goal-grid {
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        grid-template-rows: repeat(3, 1fr);
        gap: 5px;
        width: 300px;
        height: 300px;
        margin: 20px auto;
        background: linear-gradient(to bottom, #4CAF50, #2E7D32);
        border: 5px solid #795548;
        border-radius: 10px;
        padding: 10px;
        position: relative;
    }
    
    .goal-zone {
        display: flex;
        align-items: center;
        justify-content: center;
        border: 2px dashed rgba(255, 255, 255, 0.5);
        border-radius: 5px;
        cursor: pointer;
        transition: all 0.3s;
        font-size: 20px;
        color: white;
        background: rgba(255, 255, 255, 0.1);
    }
    
    .goal-zone:hover {
        background: rgba(255, 255, 255, 0.3);
        transform: scale(1.05);
    }
    
    .goal-zone.selected {
        background: rgba(255, 215, 0, 0.5) !important;
        border: 2px solid gold !important;
        animation: pulse 1s infinite;
    }
    
    @keyframes pulse {
        0% { box-shadow: 0 0 0 0 rgba(255, 215, 0, 0.7); }
        70% { box-shadow: 0 0 0 10px rgba(255, 215, 0, 0); }
        100% { box-shadow: 0 0 0 0 rgba(255, 215, 0, 0); }
    }
    
    .football-button {
        width: 120px;
        height: 120px;
        border-radius: 50%;
        background: radial-gradient(circle at 30% 30%, #fff, #000);
        border: none;
        color: white;
        font-weight: bold;
        font-size: 18px;
        cursor: pointer;
        box-shadow: 0 10px 20px rgba(0, 0, 0, 0.3);
        transition: all 0.3s;
        margin: 20px auto;
        display: block;
        position: relative;
    }
    
    .football-button:hover:not(:disabled) {
        transform: scale(1.1);
        box-shadow: 0 15px 30px rgba(0, 0, 0, 0.4);
    }
    
    .football-button:disabled {
        opacity: 0.5;
        cursor: not-allowed;
    }
    
    .score-board {
        background: linear-gradient(135deg, #1a237e, #283593);
        color: white;
        padding: 15px;
        border-radius: 15px;
        margin: 10px;
        text-align: center;
        box-shadow: 0 5px 15px rgba(0, 0, 0, 0.2);
    }
    
    .result-card {
        padding: 20px;
        border-radius: 15px;
        margin: 10px 0;
        text-align: center;
        font-size: 1.2em;
        font-weight: bold;
    }
    
    .goal-card {
        background: linear-gradient(135deg, #4CAF50, #2E7D32);
        color: white;
        animation: goalAnimation 1s;
    }
    
    .save-card {
        background: linear-gradient(135deg, #f44336, #d32f2f);
        color: white;
    }
    
    @keyframes goalAnimation {
        0% { transform: scale(0.5); opacity: 0; }
        100% { transform: scale(1); opacity: 1; }
    }
    
    .history-item {
        padding: 10px;
        margin: 5px 0;
        border-radius: 8px;
        background-color: #f5f5f5;
        transition: all 0.3s;
    }
    
    .history-item:hover {
        transform: translateX(5px);
        background-color: #e3f2fd;
    }
    
    .user-bar {
        background: linear-gradient(135deg, #667eea, #764ba2);
        color: white;
        padding: 10px 20px;
        border-radius: 10px;
        margin-bottom: 20px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        box-shadow: 0 3px 10px rgba(0,0,0,0.2);
    }
    
    .user-info {
        display: flex;
        align-items: center;
        gap: 10px;
    }
</style>
""", unsafe_allow_html=True)

# ============================================
# کلاس بازی
# ============================================

class PenaltyGame:
    def __init__(self):
        self.zones = {
            'TL': 'بالا چپ', 'TC': 'بالا وسط', 'TR': 'بالا راست',
            'CL': 'وسط چپ', 'C': 'وسط', 'CR': 'وسط راست',
            'BL': 'پایین چپ', 'BC': 'پایین وسط', 'BR': 'پایین راست'
        }
        self.reset_game()
    
    def reset_game(self):
        self.user_score = 0
        self.computer_score = 0
        self.round = 1
        self.max_rounds = 5
        self.history = []
        self.game_over = False
    
    def take_penalty(self, user_choice):
        computer_choice = random.choice(list(self.zones.keys()))
        
        if user_choice == computer_choice:
            result = 'save'
            self.computer_score += 1
        else:
            result = 'goal'
            self.user_score += 1
        
        self.history.append({
            'round': self.round,
            'user_choice': user_choice,
            'computer_choice': computer_choice,
            'result': result
        })
        
        if self.round >= self.max_rounds:
            self.game_over = True
        else:
            self.round += 1
        
        return result, computer_choice

# ============================================
# تابع اصلی
# ============================================

def main():
    # تنظیم session stateهای جدید
    if 'logged_in' not in st.session_state:
        st.session_state.logged_in = False
    if 'show_register' not in st.session_state:
        st.session_state.show_register = False
    if 'user_id' not in st.session_state:
        st.session_state.user_id = None
    if 'username' not in st.session_state:
        st.session_state.username = None
    if 'show_stats' not in st.session_state:
        st.session_state.show_stats = False
    if 'show_leaderboard' not in st.session_state:
        st.session_state.show_leaderboard = False
    
    # نمایش صفحات احراز هویت
    if not st.session_state.logged_in:
        if st.session_state.show_register:
            show_register_page()
        else:
            show_login_page()
        return
    
    # نوار کاربر در بالای صفحه
    st.markdown(f"""
    <div class="user-bar">
        <div class="user-info">
            <span style="font-size: 24px;">👤</span>
            <div>
                <strong style="font-size: 1.1em;">{st.session_state.username}</strong>
                <div style="font-size: 0.9em; opacity: 0.9;">
                    {'' if st.session_state.user_id else 'وضعیت مهمان'}
                </div>
            </div>
        </div>
        <div style="display: flex; gap: 10px;">
            <button onclick="window.location.href='?show_stats=true'" style="background: #4CAF50; border: none; color: white; padding: 8px 15px; border-radius: 5px; cursor: pointer;">📊 آمار من</button>
            <button onclick="window.location.href='?show_leaderboard=true'" style="background: #2196F3; border: none; color: white; padding: 8px 15px; border-radius: 5px; cursor: pointer;">🏆 جدول رهبران</button>
            <button onclick="window.location.href='?logout=true'" style="background: #f44336; border: none; color: white; padding: 8px 15px; border-radius: 5px; cursor: pointer;">🚪 خروج</button>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # مدیریت دکمه‌های نوار کاربر
    query_params = st.query_params
    
    if 'logout' in query_params:
        st.session_state.logged_in = False
        st.session_state.user_id = None
        st.session_state.username = None
        st.query_params.clear()
        st.rerun()
    
    if 'show_stats' in query_params:
        st.session_state.show_stats = True
        st.query_params.clear()
    
    if 'show_leaderboard' in query_params:
        st.session_state.show_leaderboard = True
        st.query_params.clear()
    
    # نمایش آمار کاربر
    if st.session_state.show_stats:
        show_user_stats(st.session_state.user_id)
        if st.button("بازگشت به بازی", use_container_width=True):
            st.session_state.show_stats = False
            st.rerun()
        return
    
    # نمایش جدول رهبران
    if st.session_state.show_leaderboard:
        show_leaderboard()
        if st.button("بازگشت به بازی", use_container_width=True):
            st.session_state.show_leaderboard = False
            st.rerun()
        return
    
    # قوانین بازی
    st.title("⚽ پنالتی شوتر حرفه‌ای")
    st.markdown("---")

    # ایجاد نمونه بازی
    if 'game' not in st.session_state:
        st.session_state.game = PenaltyGame()
        st.session_state.selected_zone = None
        st.session_state.show_result = False
        st.session_state.last_result = None

    game = st.session_state.game

    # نمایش دروازه ساده
    st.subheader("🎯 روی منطقه مورد نظر کلیک کنید:")

    # ایجاد دروازه با دکمه‌های Streamlit
    cols = st.columns(3)
    zone_buttons = []

    # ردیف اول
    with cols[0]:
        tl = st.button("↖️\nTL", key="tl", use_container_width=True, 
                      type="primary" if st.session_state.selected_zone == 'TL' else "secondary")
        if tl:
            st.session_state.selected_zone = 'TL'
            st.rerun()

    with cols[1]:
        tc = st.button("⬆️\nTC", key="tc", use_container_width=True,
                      type="primary" if st.session_state.selected_zone == 'TC' else "secondary")
        if tc:
            st.session_state.selected_zone = 'TC'
            st.rerun()

    with cols[2]:
        tr = st.button("↗️\nTR", key="tr", use_container_width=True,
                      type="primary" if st.session_state.selected_zone == 'TR' else "secondary")
        if tr:
            st.session_state.selected_zone = 'TR'
            st.rerun()

    # ردیف دوم
    cols = st.columns(3)
    with cols[0]:
        cl = st.button("⬅️\nCL", key="cl", use_container_width=True,
                      type="primary" if st.session_state.selected_zone == 'CL' else "secondary")
        if cl:
            st.session_state.selected_zone = 'CL'
            st.rerun()

    with cols[1]:
        c = st.button("⏺️\nC", key="c", use_container_width=True,
                     type="primary" if st.session_state.selected_zone == 'C' else "secondary")
        if c:
            st.session_state.selected_zone = 'C'
            st.rerun()

    with cols[2]:
        cr = st.button("➡️\nCR", key="cr", use_container_width=True,
                      type="primary" if st.session_state.selected_zone == 'CR' else "secondary")
        if cr:
            st.session_state.selected_zone = 'CR'
            st.rerun()

    # ردیف سوم
    cols = st.columns(3)
    with cols[0]:
        bl = st.button("↙️\nBL", key="bl", use_container_width=True,
                      type="primary" if st.session_state.selected_zone == 'BL' else "secondary")
        if bl:
            st.session_state.selected_zone = 'BL'
            st.rerun()

    with cols[1]:
        bc = st.button("⬇️\nBC", key="bc", use_container_width=True,
                      type="primary" if st.session_state.selected_zone == 'BC' else "secondary")
        if bc:
            st.session_state.selected_zone = 'BC'
            st.rerun()

    with cols[2]:
        br = st.button("↘️\nBR", key="br", use_container_width=True,
                      type="primary" if st.session_state.selected_zone == 'BR' else "secondary")
        if br:
            st.session_state.selected_zone = 'BR'
            st.rerun()

    # نمایش منطقه انتخاب شده
    if st.session_state.selected_zone:
        st.info(f"✅ منطقه انتخاب شده: **{game.zones[st.session_state.selected_zone]}** ({st.session_state.selected_zone})")

    # دکمه توپ برای ضربه
    st.markdown("---")
    st.subheader("⚽ ضربه بزن")

    # نمایش دکمه توپ
    if st.session_state.selected_zone:
        # دکمه فعال
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            if st.button("", key="shoot_button", 
                        help="برای زدن ضربه کلیک کنید",
                        type="primary"):
                
                # اجرای پنالتی
                with st.spinner(f"ضربه به {game.zones[st.session_state.selected_zone]}..."):
                    time.sleep(1.5)
                    result, computer_choice = game.take_penalty(st.session_state.selected_zone)
                    st.session_state.last_result = {
                        'user_zone': st.session_state.selected_zone,
                        'computer_zone': computer_choice,
                        'result': result
                    }
                    
                    # ذخیره امتیاز در دیتابیس اگر کاربر لاگین کرده
                    if st.session_state.user_id and game.game_over:
                        db.save_score(
                            st.session_state.user_id,
                            game.user_score,
                            game.computer_score
                        )
                    
                    st.session_state.selected_zone = None
                    st.session_state.show_result = True
                    st.rerun()
        
        # نمایش توپ زیبا
        st.markdown("""
        <div style="text-align: center; margin: 20px 0;">
            <button class="football-button" onclick="document.querySelector('[data-testid=\'stButton\'] button').click()">
                <span style="font-size: 24px;">⚽</span><br>
                <span style="font-size: 16px;">ضربه بزن!</span>
            </button>
        </div>
        """, unsafe_allow_html=True)
        
        # دکمه لغو
        if st.button("❌ لغو انتخاب", use_container_width=True):
            st.session_state.selected_zone = None
            st.rerun()
    else:
        st.warning("⚠️ لطفاً ابتدا یک منطقه را انتخاب کنید")
        
        # دکمه غیرفعال
        st.markdown("""
        <div style="text-align: center; margin: 20px 0;">
            <button class="football-button" disabled>
                <span style="font-size: 24px;">⚽</span><br>
                <span style="font-size: 16px;">ابتدا منطقه انتخاب کن</span>
            </button>
        </div>
        """, unsafe_allow_html=True)

    # نمایش وضعیت بازی
    st.markdown("---")
    st.subheader("📊 وضعیت بازی")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown(f"""
        <div class="score-board">
            <h3 style="margin: 0;">👤 شما</h3>
            <h1 style="margin: 10px 0; font-size: 3em;">{game.user_score}</h1>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown(f"""
        <div class="score-board">
            <h3 style="margin: 0;">دور</h3>
            <h1 style="margin: 10px 0; font-size: 3em;">{game.round}/{game.max_rounds}</h1>
        </div>
        """, unsafe_allow_html=True)

    with col3:
        st.markdown(f"""
        <div class="score-board">
            <h3 style="margin: 0;">🤖 کامپیوتر</h3>
            <h1 style="margin: 10px 0; font-size: 3em;">{game.computer_score}</h1>
        </div>
        """, unsafe_allow_html=True)

    # نمایش نتیجه آخرین ضربه
    if st.session_state.last_result:
        st.markdown("---")
        st.subheader("📊 نتیجه آخرین ضربه:")
        
        result = st.session_state.last_result
        if result['result'] == 'goal':
            st.markdown(f"""
            <div class="result-card goal-card">
                <h2>⚽ گل زیبا!</h2>
                <p>شما به <strong>{game.zones[result['user_zone']]}</strong> زدید</p>
                <p>دروازه‌بان به <strong>{game.zones[result['computer_zone']]}</strong> پرید</p>
            </div>
            """, unsafe_allow_html=True)
            st.balloons()
        else:
            st.markdown(f"""
            <div class="result-card save-card">
                <h2>🧤 گرفته شد!</h2>
                <p>شما به <strong>{game.zones[result['user_zone']]}</strong> زدید</p>
                <p>دروازه‌بان درست حدس زد و به <strong>{game.zones[result['computer_zone']]}</strong> پرید</p>
            </div>
            """, unsafe_allow_html=True)

    # نمایش تاریخچه
    if game.history:
        st.markdown("---")
        st.subheader("📜 تاریخچه بازی:")
        
        for shot in reversed(game.history[-5:]):
            if shot['result'] == 'goal':
                icon = "⚽"
                result_text = "گل"
                color = "#4CAF50"
            else:
                icon = "🧤"
                result_text = "گرفته شد"
                color = "#f44336"
            
            st.markdown(f"""
            <div class="history-item">
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <div>
                        <strong>دور {shot['round']}:</strong>
                        <span> {game.zones[shot['user_choice']]}</span>
                    </div>
                    <div style="color: {color}; font-weight: bold;">
                        {icon} {result_text}
                    </div>
                    <div>
                        <span>دروازه‌بان: {game.zones[shot['computer_choice']]}</span>
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)

    # اگر بازی تمام شده باشد
    if game.game_over:
        st.markdown("---")
        st.subheader("🎮 پایان بازی")
        
        if game.user_score > game.computer_score:
            st.balloons()
            st.success(f"""
            # 🏆 تبریک! شما برنده شدید! 🏆
            
            ## نتیجه: {game.user_score} - {game.computer_score}
            
            🎉 مهارت فوق‌العاده‌ای داشتید!
            """)
        elif game.user_score < game.computer_score:
            st.error(f"""
            # 😔 کامپیوتر برنده شد!
            
            ## نتیجه: {game.user_score} - {game.computer_score}
            
            💪 دفعه بعد شانس بیشتری بیاورید!
            """)
        else:
            st.info(f"""
            # 🤝 مساوی شد!
            
            ## نتیجه: {game.user_score} - {game.computer_score}
            
            ⚽ بازی هیجان‌انگیزی بود!
            """)

    # دکمه‌های کنترل
    st.markdown("---")
    col1, col2, col3 = st.columns(3)

    with col1:
        if st.button("🔄 بازی جدید", use_container_width=True, type="primary"):
            game.reset_game()
            st.session_state.selected_zone = None
            st.session_state.show_result = False
            st.session_state.last_result = None
            st.rerun()

    with col2:
        if st.button("📋 قوانین بازی", use_container_width=True):
            st.info("""
            **قوانین ساده:**
            1. 9 منطقه در دروازه وجود دارد
            2. یک منطقه را انتخاب کنید
            3. روی توپ کلیک کنید تا ضربه بزنید
            4. اگر دروازه‌بان منطقه درست را انتخاب کند، پنالتی گرفته می‌شود
            5. اگر منطقه اشتباه را انتخاب کند، گل می‌شود
            6. 5 دور بازی کنید و برنده شوید!
            """)

    with col3:
        if st.button("📊 آمار من", use_container_width=True):
            st.session_state.show_stats = True
            st.rerun()

# اجرای برنامه
if __name__ == "__main__":
    main()