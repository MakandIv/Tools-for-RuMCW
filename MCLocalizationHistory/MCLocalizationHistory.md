## Русский

**MC Localization History** позволяет сгенерировать таблицу данных по изменениям локализации игры.

Для указания языка и ключей перевода, а также настройки таблицы отредактируйте файл `config.py`:
| Переменная | Описание |
| - | - |
| `LANG` | Код локализации в игре. Доступные коды можно узнать на Minecraft Wiki в статье "[Язык](https://minecraft.wiki/w/Language#Languages)" |
| `ALL_KEYS` | Включает все существующие ключи перевода |
| `TARGET_KEYS` | Список ключей перевода |
| `DB_FILE` | Наименование базы данных SQLite, куда будут собираться данные по всем версиям и указанным ключам |
| `SUMMARY_CSV` | CSV-файл, куда будет собираться итоговый результат изменений |
| `CACHE_DIR` | Наименование папки, куда будут складываться JAR-ники и файлы локализации. Используются в качестве кэша |
| `ALLOWED_VERSION_TYPES` | Разрешённые типы версий |
| `REQUEST_DELAY` | Пауза перед запросами на сервера Mojang, чтобы не создавать чрезмерного количества запросов в секунду |

Разделён на две части:
* Файл KeysCollector.py собирает данные по всем версиям в базу данных. На данный момент работает с версиями от 1.0 до последнего снапшота. **Внимание: все JAR-файлы, файлы локализации, и база данных выгружаются в файловую систему, и могут заполнить память. При запуске нужно иметь запас в 15 ГБ.**
* Файл CSVGenerate.py собирает CSV-таблицу из сформированной базы данных. Выводит версии, с какой по какую было то или иное значение ключа перевода.

## English

**MC Localization History** allows you to generate a table of game localization data.

To specify the language and translation keys, as well as to configure the table, edit the `config.py` file:
| Variable | Description |
| - | - |
| `LANG` | The game's localization code. Available codes can be found in the "[Language](https://minecraft.wiki/w/Language#Languages)" article on the Minecraft Wiki |
| `ALL_KEYS` | Includes all existing translation keys |
| `TARGET_KEYS` | List of translation keys |
| `DB_FILE` | Name of the SQLite database where data for all versions and the specified keys will be collected |
| `SUMMARY_CSV` | CSV file where the final result of changes will be collected |
| `CACHE_DIR` | Name of the folder where JARs and localization files will be stored. Used as a cache |
| `ALLOWED_VERSION_TYPES` | Allowed version types |
| `REQUEST_DELAY` | Pause before requests to Mojang servers to avoid generating excessive requests per second |

Divided into two parts:
* The KeysCollector.py file collects data for all versions into a database. Currently, it works with versions from 1.0 to the latest snapshot. **Note: All JAR files, localization files, and the database are dumped to the file system and may fill up memory. A 15 GB buffer is required when running.**
* The CSVGenerate.py file generates a CSV table from the generated database. It displays the versions from which each translation key value was present.