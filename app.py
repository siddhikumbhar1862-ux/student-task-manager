
from flask import Flask, render_template, request, redirect, session
from db_config import get_database_connection

app = Flask(__name__)
app.secret_key = 'student_task_manager'


# Login Page
@app.route('/login', methods=['GET', 'POST'])
def login():

    if 'user_id' in session:
        return redirect('/')

    if request.method == 'POST':

        username = request.form.get('username')
        password = request.form.get('password')

        connection = get_database_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT user_id, username, full_name
            FROM users
            WHERE username = %s AND password = %s
        """, (username, password))

        user = cursor.fetchone()

        cursor.close()
        connection.close()

        if user:
            session.clear()
            session['user_id'] = user['user_id']
            session['full_name'] = user['full_name']
            return redirect('/')

        return render_template(
            'login.html',
            error='Invalid Username or Password'
        )

    return render_template('login.html')


# Logout
@app.route('/logout')
def logout():

    session.clear()
    return redirect('/login')


# Home Page / Dashboard
@app.route('/')
@app.route('/dashboard')
def home():

    if 'user_id' not in session:
        return redirect('/login')

    connection = get_database_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("SELECT COUNT(*) AS total FROM students")
    total_students = cursor.fetchone()['total']

    cursor.execute("SELECT COUNT(*) AS total FROM tasks")
    total_tasks = cursor.fetchone()['total']

    cursor.execute("SELECT COUNT(*) AS total FROM attendance")
    total_attendance = cursor.fetchone()['total']

    cursor.execute("""
        SELECT COUNT(DISTINCT course_name) AS total
        FROM students
    """)
    total_courses = cursor.fetchone()['total']

    cursor.close()
    connection.close()

    return render_template(
        'index.html',
        total=total_students,
        total_students=total_students,
        total_tasks=total_tasks,
        total_attendance=total_attendance,
        total_courses=total_courses,
        full_name=session.get('full_name')
    )


# Students Page
@app.route('/students')
def students():

    if 'user_id' not in session:
        return redirect('/login')

    connection = get_database_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT *
        FROM students
        ORDER BY student_id DESC
    """)

    student_records = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        'students.html',
        students=student_records
    )


# Add Student
@app.route('/add_students/', methods=['GET', 'POST'])
def add_students():

    if 'user_id' not in session:
        return redirect('/login')

    if request.method == 'POST':

        first_name = request.form.get('first_name')
        last_name = request.form.get('last_name')
        gender = request.form.get('gender')
        mobile_no = request.form.get('mobile_no')
        email = request.form.get('email')
        course_name = request.form.get('course_name')

        connection = get_database_connection()
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO students
            (first_name, last_name, gender, mobile_no,
             email, course_name, admission_date)
            VALUES (%s, %s, %s, %s, %s, %s, CURDATE())
        """, (
            first_name,
            last_name,
            gender,
            mobile_no,
            email,
            course_name
        ))

        connection.commit()

        cursor.close()
        connection.close()

        return redirect('/students')

    return render_template('add_students.html')


# Edit Student
@app.route('/edit_student/<int:student_id>', methods=['GET', 'POST'])
def edit_student(student_id):

    if 'user_id' not in session:
        return redirect('/login')

    connection = get_database_connection()
    cursor = connection.cursor(dictionary=True)

    if request.method == 'POST':

        first_name = request.form.get('first_name')
        last_name = request.form.get('last_name')
        gender = request.form.get('gender')
        mobile_no = request.form.get('mobile_no')
        email = request.form.get('email')
        course_name = request.form.get('course_name')

        cursor.execute("""
            UPDATE students
            SET first_name = %s,
                last_name = %s,
                gender = %s,
                mobile_no = %s,
                email = %s,
                course_name = %s
            WHERE student_id = %s
        """, (
            first_name,
            last_name,
            gender,
            mobile_no,
            email,
            course_name,
            student_id
        ))

        connection.commit()

        cursor.close()
        connection.close()

        return redirect('/students')

    cursor.execute("""
        SELECT *
        FROM students
        WHERE student_id = %s
    """, (student_id,))

    student = cursor.fetchone()

    cursor.close()
    connection.close()

    return render_template(
        'edit_student.html',
        student=student
    )


# Delete Student
@app.route('/delete_student/<int:student_id>')
def delete_student(student_id):

    if 'user_id' not in session:
        return redirect('/login')

    connection = get_database_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            DELETE FROM students
            WHERE student_id = %s
        """, (student_id,))

        connection.commit()

    except Exception as e:
        connection.rollback()
        print("Delete Error:", e)

    cursor.close()
    connection.close()

    return redirect('/students')


