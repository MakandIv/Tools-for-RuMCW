"""
Сборщик истории переводов Minecraft в SQLite.
Поддерживает JSON (.json) и старый формат (.lang).
Повторный запуск безопасен.
"""

import requests, json, os, sqlite3, sys, time
from zipfile import ZipFile
from io import BytesIO
from pathlib import Path
import config

Path(config.CACHE_DIR, "jars").mkdir(parents=True, exist_ok=True)
Path(config.CACHE_DIR, "assets").mkdir(parents=True, exist_ok=True)

def cached_get(url, cache_path, binary=False):
    full_path = Path(config.CACHE_DIR) / cache_path
    if full_path.exists():
        print(f"  (из кэша {cache_path})", end="")
        return full_path.read_bytes() if binary else full_path.read_text(encoding="utf-8")
    time.sleep(config.REQUEST_DELAY)
    resp = requests.get(url, timeout=30)
    resp.raise_for_status()
    content = resp.content if binary else resp.text
    if binary:
        full_path.write_bytes(content)
    else:
        content = resp.content.decode("utf-8")
        full_path.write_text(content, encoding="utf-8")
    return content

def fetch_json(url, cache_name):
    text = cached_get(url, cache_name, binary=False)
    return json.loads(text)

def parse_lang(text: str) -> dict:
    """Парсит содержимое .lang файла в словарь."""
    result = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" in line:
            key, value = line.split("=", 1)
            result[key] = value
    return result

def get_en_us(jar_file):
    """Извлекает en_us из JAR: сначала пробует JSON, затем .lang."""
    # Проверяем JSON
    if "assets/minecraft/lang/en_us.json" in jar_file.namelist():
        with jar_file.open("assets/minecraft/lang/en_us.json", "r") as f:
            return json.load(f)
    # Проверяем .lang варианты
    for candidate in ["assets/minecraft/lang/en_US.lang", "assets/minecraft/lang/en_us.lang", "lang/en_US.lang"]:
        if candidate in jar_file.namelist():
            with jar_file.open(candidate, "r") as f:
                raw = f.read().decode("utf-8")
                return parse_lang(raw)
    return None

def get_lang_data(jar_file, asset_index_objects, lang_code):
    """
    Возвращает словарь локализации.
    Сначала пробует через ресурсный сервер (если есть asset_index_objects),
    потом ищет файлы локализации в JAR.
    """
    lang_path_json = f"minecraft/lang/{lang_code}.json"
    # Если есть индекс ресурсов и файл там присутствует
    if asset_index_objects and lang_path_json in asset_index_objects:
        lang_hash = asset_index_objects[lang_path_json]["hash"]
        lang_cache = f"assets/{lang_code}_{lang_hash}.json"
        return fetch_json(
            f"https://resources.download.minecraft.net/{lang_hash[:2]}/{lang_hash}",
            lang_cache
        )
    else:
        lang_path_json = f"minecraft/lang/{lang_code}.lang"
        if asset_index_objects and lang_path_json in asset_index_objects:
            lang_hash = asset_index_objects[lang_path_json]["hash"]
            lang_cache = f"assets/{lang_code}_{lang_hash}.lang"
            content = cached_get(
                f"https://resources.download.minecraft.net/{lang_hash[:2]}/{lang_hash}",
                lang_cache,
                binary=False
            )
            return parse_lang(content)
        else:
            lang_code_split = lang_code.split("_")
            lang_path_json = f"minecraft/lang/{lang_code_split[0]}_{lang_code_split[1].upper()}.lang"
            if asset_index_objects and lang_path_json in asset_index_objects:
                lang_hash = asset_index_objects[lang_path_json]["hash"]
                lang_cache = f"assets/{lang_code}_{lang_hash}.lang"
                content = cached_get(
                    f"https://resources.download.minecraft.net/{lang_hash[:2]}/{lang_hash}",
                    lang_cache,
                    binary=False
                )
                return parse_lang(content)

    # # Иначе ищем в JAR (для старых версий)
    # # Возможные имена файла локализации
    # candidates = [
    #     f"assets/minecraft/lang/{lang_code}.lang",
    #     f"assets/minecraft/lang/{lang_code[:2].lower()}_{lang_code[3:].upper()}.lang",
    # ]
    # for cand in candidates:
    #     if cand in jar_file.namelist():
    #         with jar_file.open(cand, "r") as f:
    #             if cand.endswith(".json"):
    #                 return json.load(f)
    #             else:
    #                 return parse_lang(f.read().decode("utf-8"))
    # ничего не нашли
    return {}

