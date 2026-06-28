"""
Общие настройки для сборщика и экспортёра.
"""

# Целевой язык
LANG = "ru_ru"

# Если ALL_KEYS = True, TARGET_KEYS игнорируется и собираются все ключи
ALL_KEYS = False
TARGET_KEYS = [
    "block.minecraft.dirt",
    "item.minecraft.diamond",
    "entity.minecraft.cow",
    "block.minecraft.redstone_lamp",
    "tile.redstoneLight.name",
    "tile.dirt.name",
    "item.diamond.name",
    "entity.Cow.name"
]

# База данных SQLite
DB_FILE = "translations_history.db"

# Выходной сводный CSV
SUMMARY_CSV = "translations_summary.csv"

# Папка для кэша загрузок
CACHE_DIR = "cache"

# Типы версий для обработки (None = все)
ALLOWED_VERSION_TYPES = {"release", "snapshot"}

# Пауза между запросами, чтобы не нагружать сервера Mojang
REQUEST_DELAY = 0.3