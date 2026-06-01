import sqlite3
import os

db_path = r"F:\Desktop\Attendance SRM\software\database\eldrion.db"
if os.path.exists(db_path):
    print("Found eldrion.db!")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = cursor.fetchall()
    print("Tables:", [t[0] for t in tables])
    
    for t in [t[0] for t in tables]:
        cursor.execute(f"SELECT COUNT(*) FROM [{t}]")
        count = cursor.fetchone()[0]
        print(f"Table {t}: {count} rows")
        if count > 0:
            cursor.execute(f"SELECT * FROM [{t}] LIMIT 3")
            rows = cursor.fetchall()
            print("  Sample:")
            for r in rows:
                print("    ", r)
    conn.close()
else:
    print("eldrion.db not found at:", db_path)
    # List directory contents of F:\Desktop\Attendance SRM\software
    software_path = r"F:\Desktop\Attendance SRM\software"
    if os.path.exists(software_path):
        print("Listing software directory:")
        for root, dirs, files in os.walk(software_path):
            # print relative paths of files
            for file in files:
                if file.endswith('.db') or file.endswith('.sqlite'):
                    print("Found DB file:", os.path.join(root, file))
