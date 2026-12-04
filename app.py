import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px

st.set_page_config(page_title="EduPro Learner Analytics", page_icon="🎓", layout="wide")
st.title("🎓 EduPro – Learner Demographics & Course Enrollment Behavior")
st.caption("Exploratory data analysis of the supplied EduPro Online Platform workbook")

REQUIRED = {
    "Users": ["UserID", "UserName", "Age", "Gender", "Email"],
    "Teachers": ["TeacherID", "TeacherName", "Age", "Gender", "Expertise",
                 "YearsOfExperience", "TeacherRating"],
    "Courses": ["CourseID", "CourseName", "CourseCategory", "CourseType",
                "CourseLevel", "CoursePrice", "CourseDuration", "CourseRating"],
    "Transactions": ["TransactionID", "UserID", "CourseID", "TransactionDate",
                     "Amount", "PaymentMethod", "TeacherID"]
}
AGE_ORDER = ["Under 18", "18–25", "26–35", "36–45", "45+"]

@st.cache_data
def read_workbook(file):
    sheets = {name: pd.read_excel(file, sheet_name=name) for name in REQUIRED}
    return sheets

def clean_and_join(sheets):
    users = sheets["Users"].copy()
    teachers = sheets["Teachers"].copy()
    courses = sheets["Courses"].copy()
    tx = sheets["Transactions"].copy()

    # Validate the actual columns in the supplied workbook.
    for name, required in REQUIRED.items():
        missing = sorted(set(required) - set(sheets[name].columns))
        if missing:
            raise ValueError(f"{name} sheet is missing columns: {missing}")

    # Standardize text columns without altering the original source workbook.
    text_cols = {
        "Users": (users, ["UserID", "UserName", "Gender"]),
        "Teachers": (teachers, ["TeacherID", "TeacherName", "Gender", "Expertise"]),
        "Courses": (courses, ["CourseID", "CourseName", "CourseCategory", "CourseType", "CourseLevel"]),
        "Transactions": (tx, ["TransactionID", "UserID", "CourseID", "TeacherID", "PaymentMethod"])
    }
    for _, (frame, cols) in text_cols.items():
        for col in cols:
            frame[col] = frame[col].astype("string").str.strip()

    users["Age"] = pd.to_numeric(users["Age"], errors="coerce")
    teachers["Age"] = pd.to_numeric(teachers["Age"], errors="coerce")
    teachers["YearsOfExperience"] = pd.to_numeric(teachers["YearsOfExperience"], errors="coerce")
    teachers["TeacherRating"] = pd.to_numeric(teachers["TeacherRating"], errors="coerce")
    courses["CoursePrice"] = pd.to_numeric(courses["CoursePrice"], errors="coerce")
    courses["CourseDuration"] = pd.to_numeric(courses["CourseDuration"], errors="coerce")
    courses["CourseRating"] = pd.to_numeric(courses["CourseRating"], errors="coerce")
    tx["Amount"] = pd.to_numeric(tx["Amount"], errors="coerce")
    tx["TransactionDate"] = pd.to_datetime(tx["TransactionDate"], errors="coerce")

    # Deduplicate primary keys, keeping the first occurrence.
    for frame, key in [(users, "UserID"), (teachers, "TeacherID"),
                       (courses, "CourseID"), (tx, "TransactionID")]:
        frame.drop_duplicates(subset=[key], keep="first", inplace=True)

    # Merge Transactions -> Users -> Courses -> Teachers.
    joined = tx.merge(users, on="UserID", how="left", indicator="user_join")
    joined = joined.merge(courses, on="CourseID", how="left", indicator="course_join")
    joined = joined.merge(
        teachers[["TeacherID", "TeacherName", "Expertise", "TeacherRating"]],
        on="TeacherID", how="left", indicator="teacher_join"
    )

    # Keep rows linked to a known learner and course for learner-course analysis.
    valid = joined[
        (joined["user_join"] == "both") &
        (joined["course_join"] == "both")
    ].copy()

    bins = [0, 17, 25, 35, 45, np.inf]
    labels = AGE_ORDER
    valid["AgeGroup"] = pd.cut(
        valid["Age"], bins=bins, labels=labels,
        right=True, include_lowest=True
    )
    return users, teachers, courses, tx, joined, valid

st.sidebar.header("📁 Dataset")
uploaded = st.sidebar.file_uploader(
    "Upload the EduPro workbook (.xlsx)", type=["xlsx"]
)
default_path = "EduPro Online Platform.xlsx"

