import mysql.connector
import streamlit as st

try:
    MYSQL_HOST = st.secrets["MYSQL_HOST"]
    MYSQL_PORT = st.secrets["MYSQL_PORT"]
    MYSQL_USER = st.secrets["MYSQL_USER"]
    MYSQL_PASSWORD = st.secrets["MYSQL_PASSWORD"]
    MYSQL_DATABASE = st.secrets["MYSQL_DATABASE"]
except Exception:
    from config import MYSQL_HOST, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DATABASE
    MYSQL_PORT = 3306

def save_pipeline_run(disease_str, cohort_size, mean_biomarker, std_dev, outlier_count):
    try:
        conn = mysql.connector.connect(
            host=MYSQL_HOST,
            port=MYSQL_PORT,
            user=MYSQL_USER,
            password=MYSQL_PASSWORD,
            database=MYSQL_DATABASE,
            connection_timeout=3
        )
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS clinical_pipeline_vault (
                id INT AUTO_INCREMENT PRIMARY KEY,
                disease VARCHAR(255),
                cohort_size INT,
                mean_biomarker FLOAT,
                std_dev FLOAT,
                outlier_count INT,
                logged_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        insert_query = """
            INSERT INTO clinical_pipeline_vault
            (disease, cohort_size, mean_biomarker, std_dev, outlier_count)
            VALUES (%s, %s, %s, %s, %s)
        """
        values = (disease_str, cohort_size, mean_biomarker, std_dev, outlier_count)
        cursor.execute(insert_query, values)
        conn.commit()
        cursor.close()
        return True
    except Exception as e:
        st.error(f"Database Error: {e}")
        return False