# Attendance Page
@app.route('/attendance', methods=['GET', 'POST'])
def attendance():

    if 'user_id' not in session:
        return redirect('/login')

    connection = get_database_connection()
    cursor = connection.cursor(dictionary=True)

    if request.method == 'POST':

        student_id = request.form.get('student_id')
        attendance_date = request.form.get('attendance_date')
        attendance_status = request.form.get('attendance_status')
        remarks = request.form.get('remarks')

        cursor.execute("""
            INSERT INTO attendance
            (student_id, attendance_date, attendance_status, remarks)
            VALUES (%s, %s, %s, %s)
        """, (
            student_id,
            attendance_date,
            attendance_status,
            remarks
        ))

        connection.commit()

        cursor.close()
        connection.close()

        return redirect('/attendance_report')

    cursor.execute("""
        SELECT student_id, first_name, last_name
        FROM students
        ORDER BY first_name
    """)

    student_records = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        'attendance.html',
        students=student_records
    )


# Attendance Report
@app.route('/attendance_report')
def attendance_report():

    if 'user_id' not in session:
        return redirect('/login')

    connection = get_database_connection()
    cursor = connection.cursor(dictionary=True)

    query = """
        SELECT
            attendance.attendance_id,
            attendance.student_id,
            students.first_name,
            students.last_name,
            students.course_name,
            attendance.attendance_date,
            attendance.attendance_status,
            attendance.remarks
        FROM attendance
        LEFT JOIN students
        ON attendance.student_id = students.student_id
        ORDER BY attendance.attendance_date DESC
    """

    cursor.execute(query)
    attendance_record = cursor.fetchall()

    print("ATTENDANCE DATA:", attendance_record)

    cursor.close()
    connection.close()

    return render_template(
        'attendance_report.html',
        attendance_record=attendance_record
    )


# Attendance Summary
@app.route('/attendance_summary')
def attendance_summary():

    if 'user_id' not in session:
        return redirect('/login')

    connection = get_database_connection()
    cursor = connection.cursor(dictionary=True)

    query = """
        SELECT
            attendance_date,
            COUNT(*) AS total_attendance,

            SUM(
                CASE
                    WHEN attendance_status = 'Present'
                    THEN 1 ELSE 0
                END
            ) AS present_count,

            SUM(
                CASE
                    WHEN attendance_status = 'Absent'
                    THEN 1 ELSE 0
                END
            ) AS absent_count,

            SUM(
                CASE
                    WHEN attendance_status = 'Leave'
                    THEN 1 ELSE 0
                END
            ) AS leave_count

        FROM attendance
        GROUP BY attendance_date
        ORDER BY attendance_date DESC
    """

    cursor.execute(query)
    attendance_summary_records = cursor.fetchall()

    print("ATTENDANCE SUMMARY:", attendance_summary_records)

    cursor.close()
    connection.close()

    return render_template(
        'attendance_summary.html',
        attendance_summary_records=attendance_summary_records
    )


# Add Task
@app.route('/add_task', methods=['GET', 'POST'])
def add_task():

    if 'user_id' not in session:
        return redirect('/login')

    if request.method == 'POST':

        task_name = request.form.get('task_name')
        due_date = request.form.get('due_date')
        maximum_marks = request.form.get('maximum_marks') or 100
        task_description = request.form.get('task_description')

        connection = get_database_connection()
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO tasks
            (task_name, due_date, maximum_marks, task_description)
            VALUES (%s, %s, %s, %s)
        """, (
            task_name,
            due_date if due_date else None,
            maximum_marks,
            task_description
        ))

        connection.commit()

        cursor.close()
        connection.close()

        return redirect('/tasks')

    return render_template('add_task.html')


# Tasks Page
@app.route('/tasks')
def tasks():

    if 'user_id' not in session:
        return redirect('/login')

    connection = get_database_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT *
        FROM tasks
        ORDER BY task_id DESC
    """)

    task_records = cursor.fetchall()

    print("TASK DATA:", task_records)

    cursor.close()
    connection.close()

    return render_template(
        'tasks.html',
        tasks=task_records
    )


