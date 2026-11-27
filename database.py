import sqlite3
from datetime import datetime

DATABASE_NAME = "emulsao_smart.db"

def get_connection():
    conn = sqlite3.connect(DATABASE_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    
    # Tabela para Configurações de Tanques
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS tanks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        capacity REAL NOT NULL,
        height REAL NOT NULL -- Altura em Centímetros (cm)
    )
    ''')

    # Tabela para as Leituras dos Sensores (Relacionada com Tanques)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS sensor_readings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
        tank_id INTEGER,
        ph REAL,
        oil_concentration REAL,
        level_percent REAL,
        FOREIGN KEY (tank_id) REFERENCES tanks(id) ON DELETE CASCADE
    )
    ''')
    
    # Tabela para Configurações Gerais
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS settings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        sender_email TEXT,
        receiver_email TEXT,
        report_time TEXT
    )
    ''')
    
    conn.commit()
    conn.close()
    print("Base de dados SQLite inicializada com sucesso!")

def get_tanks():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM tanks')
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def save_tank(name, capacity, height, tank_id=None):
    conn = get_connection()
    cursor = conn.cursor()
    if tank_id:
        cursor.execute('''
        UPDATE tanks SET name=?, capacity=?, height=? WHERE id=?
        ''', (name, capacity, height, tank_id))
    else:
        cursor.execute('''
        INSERT INTO tanks (name, capacity, height) VALUES (?, ?, ?)
        ''', (name, capacity, height))
    conn.commit()
    conn.close()

def delete_tank(tank_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM tanks WHERE id=?', (tank_id,))
    conn.commit()
    conn.close()

def save_reading(tank_id, ph, oil, level_percent, conductivity, turbidity):
    conn = get_connection()
    cursor = conn.cursor()
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    cursor.execute('''
    INSERT INTO sensor_readings (timestamp, tank_id, ph, oil_concentration, level_percent, conductivity, turbidity)
    VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (now, tank_id, ph, oil, level_percent, conductivity, turbidity))
    conn.commit()
    conn.close()

def get_history(tank_id, limit=20):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
    SELECT timestamp, ph, oil_concentration, level_percent, conductivity, turbidity 
    FROM sensor_readings 
    WHERE tank_id = ? 
    ORDER BY timestamp DESC 
    LIMIT ?
    ''', (tank_id, limit))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in reversed(rows)]

def get_weekly_summary(tank_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
    SELECT 
        DATE(timestamp) as date, 
        MAX(ph) as max_ph, 
        AVG(level_percent) as avg_level, 
        MAX(oil_concentration) as max_oil
    FROM sensor_readings 
    WHERE tank_id = ?
    GROUP BY DATE(timestamp)
    ORDER BY date DESC
    LIMIT 7
    ''', (tank_id,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

if __name__ == "__main__":
    init_db()