try:
    if uploaded is not None:
        sheets = read_workbook(uploaded)
    else:
        try:
            sheets = read_workbook(default_path)
            st.sidebar.success("Using the supplied EduPro workbook.")
        except Exception:
            st.warning("Upload 'EduPro Online Platform.xlsx' in the sidebar, or place it beside app.py.")
            st.stop()

    users, teachers, courses, transactions, joined, df = clean_and_join(sheets)
except Exception as e:
    st.error(f"Unable to load workbook: {e}")
    st.stop()

if df.empty:
    st.error("No valid transaction rows could be joined to both a user and a course.")
    st.stop()

# Data-quality / join diagnostics.
st.sidebar.divider()
st.sidebar.header("🎛️ Filters")

age_present = [x for x in AGE_ORDER if x in df["AgeGroup"].astype("string").dropna().unique()]
genders = sorted(df["Gender"].dropna().astype(str).unique())
categories = sorted(df["CourseCategory"].dropna().astype(str).unique())
levels = sorted(df["CourseLevel"].dropna().astype(str).unique())
types = sorted(df["CourseType"].dropna().astype(str).unique())

f_age = st.sidebar.multiselect("Age group", AGE_ORDER, default=age_present)
f_gender = st.sidebar.multiselect("Gender", genders, default=genders)
f_category = st.sidebar.multiselect("Course category", categories, default=categories)
f_level = st.sidebar.multiselect("Course level", levels, default=levels)
f_type = st.sidebar.multiselect("Course type", types, default=types)

filtered = df[
    df["AgeGroup"].astype("string").isin(f_age) &
    df["Gender"].astype(str).isin(f_gender) &
    df["CourseCategory"].astype(str).isin(f_category) &
    df["CourseLevel"].astype(str).isin(f_level) &
    df["CourseType"].astype(str).isin(f_type)
].copy()

with st.expander("🔍 Data quality and source workbook checks", expanded=False):
    quality_cols = st.columns(4)
    for col, (name, frame) in zip(quality_cols, [
        ("Users", users), ("Teachers", teachers), ("Courses", courses), ("Transactions", transactions)
    ]):
        col.metric(f"{name} rows", f"{len(frame):,}")
    q1, q2, q3 = st.columns(3)
    q1.metric("Transactions without matching user", f"{(joined['user_join'] != 'both').sum():,}")
    q2.metric("Transactions without matching course", f"{(joined['course_join'] != 'both').sum():,}")
    q3.metric("Transactions without matching teacher", f"{(joined['teacher_join'] != 'both').sum():,}")
    st.write("Missing values by source sheet")
    for name, frame in [("Users", users), ("Teachers", teachers),
                        ("Courses", courses), ("Transactions", transactions)]:
        st.markdown(f"**{name}**")
        st.dataframe(frame.isna().sum().rename("Missing values").to_frame(),
                     use_container_width=True)

st.subheader("📌 Platform overview")
if filtered.empty:
    st.info("No rows match these filters. Change the sidebar selections.")
    st.stop()

n_enroll = len(filtered)
n_learners = filtered["UserID"].nunique()
n_courses = filtered["CourseID"].nunique()
avg_per_learner = n_enroll / n_learners if n_learners else 0
n_categories = filtered["CourseCategory"].nunique()

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Enrollments", f"{n_enroll:,}")
k2.metric("Unique learners", f"{n_learners:,}")
k3.metric("Courses enrolled", f"{n_courses:,}")
k4.metric("Enrollments / learner", f"{avg_per_learner:.2f}")
k5.metric("Categories", f"{n_categories:,}")

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "Learner demographics", "Enrollment behavior", "Course preferences",
    "Demographic comparisons", "Explore records"
])

with tab1:
    st.subheader("Who are the learners?")
    a, b = st.columns(2)
    age_users = users.copy()
    age_users["AgeGroup"] = pd.cut(
        age_users["Age"], [0,17,25,35,45,np.inf],
        labels=AGE_ORDER, right=True, include_lowest=True
    )
    age_counts = age_users.groupby("AgeGroup", observed=False)["UserID"].nunique().reindex(AGE_ORDER, fill_value=0).reset_index()
    age_counts.columns = ["Age group", "Unique learners"]
    a.plotly_chart(px.bar(age_counts, x="Age group", y="Unique learners",
                          text="Unique learners", title="Unique learners by age group"),
                   use_container_width=True)
    gender_users = users["Gender"].value_counts().rename_axis("Gender").reset_index(name="Learners")
    b.plotly_chart(px.pie(gender_users, names="Gender", values="Learners",
                          hole=.42, title="Gender distribution of registered learners"),
                   use_container_width=True)
    st.write("Age summary")
    st.dataframe(users["Age"].describe().to_frame("Age"), use_container_width=True)

