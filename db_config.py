import mysql.connector

# function for database connection
def get_database_connection():
    #database connection details
    connection = mysql.connector.connect(
        host = "gateway01.ap-southeast-1.prod.aws.tidbcloud.com",
        user = "44Jck9JjGusLm3r.root",
        password = "R9QDaX7zdclhaO6Q",
        database = "student_task_manager",
        port=4000

    )
    return connection