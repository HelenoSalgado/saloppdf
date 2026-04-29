import sqlite3

class DatabaseManager:
    def __init__(self, db_path):
        self.db_path = db_path
        self.conn = None
        self.cursor = None

    def connect(self):
        self.conn = sqlite3.connect(self.db_path)
        self.cursor = self.conn.cursor()

    def disconnect(self):
        if self.conn:
            self.conn.close()

    def get_tables(self):
        self.cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        return [row[0] for row in self.cursor.fetchall()]

    def fetch_dictionary_data(self):
        """Busca dados de tabelas no formato topics + content"""
        try:
            query = "SELECT t.subject, CAST(c.data AS BLOB) FROM topics t JOIN content c ON t.id = c.topic_id"
            self.cursor.execute(query)
            return self.cursor.fetchall()
        except:
            return []

    def fetch_commentary_data(self):
        """Busca dados da tabela content com rowid"""
        try:
            # Em alguns comentários, 'subject' ou similar pode não existir, usamos rowid
            query = "SELECT rowid, CAST(data AS BLOB) FROM content"
            self.cursor.execute(query)
            return self.cursor.fetchall()
        except:
            return []
