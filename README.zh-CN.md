# 服务器状态 API | Server Status API

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.uk.md">Українська</a>
</p>

<p align="center">
  <img src="preview.png" alt="Server Status API" width="240">
</p>

<p align="center">
  <a href="https://steamcommunity.com/sharedfiles/filedetails/?id=3863465058"><img src="https://img.shields.io/badge/Steam_%E5%88%9B%E6%84%8F%E5%B7%A5%E5%9D%8A-%E8%AE%A2%E9%98%85-2a475e?style=for-the-badge" alt="Steam 创意工坊: 订阅"></a>
</p>

## 把专用服务器的状态，显示在您自己的网站、机器人或其他程序里。

各位幸存者，隆重推出：**Server Status API**，一个用于《僵尸毁灭工程》专用服务器的模组。它把服务器的状态写成 JSON 文件，任何程序都能读取：游戏内时间、天气、玩家、模组、设置和沙盒选项。

模组不会开放网络端口，因为游戏没有给模组提供这种能力。除了密码等不公开的服务器设置，它会导出能导出的一切：展示什么由您的程序决定，想改也不用重启服务器。

## 包含的内容

| 部分 | 作用 | 工坊模组 |
|---|---|---|
| 模组 | 在游戏服务器上写出 JSON 文件 | ✅ |
| [HTTP API](api/README.md)（英文） | 读取文件，通过 HTTP 提供您选择的字段 | ❌ |
| [网站](api/README.md#website)（英文） | 显示 API 提供的内容，支持英文、中文和乌克兰语 | ❌ |
| [Discord 机器人](examples/README.md)（英文） | 示例，在频道里显示状态 | ❌ |

在创意工坊订阅只会得到模组。其他部分需要从本仓库获取，并在游戏之外自行运行。

> [!NOTE]
> 仓库里的 API 和网站是我们的解决方案，该模组不依赖这两项，您完全可以仿照我们的解决方案写自己的系统。

<table align="center">
  <tr>
    <td><img src="docs/images/website-day-zh.png" alt="网站，白天" width="400"></td>
    <td><img src="docs/images/website-rainy-night-zh.png" alt="网站，雨夜" width="400"></td>
  </tr>
  <tr>
    <td colspan="2" align="center">网站示例，非模组内容</td>
  </tr>
</table>

## 输出

文件在服务器的数据文件夹里，默认是 `Zomboid/mod_storage/serverstatusapi/`：

- `status.json`：时间、天气和玩家，每 5 秒更新
- `server.json`：模组、设置和沙盒选项，每 60 秒更新

`status.json` 的内容（有删减）：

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

[文件格式](docs/format.md)（英文）列出了所有字段，并说明怎样安全地读取文件，以及怎样判断服务器已离线。

> [!WARNING]
> 不要把这些文件原样放到互联网上，里面有每个玩家的坐标。

## 安装

- 适用于 Build 42（42.23.0 或更新）的专用服务器。
- 在服务器的 `Mods` 选项里加入 `ServerStatusAPI`，在 `WorkshopItems` 里加入 `3863465058`。
- 玩家也要装：缺少服务器上的任何一个模组，游戏都不让进服。它在玩家那边什么也不做。

## 设置

沙盒选项的“服务器状态 API”页面有以下选项，修改后无需重启即可生效：

- **状态更新间隔**和**服务器信息更新间隔**：分别设置两个文件多久写一次。
- **设置项覆盖**：在 `server.json` 中加入或排除某些服务器设置，例如 `WebhookAddress=exclude;Seed=exclude`。默认导出全部沙盒选项（包括其他模组的），以及游戏列为公开的设置，但不包括 `WebhookAddress`。[详细说明](docs/format.md#which-settings-are-exported)（英文）

## 开发

```bash
luajit tests/json.lua
luajit tests/overrides.lua
python3 tests/test_api.py
python3 tests/test_bot.py
```

许可证：[MIT](LICENSE)，模组的 logo、海报和图标除外，见 [LICENSE-ARTWORK.md](LICENSE-ARTWORK.md)。

网站使用了开源字体 [Overpass](https://github.com/RedHatOfficial/Overpass)，由 Delve Withrington 和 Thomas Jockin 为 Red Hat 设计，许可证为 [SIL Open Font License 1.1](web/fonts/LICENSE.md)。谢谢！

---

- [Steam 创意工坊](https://steamcommunity.com/sharedfiles/filedetails/?id=3863465058)
- 创意工坊 ID：`3863465058`
- 模组 ID：`ServerStatusAPI`
