# EduPro – Actual Dataset Project

This project is configured for the supplied `EduPro Online Platform.xlsx` workbook.

## Workbook sheets and actual columns

- **Users** (3,000 rows): UserID, UserName, Age, Gender, Email
- **Teachers** (60 rows): TeacherID, TeacherName, Age, Gender, Expertise, YearsOfExperience, TeacherRating
- **Courses** (60 rows): CourseID, CourseName, CourseCategory, CourseType, CourseLevel, CoursePrice, CourseDuration, CourseRating
- **Transactions** (10,000 rows): TransactionID, UserID, CourseID, TransactionDate, Amount, PaymentMethod, TeacherID

The primary learner analysis joins Transactions to Users on `UserID`, then to Courses on `CourseID`. Teacher information is joined using `TeacherID` for contextual display.

## Setup (Windows / VS Code)

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Run dashboard:
```bash
streamlit run app.py
```

Run standalone EDA:
```bash
python analysis/eda.py
```

The app loads the included workbook automatically when it is beside `app.py`. Alternatively, upload the workbook in the sidebar.

## Age group definitions
Under 18 (age <=17), 18–25, 26–35, 36–45, and 45+. The supplied Users data has ages from 15 to 35, so 36–45 and 45+ will have zero learners for this dataset. This is a property of the supplied data, not an error.

## Metric definitions
- Total enrollments: number of valid transaction rows after matching a user and a course.
- Unique learners: distinct UserIDs represented in the filtered enrollment records.
- Courses enrolled: distinct CourseIDs represented in filtered records.
- Enrollments per learner: valid transaction rows divided by distinct UserIDs.
- Age group enrollments: transaction count grouped by learner age band.
- Gender distribution: count of registered Users by gender in the demographic tab.
- Category / course level preference: transaction count grouped by course category or level.

## Interpretation notes
- The workbook has four sheets, not three; Teachers is included in addition to Users, Courses and Transactions.
- The supplied workbook has no missing values or exact duplicate rows in any of its four sheets.
- This is descriptive analysis, not a prediction model.
- Course enrollment counts are transaction counts; they should not be described as unique learners.
- The dashboard does not use Amount or PaymentMethod for the core analysis, consistent with the project scope of learner demographics and enrollment behavior rather than monetization.
