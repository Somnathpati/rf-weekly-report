import streamlit as st
import sqlite3
from datetime import date, datetime, timedelta
import pandas as pd

# =============================
# CONFIG
# =============================

DB_NAME = "weekly_reports.db"

THEMES = [
    "1. AI-Driven Multilingual Content Localization & Accessible Digital Outreach through Integrated Multichannel Platforms",
    "2. AI-Based Crop Health Detection App and WhatsApp Bot",
    "3. Tele-Consultation Platform Enhancements – Advancing AI-integrated, multilingual, voice-enabled helpline and advisory services",
    "4. Development of Animal Digital Information System",
    "5. FPO Management App – Development and Refinement",
    "6. 24/7 Weather-Based Marine Fisheries Advisories (Machli App)",
    "7. Domain-Specific Data Management Tools (Web Scraping + GIS/ML)",
    "8. Livelihood Advisory Podcasts via Internet Radio",
    "9. RF Livelihood Video Learning App",
    "10. Rural Yellow Pages App – Development & Scale",
    "11. Digital Farm Management System (DFMS)",
    "12. RF Super App – Integrated Delivery",
    "13. E-Learning & Knowledge Dissemination",
    "14. Cloud Migration & Infrastructure Enhancements",
    "15. Early Warning & Disaster Resilience",
    "16. Tech for Social Good",
    "17. Data-Driven Impact Measurement",
    "18. WebKMS + Multilingual AI",
    "19. Geo-Spatial Vulnerability Mapping",
    "20. Water Harvesting Structure Mapping",
    "21. NDVI-Based Crop Yield",
    "22. Multi-Hazard Risk Mapping",
    "23. AGB Estimation",
    "24. Change Detection Monitoring",
    "25. Climate Modeling & Forecasting",
    "26. GIS-Based M&E",
    "27. Spatial Decision Support",
    "28. IT Documentation & Support"
]

EMPLOYEES = [
    "Somnath Pati","Abhrajit Das","Bablu Prasad",
    "Rajak Manjothi","Kushal Kuantia",
    "Priyanka Sharma","Shivam Periwal","Selvaraj","MD Aslam Juneja","Rameswaram Kailasam","Other"
]

DEPARTMENTS = ["Dissemination","KMS","GIS","Platform","Other"]

# =============================
# DATABASE
# =============================

def db():
    return sqlite3.connect(DB_NAME, check_same_thread=False)

