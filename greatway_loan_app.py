import streamlit as st
import pandas as pd
import sqlite3
from datetime import datetime
import hashlib

st.set_page_config(page_title="Greatway Cooperative Loan Tracker", page_icon="🏦", layout="wide")

DB_PATH = "greatway_loans.db"

def get_conn():
    return sqlite3.connect(DB_PATH, check_same_thread=False)

def hash_pw(pw):
    return hashlib.sha256(pw.encode()).hexdigest()

def init_db():
    conn = get_conn()
    c = conn.cursor()
    
    c.execute("""CREATE TABLE IF NOT EXISTS users (
        username TEXT PRIMARY KEY,
        password_hash TEXT,
        role TEXT,
        name TEXT
    )""")
    
    c.execute("""CREATE TABLE IF NOT EXISTS members (
        membership_no TEXT PRIMARY KEY,
        name TEXT,
        phone TEXT,
        savings_balance REAL DEFAULT 0
    )""")
    
    c.execute("""CREATE TABLE IF NOT EXISTS loans (
        loan_id TEXT PRIMARY KEY,
        membership_no TEXT,
        member_name TEXT,
        loan_type TEXT,
        amount REAL,
        balance REAL,
        status TEXT,
        disbursed_date TEXT,
        tenor_months INTEGER,
        guarantors TEXT
    )""")
    
    # Seed users
    c.execute("SELECT COUNT(*) FROM users")
    if c.fetchone()[0] == 0:
        users = [
            ("officer", hash_pw("greatway2026"), "officer", "Loan Tracking Officer"),
            ("committee", hash_pw("committee2026"), "committee", "Loan Committee"),
            ("012", hash_pw("member123"), "member", "Ashiru Abdullah"),
            ("030", hash_pw("member123"), "member", "Adam Mariam"),
            ("005", hash_pw("member123"), "member", "Akinyemi Saheed"),
        ]
        c.executemany("INSERT INTO users VALUES (?,?,?,?)", users)
        
        members = [
            ("012", "Ashiru Abdullah", "07063939946", 200000),
            ("030", "Adam Mariam", "08134053415", 75000),
            ("005", "Akinyemi Saheed", "08051162809", 80000),
        ]
        c.executemany("INSERT INTO members VALUES (?,?,?,?)", members)
    
    conn.commit()
    conn.close()

init_db()

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

def login_box():
    st.sidebar.title("🔐 Login")
    u = st.sidebar.text_input("Username / Membership No")
    p = st.sidebar.text_input("Password", type="password")
    if st.sidebar.button("Login", use_container_width=True):
        conn = get_conn()
        user = conn.execute("SELECT password_hash, role, name FROM users WHERE username = ?", (u,)).fetchone()
        conn.close()
        if user and user[0] == hash_pw(p):
            st.session_state.update({"logged_in": True, "user": u, "role": user[1], "name": user[2]})
            st.rerun()
        else:
            st.sidebar.error("Invalid credentials")
    st.sidebar.info("""
**Demo Logins**
- Officer: officer / greatway2026
- Committee: committee / committee2026
- Member: 012 / member123
    """)

if not st.session_state.logged_in:
    st.title("🏦 Greatway Cooperative Society")
    st.subheader("Loan Tracking System")
    login_box()
    st.stop()

st.sidebar.success(f"Welcome, {st.session_state.name}")
st.sidebar.caption(f"Role: {st.session_state.role.title()}")

# Change own password
with st.sidebar.expander("🔑 Change My Password"):
    old = st.text_input("Current Password", type="password", key="old")
    new1 = st.text_input("New Password", type="password", key="n1")
    new2 = st.text_input("Confirm New Password", type="password", key="n2")
    if st.button("Update My Password"):
        if new1 != new2:
            st.error("Passwords do not match")
        elif len(new1) < 6:
            st.error("Minimum 6 characters")
        else:
            conn = get_conn()
            cur = conn.execute("SELECT password_hash FROM users WHERE username = ?", (st.session_state.user,)).fetchone()
            if cur and cur[0] == hash_pw(old):
                conn.execute("UPDATE users SET password_hash = ? WHERE username = ?", (hash_pw(new1), st.session_state.user))
                conn.commit()
                st.success("Password changed successfully!")
            else:
                st.error("Current password is wrong")
            conn.close()

if st.sidebar.button("Logout"):
    st.session_state.clear()
    st.rerun()

# Navigation
role = st.session_state.role
if role == "officer":
    pages = ["Dashboard", "Reset Member Password", "Members", "All Loans"]
elif role == "committee":
    pages = ["Dashboard"]
else:
    pages = ["My Profile", "My Savings"]

page = st.sidebar.radio("Menu", pages)

def load_df(query):
    conn = get_conn()
    df = pd.read_sql(query, conn)
    conn.close()
    return df

if page == "Reset Member Password":
    st.title("🔑 Reset Member Password")
    members = load_df("SELECT membership_no, name FROM members")
    if not members.empty:
        choice = st.selectbox("Select Member", members.membership_no + " — " + members.name)
        mem_no = choice.split(" — ")[0]
        new_password = st.text_input("Set New Password", type="password")
        if st.button("Reset Password"):
            if len(new_password) < 6:
                st.error("Password must be at least 6 characters")
            else:
                conn = get_conn()
                exists = conn.execute("SELECT 1 FROM users WHERE username = ?", (mem_no,)).fetchone()
                name = members[members.membership_no == mem_no].iloc[0]["name"]
                if exists:
                    conn.execute("UPDATE users SET password_hash = ? WHERE username = ?", (hash_pw(new_password), mem_no))
                else:
                    conn.execute("INSERT INTO users (username, password_hash, role, name) VALUES (?,?,?,?)",
                                 (mem_no, hash_pw(new_password), "member", name))
                conn.commit()
                conn.close()
                st.success(f"Password reset for **{choice}**")
                st.info(f"Temporary password: `{new_password}`")

elif page == "Dashboard":
    st.title("📊 Dashboard")
    st.success("Greatway Cooperative Loan Tracker is running.")
    st.write("Password change and reset features are active.")

elif page == "Members":
    st.title("👥 Members")
    st.dataframe(load_df("SELECT * FROM members"), use_container_width=True, hide_index=True)

elif page == "All Loans":
    st.title("📋 Loans")
    try:
        st.dataframe(load_df("SELECT * FROM loans"), use_container_width=True, hide_index=True)
    except:
        st.info("No loans yet.")

elif page == "My Profile":
    st.title("My Profile")
    st.write(f"**Name:** {st.session_state.name}")
    st.write(f"**Membership No:** {st.session_state.user}")

elif page == "My Savings":
    st.title("My Savings")
    df = load_df(f"SELECT savings_balance FROM members WHERE membership_no = '{st.session_state.user}'")
    if not df.empty:
        st.metric("Savings Balance", f"₦{df.iloc[0].savings_balance:,.0f}")

st.sidebar.markdown("---")
st.sidebar.caption("Greatway Cooperative Society")