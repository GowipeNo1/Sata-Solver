import sqlite3
import os

db_path = r"F:\Desktop\Attendance SRM\scheduler\api\sata_solver.db"
if os.path.exists(db_path):
    print("Found sata_solver.db!")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = cursor.fetchall()
    print("Tables:", [t[0] for t in tables])
    
    for t in [t[0] for t in tables]:
        cursor.execute(f"SELECT COUNT(*) FROM {t}")
        count = cursor.fetchone()[0]
        print(f"Table {t}: {count} rows")
        if count > 0:
            cursor.execute(f"SELECT * FROM {t} LIMIT 5")
            rows = cursor.fetchall()
            print("  Sample:")
            for r in rows:
                print("    ", r)
    conn.close()
else:
    print("sata_solver.db not found")
