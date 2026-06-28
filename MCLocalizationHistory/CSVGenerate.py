"""
Экспортёр сводного CSV из базы переводов.
Запускать после collector.py (или независимо).
"""

import csv, sqlite3
import config

def main():
    con = sqlite3.connect(config.DB_FILE)
    cur = con.cursor()

    # Проверяем, есть ли данные
    cur.execute("SELECT COUNT(*) FROM translations")
    count = cur.fetchone()[0]
    if count == 0:
        print("База пуста. Сначала запустите collector.py")
        return

    print(f"В базе {count} записей. Формирую сводку в {config.SUMMARY_CSV} …")

    cur.execute("""
        SELECT key, version, en_text, lang_text, release_time
        FROM translations
        ORDER BY key, release_time
    """)

    with open(config.SUMMARY_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Key", "en_text", "lang_text", "Version_from", "Version_to"])

        current_key = None
        block = None

        for row in cur:
            key, ver, en, lang, rtime = row
            if key != current_key:
                if block:
                    writer.writerow(block)
                current_key = key
                block = (key, en, lang, ver, ver)
            else:
                if en == block[1] and lang == block[2]:
                    block = (key, en, lang, block[3], ver)
                else:
                    writer.writerow(block)
                    block = (key, en, lang, ver, ver)
        if block:
            writer.writerow(block)

    con.close()
    print("Готово.")

if __name__ == "__main__":
    main()