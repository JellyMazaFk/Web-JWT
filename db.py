import sqlite3
from flask import g
import os

# Определяем путь к базе данных
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INSTANCE_DIR = os.path.join(BASE_DIR, 'instance')
os.makedirs(INSTANCE_DIR, exist_ok=True)

DB = os.path.join(INSTANCE_DIR, 'nexus.db')

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB)
        g.db.row_factory = sqlite3.Row
    return g.db

def close_db(e=None):
    db = g.pop("db", None)
    if db:
        db.close()

def init_db():
    """Initialize the database with tables and sample data"""
    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row
    
    db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id       INTEGER PRIMARY KEY,
            email    TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            name     TEXT NOT NULL,
            role     TEXT NOT NULL DEFAULT 'user',
            avatar   TEXT NOT NULL DEFAULT 'default',
            joined   TEXT NOT NULL DEFAULT CURRENT_DATE
        );

        CREATE TABLE IF NOT EXISTS articles (
            id       INTEGER PRIMARY KEY,
            title    TEXT NOT NULL,
            tag      TEXT NOT NULL,
            category TEXT NOT NULL,
            author   TEXT NOT NULL,
            date     TEXT NOT NULL,
            summary  TEXT NOT NULL,
            content  TEXT NOT NULL
        );

        INSERT OR IGNORE INTO users (email, password, name, role, avatar, joined) VALUES
            ('admin@ladybug.io', 'admin1234', 'Ladybug Admin', 'admin', 'admin', date('now')),
            ('user@nexus.io',   'user1234', 'Alex Petrov',    'user',   'AP', date('now')),
            ('editor@nexus.io', 'edit5678', 'Maria Sokolova', 'editor', 'MS', date('now'));

        INSERT OR IGNORE INTO articles (title, tag, category, author, date, summary, content) VALUES
            ('Global Markets React to Policy Shifts', 'Markets', 'Finance', 'Maria Sokolova', 
             datetime('now', '-2 days'),
             'Major indices show mixed results as central banks signal diverging monetary strategies.',
             'Financial markets experienced significant volatility this week.'),
             
            ('Breakthrough in Quantum Error Correction', 'Science', 'Technology', 'Nexus Staff',
             datetime('now', '-3 days'),
             'Researchers achieve record fidelity rates.',
             'A team of researchers has announced a major milestone in quantum computing.'),
             
            ('Urban Infrastructure Investment Trends', 'Policy', 'Policy', 'Nexus Staff',
             datetime('now', '-4 days'),
             'Cities worldwide accelerate smart infrastructure projects.',
             'Municipal governments across Europe are ramping up investments.');
    """)
    db.commit()
    db.close()
    print(f"✅ Database initialized at: {DB}")