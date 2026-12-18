import json
import time
import boto3
import mysql.connector

REGION = "us-east-1"
SECRET_NAME = "aurora-lab/db-credentials"
DB_NAME = "shopdb"

WRITER_ENDPOINT = "aurora-lab-cluster.cluster-czrure9mt0dt.us-east-1.rds.amazonaws.com"
READER_ENDPOINT = "aurora-lab-cluster.cluster-ro-czrure9mt0dt.us-east-1.rds.amazonaws.com"


def get_db_credentials():
    client = boto3.client("secretsmanager", region_name=REGION)
    response = client.get_secret_value(SecretId=SECRET_NAME)
    return json.loads(response["SecretString"])


def get_connection(host, creds):
    return mysql.connector.connect(
        host=host,
        user=creds["username"],
        password=creds["password"],
        database=DB_NAME,
        connection_timeout=5,
    )


def main():
    creds = get_db_credentials()
    print("[OK] Đã lấy credentials từ Secrets Manager.")

    writer_conn = get_connection(WRITER_ENDPOINT, creds)
    w_cur = writer_conn.cursor()

    w_cur.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INT AUTO_INCREMENT PRIMARY KEY,
            product VARCHAR(100),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    w_cur.execute("SELECT @@hostname, @@innodb_read_only")
    w_host, w_ro = w_cur.fetchone()

    product_name = f"Laptop-{int(time.time())}"
    w_cur.execute("INSERT INTO orders (product) VALUES (%s)", (product_name,))
    writer_conn.commit()
    print(f"[WRITE] Node: {w_host} | read_only={w_ro} | Đã INSERT: {product_name}")

    w_cur.close()
    writer_conn.close()

    time.sleep(0.5)

    reader_conn = get_connection(READER_ENDPOINT, creds)
    r_cur = reader_conn.cursor()

    r_cur.execute("SELECT @@hostname, @@innodb_read_only")
    r_host, r_ro = r_cur.fetchone()

    r_cur.execute("SELECT id, product, created_at FROM orders ORDER BY id DESC LIMIT 3")
    rows = r_cur.fetchall()
    print(f"[READ ] Node: {r_host} | read_only={r_ro}")
    print("  -> 3 bản ghi mới nhất:", rows)

    r_cur.close()
    reader_conn.close()


if __name__ == "__main__":
    main()