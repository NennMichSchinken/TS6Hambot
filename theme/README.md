# Hambot Aurora for TeamSpeak 6

A dark theme for the TeamSpeak 6 client, made to match the web dashboard of
[TS6Hambot](https://github.com/NennMichSchinken/TS6Hambot). Quiet obsidian surfaces, a fine dot grid and a soft
aurora in your accent colour, with the colour kept for the things that matter. You don't need the bot to use it.

**Download:** `hambot-aurora-theme.zip` from the
[latest release](https://github.com/NennMichSchinken/TS6Hambot/releases/latest), then follow [Install](#install).

![TeamSpeak 6 with Hambot Aurora in Pink: channel tree on the left, the chat with dot grid and aurora on the right](images/chat.png)

## 13 colours

Mint, Pink, Violet, Blue, Orange, Green, Red, Dark Green, Yellow, White, Gold, Grey and Turquoise. Each one is a theme
of its own in TeamSpeak's theme picker.

![The 13 colours of Hambot Aurora side by side](images/colours.png)

## What it changes

- **Dot grid and aurora** sit on the largest content area: behind the chat when it is open, behind the channel tree
  when the window is small. The aurora glows from the top right and the bottom left, each with a thin accent line
  along its edge.
- **Channel tree:** channels are calm cards that stand out a little from the background. Spacers such as "Voice" or
  "Public" become quiet labels between two hairlines instead of bars.
- **Accent colour** only on filled buttons, the selected channel (a softer, lighter tint), the mark on channels with a
  password, the talking ring, mentions, focus and switches.
  Links in the chat keep the text colour with a thin accent underline.
- **Side bar:** plain, with a fading hairline and a slim accent bar on the active entry.
- No glowing or pulsing buttons, no animations.

In a narrow window the dots and the aurora move behind the channel tree. Open the chat there and it takes the
tree's place with the same surface and an accent line along its left edge:

<p>
<img src="images/compact.png" width="320" alt="Hambot Aurora in a narrow TeamSpeak window: the channel tree with dot grid and aurora">
<img src="images/compact-chat.png" width="320" alt="The chat in a narrow TeamSpeak window: dot grid, aurora and an accent line on the left edge">
</p>

## Three versions

The zip holds three folders, one per version. Copy the one you like, or all three and switch in the theme picker.
The pictures in the picker show the name of the version: in white on the package, in its colour on each theme.

- **Default** (`de.hambot.aurora`, themes "Hambot Mint", "Hambot Pink", ...): the dots and the aurora sit behind the
  chat only. The channel tree stays plain, so the people who are talking stand out.
- **Fullscreen** (`de.hambot.aurora.full`, themes "Hambot Mint Fullscreen", ...): the channel tree and the chat look
  like one surface. The dots run straight on from the tree into the chat, the aurora rises in the bottom left of the
  tree and fades out across the chat, and a thin accent line that fades out at the top and the bottom stands between
  them. The channels are a little darker, so they sit quietly on the dots.
- **Everywhere** (`de.hambot.aurora.everywhere`, themes "Hambot Mint Everywhere", ...): like Fullscreen, and the dots
  and the aurora also reach the side bar on the left (servers and contacts), the bar at the top (mute, away) and the
  bar at the bottom. The channel tree stands between two of those accent lines, one on each side.

The pictures are drawings of the three versions in Pink, not screenshots:

<p>
<img src="images/version-default.png" width="32%" alt="Default: dots and aurora behind the chat, the channel tree stays plain">
<img src="images/version-fullscreen.png" width="32%" alt="Fullscreen: the channel tree and the chat look like one surface">
<img src="images/version-everywhere.png" width="32%" alt="Everywhere: dots and aurora across the whole window">
</p>

In a narrow window, where TeamSpeak shows only the channel tree or only the chat, Default and Fullscreen look nearly
the same; Everywhere keeps the dots in the side bar and the top bar there too.

## Install

The extension folder:

```
Windows:  %APPDATA%\TeamSpeak\Default\extensions
Linux:    ~/.config/TeamSpeak/Default/extensions
macOS:    ~/Library/Preferences/TeamSpeak/Default/extensions
```

`Default` is your TeamSpeak profile. If there is no `extensions` folder, create it. On Windows you can paste the path
into the address bar of the Explorer.

1. Download `hambot-aurora-theme.zip` from the
   [latest release](https://github.com/NennMichSchinken/TS6Hambot/releases/latest).
2. Close TeamSpeak completely.
3. Unzip the file and copy one or more of the folders `de.hambot.aurora`, `de.hambot.aurora.full` and
   `de.hambot.aurora.everywhere` into the extension folder (see [Three versions](#three-versions)).
4. Start TeamSpeak, open **Settings → Appearance**, turn on **User Theme** and pick one of the "Hambot" themes.

The theme was tested on Windows only. The Linux and macOS folders come from other users in the TeamSpeak forum.

The zip holds only the three theme folders, each with a copy of the license, nothing else.

## Updating

Close TeamSpeak completely, delete the old Hambot folders (`de.hambot.aurora` and the others you use), copy in the
new ones and start TeamSpeak again.
TeamSpeak keeps using the old copy until it is restarted; reloading the extensions in the settings is not enough.

## Changing colours or the aurora

This part is for working on the theme and needs the repository, not the zip. The colours, the bottom glow and the
previews in TeamSpeak's theme picker are generated by `build_aurora.py`. The glow is a small SVG embedded in each
colour file, so the theme loads nothing from outside. After changing it, run `python build_aurora.py`.
Everything else is in `de.hambot.aurora/hambot.css`. Fullscreen adds `de.hambot.aurora.full/full.css`, Everywhere
adds `de.hambot.aurora.everywhere/everywhere.css` on top of that. The other files in those two folders are copies the
script writes, so change the originals.

`install.ps1` copies all three folders into TeamSpeak again (Windows), handy while you try things out.
`python build_aurora.py --zip` builds the release zip.

## Notes

- The TeamSpeak extension format is still alpha. A client update can change class names, so a part of the theme may
  stop applying until it is updated.
- Sizes and spacing cannot be changed by themes, only colours and surfaces.
- The theme loads nothing from the internet.

## License

[Open Software License 3.0](LICENSE), like Hambot.
