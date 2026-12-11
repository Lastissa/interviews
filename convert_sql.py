# Covert SQL dump file to actual database - SQLITE for noe
import re
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

BINCOM_TEST_SQL = BASE_DIR / 'bincom_test.sql'
FINAL_DB = BASE_DIR / 'bincom_test.db'

# Read the test sql file dummp
sql = BINCOM_TEST_SQL.read_text(encoding='utf-8')

# Remove MySQL-specific executable comments
sql = re.sub(r"/\*!.*?\*/", "", sql, flags=re.S)

# Remove MySQL session settings
sql = re.sub(r"^\s*SET\s+.*?;\s*$","",sql,flags=re.I | re.M)

# Remove MySQL storage-engine and table options
sql = re.sub(r"\)\s*ENGINE\s*=\s*\w+[^;]*;",");", sql,flags=re.I)

# Remove AUTO_INCREMENT declarations
sql = re.sub(r"\bAUTO_INCREMENT\b(?:\s*=\s*\d+)?","",sql,flags=re.I)

# Convert MySQL integer declarations to SQLite INTEGER
sql = re.sub(r"\bint\s*\(\s*\d+\s*\)","INTEGER",sql,flags=re.I)

# Create and populate the SQLite database
with sqlite3.connect(FINAL_DB) as connection:
    connection.executescript(sql)
    print("\nDatabase created.")

