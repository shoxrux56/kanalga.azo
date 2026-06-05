import sqlite3

DB_FILE = "bot_data.db"

class Database:
    def __init__(self):
        self.conn = sqlite3.connect(DB_FILE, check_same_thread=False)
        self._create_tables()

    def _create_tables(self):
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS games (
                chat_id     INTEGER PRIMARY KEY,
                started_by  INTEGER NOT NULL,
                message_id  INTEGER,
                started_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS participants (
                chat_id   INTEGER,
                user_id   INTEGER,
                username  TEXT,
                full_name TEXT,
                score     INTEGER DEFAULT 0,
                PRIMARY KEY (chat_id, user_id)
            );
        """)
        self.conn.commit()

    def start_game(self, chat_id, admin_id):
        self.conn.execute(
            "INSERT OR REPLACE INTO games (chat_id, started_by) VALUES (?, ?)",
            (chat_id, admin_id)
        )
        self.conn.commit()

    def save_game_message(self, chat_id, message_id):
        self.conn.execute(
            "UPDATE games SET message_id = ? WHERE chat_id = ?",
            (message_id, chat_id)
        )
        self.conn.commit()

    def get_game_message(self, chat_id):
        row = self.conn.execute(
            "SELECT message_id FROM games WHERE chat_id = ?", (chat_id,)
        ).fetchone()
        return row[0] if row else None

    def get_game(self, chat_id):
        return self.conn.execute(
            "SELECT * FROM games WHERE chat_id = ?", (chat_id,)
        ).fetchone()

    def end_game(self, chat_id):
        self.conn.execute("DELETE FROM games WHERE chat_id = ?", (chat_id,))
        self.conn.execute("DELETE FROM participants WHERE chat_id = ?", (chat_id,))
        self.conn.commit()

    def add_participant(self, chat_id, user_id, username, full_name):
        self.conn.execute(
            "INSERT OR IGNORE INTO participants (chat_id, user_id, username, full_name) VALUES (?, ?, ?, ?)",
            (chat_id, user_id, username, full_name)
        )
        self.conn.commit()

    def is_participant(self, chat_id, user_id):
        return self.conn.execute(
            "SELECT 1 FROM participants WHERE chat_id = ? AND user_id = ?",
            (chat_id, user_id)
        ).fetchone() is not None

    def get_participants(self, chat_id):
        return self.conn.execute(
            "SELECT user_id, username, full_name FROM participants WHERE chat_id = ? ORDER BY rowid",
            (chat_id,)
        ).fetchall()

    def increment_score(self, chat_id, user_id):
        self.conn.execute(
            "UPDATE participants SET score = score + 1 WHERE chat_id = ? AND user_id = ?",
            (chat_id, user_id)
        )
        self.conn.commit()

    def get_top(self, chat_id, limit=20):
        return self.conn.execute(
            """SELECT user_id, username, full_name, score
               FROM participants WHERE chat_id = ? AND score > 0
               ORDER BY score DESC LIMIT ?""",
            (chat_id, limit)
        ).fetchall()
