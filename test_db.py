import mysql.connector
import sys

def test_connection(password):
    config = {
        'host': 'localhost',
        'user': 'root',
        'password': password,
        'database': 'fra',
        'auth_plugin': 'mysql_native_password'
    }
    try:
        conn = mysql.connector.connect(**config)
        print(f"Success with password: {password}")
        conn.close()
        return True
    except mysql.connector.Error as err:
        print(f"Failed with password: {password}. Error: {err}")
        return False

passwords = ['Yash@SQl', 'Darshan@072006']
success = False

for pwd in passwords:
    if test_connection(pwd):
        success = True
        break

if not success:
    print("Both passwords failed.")
    sys.exit(1)
