import streamlit as st
from database import db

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
        if st.button("بازگشت به بازی", use_container_width=True):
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