# Assign Task
@app.route('/assign_task', methods=['GET', 'POST'])
def assign_task():

    if 'user_id' not in session:
        return redirect('/login')

    connection = get_database_connection()
    cursor = connection.cursor(dictionary=True)

    if request.method == 'POST':

        student_id = request.form.get('student_id')
        task_id = request.form.get('task_id')
        submission_status = request.form.get('submission_status') or 'Pending'
        marks_obtained = request.form.get('marks_obtained')
        remarks = request.form.get('remarks')
        submission_date = request.form.get('submission_date')

        if not marks_obtained:
            marks_obtained = None

        if not submission_date:
            submission_date = None

        try:
            cursor.execute("""
                INSERT INTO student_tasks
                (
                    student_id,
                    task_id,
                    submission_status,
                    marks_obtained,
                    submission_date,
                    remarks
                )
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (
                student_id,
                task_id,
                submission_status,
                marks_obtained,
                submission_date,
                remarks
            ))

            connection.commit()

        except Exception as e:
            connection.rollback()
            print("Assign Task Error:", e)

        cursor.close()
        connection.close()

        return redirect('/student_tasks')

    cursor.execute("""
        SELECT student_id, first_name, last_name
        FROM students
        ORDER BY first_name
    """)

    student_records = cursor.fetchall()

    cursor.execute("""
        SELECT task_id, task_name, maximum_marks
        FROM tasks
        ORDER BY task_name
    """)

    task_records = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        'assign_task.html',
        students=student_records,
        tasks=task_records
    )


# Student Tasks Report
@app.route('/student_tasks')
def student_tasks():

    if 'user_id' not in session:
        return redirect('/login')

    connection = get_database_connection()
    cursor = connection.cursor(dictionary=True)

    query = """
        SELECT
            student_tasks.assignment_id AS student_task_id,
            student_tasks.student_id,
            students.first_name,
            students.last_name,
            student_tasks.task_id,
            tasks.task_name,
            student_tasks.assigned_date,
            student_tasks.submission_status,
            student_tasks.marks_obtained,
            tasks.maximum_marks,
            student_tasks.submission_date,
            student_tasks.remarks

        FROM student_tasks

        LEFT JOIN students
        ON student_tasks.student_id = students.student_id

        LEFT JOIN tasks
        ON student_tasks.task_id = tasks.task_id

        ORDER BY student_tasks.assignment_id DESC
    """

    cursor.execute(query)
    student_task_records = cursor.fetchall()

    print("STUDENT TASK DATA:", student_task_records)

    cursor.close()
    connection.close()

    return render_template(
        'student_tasks.html',
        student_tasks=student_task_records
    )


# Performance Report
@app.route('/performance_report')
def performance_report():

    if 'user_id' not in session:
        return redirect('/login')

    connection = get_database_connection()
    cursor = connection.cursor(dictionary=True)

    query = """
        SELECT
            students.student_id,
            students.first_name,
            students.last_name,
            students.course_name,

            COUNT(student_tasks.assignment_id) AS total_tasks,

            SUM(
                CASE
                    WHEN student_tasks.submission_status = 'Submitted'
                    THEN 1 ELSE 0
                END
            ) AS submitted_tasks,

            SUM(student_tasks.marks_obtained) AS total_marks,

            AVG(student_tasks.marks_obtained) AS average_marks

        FROM students

        LEFT JOIN student_tasks
        ON students.student_id = student_tasks.student_id

        GROUP BY
            students.student_id,
            students.first_name,
            students.last_name,
            students.course_name

        ORDER BY students.student_id DESC
    """

    cursor.execute(query)
    performance_records = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        'performance_report.html',
        performance_records=performance_records
    )


# Performance Record
@app.route('/performance_record')
def performance_record():

    if 'user_id' not in session:
        return redirect('/login')

    connection = get_database_connection()
    cursor = connection.cursor(dictionary=True)

    query = """
        SELECT
            students.student_id,
            students.first_name,
            students.last_name,
            students.course_name,

            COUNT(student_tasks.assignment_id) AS total_tasks,

            SUM(student_tasks.marks_obtained) AS total_marks,

            AVG(student_tasks.marks_obtained) AS average_marks

        FROM students

        LEFT JOIN student_tasks
        ON students.student_id = student_tasks.student_id

        GROUP BY
            students.student_id,
            students.first_name,
            students.last_name,
            students.course_name

        ORDER BY students.student_id DESC
    """

    cursor.execute(query)
    performance_records = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        'performance_record.html',
        performance_records=performance_records
    )


# Student Performance Page
@app.route('/student_perfomance')
def student_perfomance():

    if 'user_id' not in session:
        return redirect('/login')

    connection = get_database_connection()
    cursor = connection.cursor(dictionary=True)

    query = """
        SELECT
            students.student_id,
            students.first_name,
            students.last_name,
            students.course_name,

            COUNT(student_tasks.assignment_id) AS total_tasks,

            SUM(student_tasks.marks_obtained) AS total_marks,

            AVG(student_tasks.marks_obtained) AS average_marks

        FROM students

        LEFT JOIN student_tasks
        ON students.student_id = student_tasks.student_id

        GROUP BY
            students.student_id,
            students.first_name,
            students.last_name,
            students.course_name

        ORDER BY students.student_id DESC
    """

    cursor.execute(query)
    performance_records = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        'student_perfomance.html',
        performance_records=performance_records
    )


if __name__ == '__main__':
    app.run(debug=True)
