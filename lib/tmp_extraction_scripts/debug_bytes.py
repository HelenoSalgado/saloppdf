import sqlite3
import zlib
import binascii

conn = sqlite3.connect("data/Dicionário Bíblico de A-Z.dct.twm")
cursor = conn.cursor()
cursor.execute("SELECT data FROM content WHERE topic_id = 1")
data = cursor.fetchone()[0]
decomp = zlib.decompress(data)

print("--- HEX ---")
print(binascii.hexlify(decomp).decode())
print("\n--- TEXTO (CP1252) ---")
print(decomp.decode('cp1252', errors='ignore'))
print("\n--- TEXTO (UTF-16) ---")
try:
    print(decomp.decode('utf-16', errors='ignore'))
except:
    print("Falha UTF-16")