def main():
    print("Получение манифеста версий…")
    manifest = fetch_json(
        "https://piston-meta.mojang.com/mc/game/version_manifest.json",
        "version_manifest.json"
    )

    con = sqlite3.connect(config.DB_FILE)
    cur = con.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS translations (
            key TEXT,
            version TEXT,
            en_text TEXT,
            lang_text TEXT,
            release_time TEXT,
            UNIQUE(key, version)
        )
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_key ON translations(key)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_key_time ON translations(key, release_time)")

    cur.execute("""
        CREATE TABLE IF NOT EXISTS processed_versions (
            version TEXT UNIQUE
        )
    """)

    insert_sql = "INSERT OR IGNORE INTO translations VALUES (?, ?, ?, ?, ?)"
    total_inserted = 0
    skipped_versions = 0

    for entry in manifest["versions"]:
        vid = entry["id"]
        vtype = entry["type"]
        if config.ALLOWED_VERSION_TYPES and vtype not in config.ALLOWED_VERSION_TYPES:
            continue

        release_time_str = entry.get("releaseTime", "")
        print(f"\nОбработка {vid} [{vtype}]", flush=True)

        # Быстрая проверка для ALL_KEYS по таблице processed_versions
        if config.ALL_KEYS:
            cur.execute("SELECT 1 FROM processed_versions WHERE version = ?", (vid,))
            if cur.fetchone():
                print(f"  уже полностью обработано → пропущено")
                skipped_versions += 1
                continue

        try:
            ver_json = fetch_json(entry["url"], f"assets/version_{vid}.json")

            if "downloads" not in ver_json or "client" not in ver_json["downloads"]:
                print("  нет клиента → пропущено")
                continue

            client_url = ver_json["downloads"]["client"]["url"]
            jar_cache = f"jars/{vid}.jar"
            jar_bytes = cached_get(client_url, jar_cache, binary=True)

            with ZipFile(BytesIO(jar_bytes), "r") as jar_file:
                en_us = get_en_us(jar_file)
                if en_us is None:
                    print("  не найден en_us ни в json, ни в lang → пропущено")
                    continue

                # Получаем индекс ресурсов, если есть
                asset_index_objects = None
                if "assetIndex" in ver_json:
                    asset_index = fetch_json(ver_json["assetIndex"]["url"],
                                             f"assets/asset_index_{vid}.json")
                    asset_index_objects = asset_index.get("objects", {})

                lang_data = get_lang_data(jar_file, asset_index_objects, config.LANG) or {}

            # Отбор ключей, которые реально есть в en_us
            if config.ALL_KEYS:
                keys_to_collect = set(en_us.keys())
            else:
                keys_to_collect = set(config.TARGET_KEYS) & set(en_us.keys())

            # Проверка: все ли ключи из keys_to_collect уже записаны в базе для этой версии
            if keys_to_collect:
                placeholders = ','.join('?' * len(keys_to_collect))
                cur.execute(f"""
                    SELECT COUNT(DISTINCT key) FROM translations
                    WHERE version = ? AND key IN ({placeholders})
                """, [vid] + list(keys_to_collect))
                existing = cur.fetchone()[0]
                if existing == len(keys_to_collect):
                    print(f"  все нужные ключи (с учётом отсутствующих в en_us) уже есть → пропущено")
                    if config.ALL_KEYS:
                        cur.execute("INSERT OR IGNORE INTO processed_versions VALUES (?)", (vid,))
                    skipped_versions += 1
                    continue
            else:
                # Нет ни одного ключа для сбора
                print("  нет ключей для сбора → пропущено")
                skipped_versions += 1
                continue

            # Собираем данные
            batch = []
            for key in keys_to_collect:
                en_text = en_us[key]
                lang_text = lang_data.get(key, "")
                batch.append((key, vid, en_text, lang_text, release_time_str))

            if batch:
                cur.executemany(insert_sql, batch)
                con.commit()
            total_inserted += len(batch)

            if config.ALL_KEYS:
                cur.execute("INSERT OR IGNORE INTO processed_versions VALUES (?)", (vid,))

            print(f"  OK, добавлено {len(batch)} строк (всего новых {total_inserted})")

        except Exception as e:
            print(f"  ОШИБКА: {e}")

    con.close()
    print(f"\nСбор завершён. Новых строк: {total_inserted}. Пропущено версий: {skipped_versions}")

if __name__ == "__main__":
    main()