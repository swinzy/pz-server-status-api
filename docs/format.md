# File format

The mod writes two files on the server, in the server's data folder (`Zomboid`
in the home folder of the account that runs the server, or the folder given
with `-cachedir`):

```
mod_storage/serverstatusapi/status.json   time, weather, players (every 5 seconds)
mod_storage/serverstatusapi/server.json   mods, settings (every 60 seconds)
```

The intervals are sandbox options of the server, on the page "Server Status
API". A change applies without a restart.

**Do not put these files on the internet as they are.** They hold everything
the mod knows, such as the position of every player and the world's seed. Let
your own program read them and pass on only what you want to show.

## Reading the files safely

Both files have the same outer object:

| Field | Meaning |
|---|---|
| `begin` | When the file was written: Unix time in milliseconds. The first field |
| `formatVersion` | `1`. Goes up when a field is removed or changes its meaning. New fields can appear without a new version |
| `intervalSeconds` | The update interval in use |
| `data` | The content, see below |
| `end` | The same number as `begin`. The last field |

The game offers no way to replace a file in one step. A program that reads
while the server writes can get an empty file, half a file, or, rarely, the
start of one version with the end of another, which can still be valid JSON.
So, on each read:

1. If the file is empty, is not valid JSON, or `begin` and `end` differ, read
   it again after a moment (100 ms), and keep the last good data until then.
2. If `begin` is too long ago, the server is offline. The server cannot write
   "offline" itself when it crashes. How long is up to your program: a good
   start is 30 seconds, and at least 3 times `intervalSeconds`. Longer means
   fewer false alarms when the server is briefly busy.

The files stay after the server stops, with the last known state. The clocks
of the server and of your program must agree if they run on different machines.

## `status.json`

| Field | Meaning |
|---|---|
| `time.year`, `.month`, `.day`, `.hour`, `.minute` | In-game date and time; month and day start at 1 |
| `time.nightsSurvived` | Nights since the world began |
| `time.worldAgeHours` | Game hours since 7:00 on the first day |
| `time.speed` | How fast the clock runs: 1 is the server's Day Length, 0.25 a quarter of that speed, null if unknown. See below. Since version 0.2.0 of the mod |
| `weather` | null for about the first half minute after the server starts, until the game has worked out the weather |
| `weather.season` | Name of the season, such as `Early Summer` |
| `weather.temperature` | °C |
| `weather.windKph` | km/h |
| `weather.humidity`, `.clouds`, `.fog`, `.rain`, `.snow` | 0 to 1 |
| `weather.raining`, `.snowing` | true or false |
| `players.count`, `.max` | Players online, and the most allowed |
| `players.list` | One object for each player online |

With `PauseEmpty` on, in-game time stands still while nobody is online. The
files are still written.

`time.speed` comes from the mod
[Complete Fairness Time Machine](https://steamcommunity.com/sharedfiles/filedetails/?id=3865636190),
which slows the clock down when few players are online:

- It is null without that mod, or if that mod cannot give the speed.
- It does not include the game's fast forward while everyone sleeps.
- While nobody is online it is low, not 0, even if `PauseEmpty` has stopped the
  clock.

Each player:

| Field | Meaning |
|---|---|
| `username`, `displayName` | Account name, and the name shown in the game |
| `onlineId` | Number of the player in this session |
| `role` | Role on the server, such as `user` or `admin`. A server can rename its roles and add others |
| `admin` | true if the role has admin powers such as invisibility or god mode, whatever its name. Of the game's own roles, these are `observer`, `gm`, `moderator` and `admin`. Since version 0.2.0 of the mod |
| `faction` | Name of the faction, or null |
| `forename`, `surname`, `female` | The character |
| `x`, `y`, `z` | Position |
| `hoursSurvived`, `zombieKills` | Of this character |
| `health` | 0 to 100 |
| `infected`, `dead`, `asleep`, `inVehicle` | true or false |
| `godMode`, `invisible` | true or false |
| `cheats` | The game's names of all cheats that are on, such as `["GOD_MODE", "INVISIBLE", "NO_CLIP"]`; empty if none. Since version 0.2.0 of the mod |

To hide admins or invisible players, leave them out of the list and count the
rest: `players.count` includes everybody.

There is no SteamID: the game hands it to mods as a floating point number,
which changes its last digits. There is no ping either: the game never fills it
in for mods on the server.

## `server.json`

| Field | Meaning |
|---|---|
| `name` | Name of the server's settings files (`-servername`) |
| `publicName` | Name in the server list |
| `gameVersion` | Such as `42.23.0` |
| `startedAt` | When the server started: Unix time in milliseconds |
| `mods` | Active mods: `id`, `name`, `version`, `workshopId`. The last two can be empty |
| `settings` | The options of the server's `.ini` file by name |
| `sandbox` | The sandbox options by name, such as `Zombies` or `ZombieLore.Speed`, with those of other mods |

Many sandbox options are numbers that stand for a choice. The comments in the
server's `Server/<name>_SandboxVars.lua` list what each number means.

### Which settings are exported

All sandbox options are, also those of other mods. A mod could keep something
private there, so look through them once.

Of the `.ini` options, the ones on the game's own list of public options are
exported, except `WebhookAddress`. In 42.23.0 this leaves out `Password`, `RCONPassword`,
`RCONPort`, `DiscordToken`, the three Discord channel options and
`WebhookAddress`.

The sandbox option "Setting overrides" changes this. It holds entries of the
form `Name=action`, separated by semicolons. Names of sandbox options start with
`Sandbox.`:

```
WebhookAddress=exclude;RCONPort=include;Sandbox.SomeMod.ApiKey=exclude
```

| Action | Meaning |
|---|---|
| `exclude` | Leave the setting out |
| `include` | Export the setting, although the game does not list it as public |

- The default is `WebhookAddress=exclude`. Keep that entry when you add others:
  the game lists the webhook address as public, but anyone who has it can post
  to your channel.
- Upper and lower case make no difference. If a name is there twice, the last
  entry counts.
- This option is exported too. To leave it out, add
  `Sandbox.ServerStatusAPI.SettingOverrides=exclude`.
- An entry without a valid action excludes the setting, and the server's log
  says so. A misspelt name has no effect.
