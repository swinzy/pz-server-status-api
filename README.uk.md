# API стану сервера | Server Status API

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.zh-CN.md">简体中文</a>
</p>

<p align="center">
  <img src="preview.png" alt="Server Status API" width="240">
</p>

<p align="center">
  <a href="https://steamcommunity.com/sharedfiles/filedetails/?id=3863465058"><img src="https://img.shields.io/badge/Steam_%D0%9C%D0%B0%D0%B9%D1%81%D1%82%D0%B5%D1%80%D0%BD%D1%8F-%D0%9F%D1%96%D0%B4%D0%BF%D0%B8%D1%81%D0%B0%D1%82%D0%B8%D1%81%D1%8F-2a475e?style=for-the-badge" alt="Майстерня Steam: підписатися"></a>
</p>

## Показуйте стан свого виділеного сервера на власному сайті, у боті чи іншій програмі.

Уцілілі, представляємо: **Server Status API**, мод для виділених серверів Project Zomboid. Він записує стан сервера у файли JSON, які може прочитати будь-яка програма: ігровий час, погоду, гравців, моди, налаштування та параметри пісочниці.

Мод не відкриває мережевий порт, бо гра не дає модам такої можливості. Він експортує все, що може, крім непублічних налаштувань сервера, як-от паролів: що показувати, вирішує ваша програма, і змінити це можна без перезапуску сервера.

## Що тут є

| Частина | Що робить | Мод у Майстерні |
|---|---|---|
| Мод | Записує файли JSON на ігровому сервері | ✅ |
| [HTTP API](api/README.md) (англійською) | Читає файли й віддає через HTTP вибрані вами поля | ❌ |
| [Сайт](api/README.md#website) (англійською) | Показує те, що віддає API: англійською, китайською та українською | ❌ |
| [Бот для Discord](examples/README.md) (англійською) | Приклад, що показує стан сервера в каналі | ❌ |

Підписка в Майстерні дає лише мод. Решту візьміть із цього репозиторію та запустіть самостійно, окремо від гри.

> [!NOTE]
> API та сайт у цьому репозиторії — це наше власне рішення. Мод від них не залежить, і ви цілком можете створити власну систему за їхнім зразком.

<table align="center">
  <tr>
    <td><img src="docs/images/website-day-uk.png" alt="Сайт удень" width="400"></td>
    <td><img src="docs/images/website-rainy-night-uk.png" alt="Сайт дощової ночі" width="400"></td>
  </tr>
  <tr>
    <td colspan="2" align="center">Приклад сайту, не є частиною мода</td>
  </tr>
</table>

## Файли

Файли лежать у теці даних сервера, типово `Zomboid/mod_storage/serverstatusapi/`:

- `status.json`: час, погода й гравці, кожні 5 секунд
- `server.json`: моди, налаштування та параметри пісочниці, кожні 60 секунд

Скорочений `status.json`:

```json
{
  "begin": 1798263540030,
  "formatVersion": 1,
  "intervalSeconds": 5,
  "data": {
    "players": {
      "count": 1,
      "max": 32,
      "list": [
        { "username": "survivor", "role": "user", "x": 10000.5, "y": 10000.5, "z": 0, "zombieKills": 12 }
      ]
    },
    "time": { "year": 1993, "month": 7, "day": 9, "hour": 9, "minute": 9, "speed": 0.25 },
    "weather": { "season": "Early Summer", "temperature": 18.114, "raining": false }
  },
  "end": 1798263540030
}
```

[Формат файлів](docs/format.md) (англійською) описує кожне поле, а також як безпечно читати файли і як зрозуміти, що сервер офлайн.

> [!WARNING]
> Не викладайте ці файли в інтернет як є: у них є координати кожного гравця.

## Встановлення

- Для Build 42 (42.23.0 або новіша), виділені сервери.
- Додайте `ServerStatusAPI` до параметра сервера `Mods`, а `3863465058` — до `WorkshopItems`.
- Гравцям мод теж потрібен: гра не пускає на сервер тих, у кого немає всіх його модів. У гравців він нічого не робить.

## Налаштування

Параметри пісочниці на сторінці «Server Status API» діють без перезапуску. Українського перекладу в самій грі поки немає, тож вони показані англійською:

- **Status update interval** і **Server info update interval**: як часто записувати кожен файл.
- **Setting overrides**: які налаштування додати до `server.json` або прибрати з нього, наприклад `WebhookAddress=exclude;Seed=exclude`. Типово мод експортує всі параметри пісочниці, зокрема й інших модів, і ті налаштування сервера, які гра вважає публічними, крім `WebhookAddress`. [Докладніше](docs/format.md#which-settings-are-exported) (англійською)

## Розробка

```bash
luajit tests/json.lua
luajit tests/overrides.lua
python3 tests/test_api.py
python3 tests/test_bot.py
```

Ліцензія: [MIT](LICENSE), крім логотипа, плаката та іконки мода: [LICENSE-ARTWORK.md](LICENSE-ARTWORK.md).

Сайт використовує відкритий шрифт [Overpass](https://github.com/RedHatOfficial/Overpass), створений Delve Withrington і Thomas Jockin для Red Hat, за ліцензією [SIL Open Font License 1.1](web/fonts/LICENSE.md). Дякуємо!

---

- [Майстерня Steam](https://steamcommunity.com/sharedfiles/filedetails/?id=3863465058)
- ID у Майстерні: `3863465058`
- ID мода: `ServerStatusAPI`