with tab2:
    st.subheader("When and how often do learners enroll?")
    a, b = st.columns(2)
    age_enroll = filtered.groupby("AgeGroup", observed=False).size().reindex(AGE_ORDER, fill_value=0).reset_index(name="Enrollments")
    age_enroll.columns = ["Age group", "Enrollments"]
    a.plotly_chart(px.bar(age_enroll, x="Age group", y="Enrollments",
                          text="Enrollments", title="Enrollments by age group"),
                   use_container_width=True)
    monthly = filtered.dropna(subset=["TransactionDate"]).copy()
    if not monthly.empty:
        monthly["Month"] = monthly["TransactionDate"].dt.to_period("M").astype(str)
        monthly_counts = monthly.groupby("Month").size().reset_index(name="Enrollments")
        b.plotly_chart(px.line(monthly_counts, x="Month", y="Enrollments",
                               markers=True, title="Monthly enrollment trend"),
                       use_container_width=True)
    else:
        b.info("No valid transaction dates to plot.")
    per_user = filtered.groupby("UserID").size().rename("Enrollments")
    st.write("Enrollment concentration among learners")
    st.write(per_user.describe().to_frame("Enrollments per learner"))

with tab3:
    st.subheader("Which courses are preferred?")
    a, b = st.columns(2)
    category = filtered.groupby("CourseCategory").size().sort_values(ascending=False).reset_index(name="Enrollments")
    a.plotly_chart(px.bar(category, x="CourseCategory", y="Enrollments",
                          text="Enrollments", title="Enrollments by course category"),
                   use_container_width=True)
    level = filtered.groupby("CourseLevel").size().reset_index(name="Enrollments")
    b.plotly_chart(px.pie(level, names="CourseLevel", values="Enrollments",
                          hole=.42, title="Enrollments by course level"),
                   use_container_width=True)
    c, d = st.columns(2)
    typ = filtered.groupby("CourseType").size().reset_index(name="Enrollments")
    c.plotly_chart(px.bar(typ, x="CourseType", y="Enrollments",
                          text="Enrollments", title="Free vs paid course enrollments"),
                   use_container_width=True)
    popular = filtered.groupby(["CourseID", "CourseName", "CourseCategory", "CourseLevel"]).size().reset_index(name="Enrollments").sort_values("Enrollments", ascending=False).head(10)
    d.markdown("**Top 10 courses by enrollment**")
    d.dataframe(popular, use_container_width=True, hide_index=True)

with tab4:
    st.subheader("How do preferences vary by learner segment?")
    a, b = st.columns(2)
    age_category = pd.crosstab(filtered["AgeGroup"], filtered["CourseCategory"]).reindex(AGE_ORDER)
    a.plotly_chart(px.imshow(age_category, text_auto=True, aspect="auto",
                             labels=dict(x="Course category", y="Age group", color="Enrollments"),
                             title="Age group vs course category"),
                   use_container_width=True)
    gender_level = pd.crosstab(filtered["Gender"], filtered["CourseLevel"])
    b.plotly_chart(px.imshow(gender_level, text_auto=True, aspect="auto",
                             labels=dict(x="Course level", y="Gender", color="Enrollments"),
                             title="Gender vs course level"),
                   use_container_width=True)
    st.markdown("**Course type preference by age group**")
    st.dataframe(pd.crosstab(filtered["AgeGroup"], filtered["CourseType"]).reindex(AGE_ORDER),
                 use_container_width=True)

with tab5:
    st.subheader("Filtered transaction-level data")
    cols = ["TransactionID", "TransactionDate", "UserID", "UserName", "Age",
            "AgeGroup", "Gender", "CourseID", "CourseName", "CourseCategory",
            "CourseType", "CourseLevel", "TeacherID", "TeacherName"]
    st.dataframe(filtered[cols], use_container_width=True, hide_index=True)
    st.download_button("Download filtered enrollment data (CSV)",
                       filtered[cols].to_csv(index=False).encode("utf-8"),
                       "edupro_filtered_enrollments.csv", "text/csv")

st.divider()
st.subheader("💡 Insights from the selected data")
insights = []
for col, label in [("AgeGroup", "Age group"), ("CourseCategory", "Course category"),
                   ("CourseLevel", "Course level"), ("Gender", "Gender")]:
    counts = filtered[col].value_counts(dropna=True)
    if not counts.empty:
        insights.append(f"- Highest enrollment count by {label.lower()}: **{counts.index[0]}** ({counts.iloc[0]:,} records).")
for line in insights:
    st.markdown(line)
st.caption("Counts in course-preference charts represent transaction records. Unique learner charts count distinct UserIDs. "
           "This is descriptive analysis; it does not establish causation or predict future behavior.")
