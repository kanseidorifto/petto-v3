import psycopg2
import os

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_NAME = os.getenv("DB_NAME", "pettoDB")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASS = os.getenv("DB_PASS", "password")
DB_PORT = os.getenv("DB_PORT", "5432")

try:
    conn = psycopg2.connect(
        host=DB_HOST,
        database=DB_NAME,
        user=DB_USER,
        password=DB_PASS,
        port=DB_PORT
    )
    cursor = conn.cursor()
    
    # Reset all reviewed logs to be available for retraining
    query = 'UPDATE "RecognitionLogs" SET "IsUsedForRetraining" = FALSE WHERE "IsReviewed" = TRUE'
    cursor.execute(query)
    rows_affected = cursor.rowcount
    conn.commit()
    conn.close()
    print(f"Reset {rows_affected} logs to IsUsedForRetraining = FALSE.")
except Exception as e:
    print(f"Error: {e}")