def init_db():
    conn = db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS reports(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            submission_date TEXT,
            week_start TEXT,
            week_end TEXT,
            employee TEXT,
            department TEXT,
            theme TEXT,
            work TEXT,
            pending INTEGER,
            justification TEXT,
            updated TEXT
        )
    """)
    conn.commit()
    conn.close()

def save_report(submission_date, week_start, week_end, employee, dept, rows):
    conn = db()

    # Delete existing report for that user+week
    conn.execute("""
        DELETE FROM reports 
        WHERE employee=? AND week_start=? AND week_end=?
    """,(employee,week_start.isoformat(),week_end.isoformat()))

    # Insert new rows
    for r in rows.to_dict("records"):
        if not r["work"] and not r["pending"]:
            continue

        conn.execute("""
            INSERT INTO reports
            (submission_date,week_start,week_end,
             employee,department,
             theme,work,pending,justification,updated)
            VALUES (?,?,?,?,?,?,?,?,?,?)
        """,(
            submission_date.isoformat(),
            week_start.isoformat(),
            week_end.isoformat(),
            employee,
            dept,
            r["theme"],
            r["work"],
            int(r["pending"]),
            r["justification"],
            datetime.now().isoformat()
        ))

    conn.commit()
    conn.close()

def load_user_week(employee, week_start, week_end):
    conn = db()

    df = pd.read_sql("""
        SELECT theme,work,pending,justification
        FROM reports
        WHERE employee=? AND week_start=? AND week_end=?
    """,
    conn,
    params=[employee,week_start.isoformat(),week_end.isoformat()])

    conn.close()

    if df.empty:
        df = pd.DataFrame([{
            "theme":THEMES[0],
            "work":"",
            "pending":False,
            "justification":""
        }])
    else:
        df["pending"] = df["pending"].astype(bool)

    return df

def read_all():
    conn = db()
    df = pd.read_sql("SELECT * FROM reports",conn)
    conn.close()

    if not df.empty:
        for c in ["submission_date","week_start","week_end"]:
            df[c]=pd.to_datetime(df[c]).dt.date

    return df

# =============================
# DATE HELPERS
# =============================

def last_monday():
    today = date.today()
    return today - timedelta(days=today.weekday()+7)

def last_sunday():
    return last_monday()+timedelta(days=6)

# =============================
# STREAMLIT UI
# =============================

init_db()
st.set_page_config("Weekly RF Work Report",layout="wide")

menu = st.sidebar.radio("Menu",
    ["Submit Weekly Report","View Reports"]
)

# =============================
# SUBMIT PAGE
# =============================

if menu=="Submit Weekly Report":

    st.title("📋 Weekly Work Report")

    col1,col2 = st.columns(2)

    with col1:
        emp = st.selectbox("Employee",EMPLOYEES)
        if emp=="Other":
            emp = st.text_input("Enter your name")

    with col2:
        dept = st.selectbox("Department",DEPARTMENTS)

    st.markdown("### Report Dates")

    submission = st.date_input("Submission Date",date.today())
    wk_start = st.date_input("Week Start (last Monday)",last_monday())
    wk_end = st.date_input("Week End (last Sunday)",last_sunday())

    key = f"{emp}_{wk_start}_{wk_end}"

    if "weekkey" not in st.session_state or st.session_state.weekkey!=key:
        st.session_state.weekkey=key
        st.session_state.table = load_user_week(emp,wk_start,wk_end)

    st.markdown("### Add/Edit Your Weekly Activities")

    edited = st.data_editor(
        st.session_state.table,
        num_rows="dynamic",
        hide_index=True,
        use_container_width=True,
        column_config={
            "theme": st.column_config.SelectboxColumn("Theme", options=THEMES),
            "work": st.column_config.TextColumn("Work Done"),
            "pending": st.column_config.CheckboxColumn("Pending"),
            "justification": st.column_config.TextColumn("Justification")
        }
    )

    if st.button("✅ Submit / Update Weekly Report"):
        save_report(submission,wk_start,wk_end,emp,dept,edited)
        st.success("Report saved successfully! ✅")

# =============================
# REPORT VIEW PAGE
# =============================

else:

    st.title("📊 Reports Dashboard")

    df = read_all()

    if df.empty:
        st.warning("No submissions yet.")
    else:

        col1,col2,col3 = st.columns(3)

        with col1:
            period = st.selectbox("Period",
                ["Weekly","Monthly","Quarterly","Half-Yearly","Yearly","All"])

        with col2:
            emp_f = st.selectbox("Employee",
                ["All"]+sorted(df["employee"].unique()))

        with col3:
            dept_f = st.selectbox("Department",
                ["All"]+sorted(df["department"].unique()))

        today = date.today()

        if period!="All":
            if period=="Weekly":
                start=today-timedelta(days=6)
            elif period=="Monthly":
                start=today.replace(day=1)
            elif period=="Quarterly":
                start=date(today.year,((today.month-1)//3)*3+1,1)
            elif period=="Half-Yearly":
                start=date(today.year,1 if today.month<=6 else 7,1)
            elif period=="Yearly":
                start=date(today.year,1,1)

            df=df[df["submission_date"]>=start]

        if emp_f!="All":
            df=df[df["employee"]==emp_f]

        if dept_f!="All":
            df=df[df["department"]==dept_f]

        st.metric("Total Activities",len(df))
        st.metric("Pending Tasks",df["pending"].sum())

        st.subheader("By Employee")
        st.dataframe(df.groupby("employee").size().reset_index(name="Activities"))

        st.subheader("By Theme")
        st.dataframe(df.groupby("theme").size().reset_index(name="Activities"))

        st.subheader("Detailed Report")
        st.dataframe(df)

        csv = df.to_csv(index=False).encode()
        st.download_button("⬇️ Download CSV",csv,"work_report.csv","text/csv")
