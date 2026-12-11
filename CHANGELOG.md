# Changelog

What changed in each version, newest first. The dashboard shows these entries too: click the version number at the
bottom of the menu.

## 1.3.1 (Beta) · 2026-12-12

### New
- The ladder under Groups → Permissions has a fifth column: which groups a group may give to people. It works like on
  Discord: click the strongest group, everyone below is included, groups above are out of reach. The card “Give the
  group to people” is gone for server groups, channel groups keep it.
- Allow single groups to move only the music bot. Pick its group under Bot → Music bot → Settings, then every group has
  the switch “Move the music bot” below the ladder. Whoever can move others always can.
- “Set numbers by hierarchy”: if the numbers in TeamSpeak don't follow your hierarchy, the page shows what is in the way
  and where. One button sets all of them, and you see first what each group gets or loses. If who may give which group
  can't follow the hierarchy, it says so and leaves that as it is.

### Improved
- New messages: they slide in from the right, with an icon and a color for done, error, warning and info. A bar shows how
  long they stay. Errors stay until you close them and are no longer cut off.
- If a change doesn't fit because of another group, the message has a button that leads to that group.
- Important updates stand out in the dashboard and say what they are about. If you press “Later”, the notice comes back
  the next day.
- “What's new” shows what changed, not the thanks at the top of the release.

### Fixed
- A group could not give a lower group if a group in between had other numbers (“may each give groups the other may
  not”). Now the bot sorts that out by itself and says which other groups may give them too. A group without admin
  rights never gets to give a group for admins or one that is only given on the website that way.

## 1.3.0 (Beta) · 2026-12-11

### Thanks
- TS6Hambot speaks Turkish now, translated by [Kaan Baha Sever](https://github.com/KaanBahaSever). Thank you, Kaan! Pick
  `Türkçe` under My account. A few new texts are still in English, they follow in 1.3.1. Kaan also makes
  [Panda](https://github.com/KaanBahaSever/panda), the music bot for TeamSpeak 6 we recommend.
- [DonLuxa](https://community.teamspeak.com/u/donluxa) from the
  [TeamSpeak forum](https://community.teamspeak.com/t/hambot-aurora-a-dark-theme-for-teamspeak-6-6-colours/65966)
  asked for more of the theme and for a way to add only the bot to his TeamSpeak in Docker. Thanks to him the theme
  now has three versions and 13 colours, and there is a Docker setup for only the bot (see below).

### New
- “New group” under Groups → Permissions: pick a name, whose rights it starts with and its place in the hierarchy. The
  bot works out the power, the other groups keep their rights. If the numbers on your server don't follow the hierarchy
  yet, the page says before saving which groups change too.
- If someone makes a group in the TeamSpeak program, the page asks where it belongs. You can also leave it as it is.
- The tiles “Online” and “Here today” compare with the last 7 days at the same time of day, e.g. “↑ 2 vs. 7-day
  average”. Fewer people is not an error, so it never turns red.
- “Check now” under Admin → Connection asks GitHub for a new version right away, instead of waiting for the daily
  check.
- Theme Hambot Aurora 1.9: three versions in one zip. Default as before, Fullscreen (tree and chat as one surface) and
  Everywhere (the dots and the glow also in the side bar and top bar). 13 colours instead of 6. Each folder in the zip
  has its license with it.
- Docker, only the bot: `install/docker/docker-compose.bot.yml` adds the bot to a TeamSpeak that already runs
  in Docker. The bot joins its Docker network, creates the certificate for the Web Query, and your TS server only needs
  a few lines in its compose file or a few options for `docker run`. The setup in the browser shows them and says
  what to do when the bot can't find your TS container.
- The setup has its own step for the allowlist, so the TS server doesn't slow the bot down. You can skip it. With
  Docker, only the bot, the bot adds itself and stays in it after updates, with a switch under Admin → Connection.
### Improved
- Tested with the TeamSpeak 6 server 6.0.0-beta15 (10 December 2026). beta14 works too, we recommend beta15. Back up your
  TS server before you update it: an older version can't start with the updated database.
- The permissions of groups are sorted into cards by topic, and every switch says in one line what it does.
- Move, kick and ban are one ladder now: click the strongest group someone may still move, kick or ban, everyone below
  is included. The power numbers stand next to it.
- Who may join a channel, upload files or give a group to people is a list to tick. It says before the click which
  groups come along, because TeamSpeak works with levels.
- Saving permissions changes only what you edited, also from an older tab. Numbers set by hand in TeamSpeak stay as
  they are. Only talk power and who sees who is inside are set anew when you save a channel, the page says so before.
- Moving a group in the hierarchy can open channels for more groups, e.g. the channel of the moderators when they move
  down. Now the page shows which channels open for whom and asks before saving. Until now they opened without a word.
- If the numbers in TeamSpeak don't follow the hierarchy, the page shows who can really do what and who else may give a
  group.
- The menu floats beside the page with a glass look and can be folded to icons with the round arrow on its edge.
  Folded, the names show as a tip next to the icons. Your browser remembers it.
- Clearer levels: the background is darker, the menu stands out more, and the cards are a deeper black instead of gray.
  The glass of the menu keeps the page color behind it.
- Quiet texts are easier to read, in light and dark: empty channels, the ranks line in the group list and the letters
  on the avatars.
- On big screens the page grows up to 2400 px wide. The overview gets a live column for “Who is here” and every card
  edge lines up. On screens up to 1250 px high the overview fits on one screen.
- Settings pages show their cards in columns of 480 to 720 px, so text and switch stay close.
- The side drawer slides in softly, and the cards make room for it smoothly instead of jumping. The head with date and
  light/dark stays in its corner.
- Cards come in one after another when you open a page, not on the automatic reload.
- Messages show at the bottom right with a small ring that runs down. Point at a message and it stays, × closes it.
  Longer messages stay longer.
- When something goes wrong, the message now also says what to do next.
- All dropdowns look and work the same, also in the channel tree and the game server wizard. They open where there is
  room, get a search field from 11 entries, and Home, End or a letter jump in the list.
- Buttons with only an icon show a short tip where the icon alone doesn't say what happens.
- On touch screens every button and field is at least 44 × 44 px to tap.
- Setup shows how far along you are, near the end with “Almost done: 2 steps left”.
- Corners and spacing follow one scale, so all pages line up. Browsers that can draw Apple-style corners do so.
- The side menu closes faster than it opens.
- Lists that scroll keep a little space to their scrollbar.
- Screen readers: every field has a name, there is a “Skip to content” link, and switches say whether they are on.
- The components page (`/components`, admin only) is in English now.
- A language file with a strange name (too long, control characters or markup) shows its code instead.

### Fixed
- On a new TeamSpeak server the bot took Guest and Normal for admin groups, so accounts without admin rights could not
  give people the group Normal.
- Groups that can create API keys or query logins for others, or save and load the whole server, count as admin groups
  now. Accounts without admin rights can't give them to anyone.
- A copy of a group that only the website may give is protected too.
- Only the admin account can give people the group of the bots (“Bot”) or take it away. Accounts without admin rights
  could do that before, and the trap doesn't kick anyone in this group.
- A broken answer from the TeamSpeak server no longer blocks saving permissions until a restart.
- After switching to another TeamSpeak server the bot reads its permissions anew instead of using the old ones.
- Saving the hierarchy no longer takes away that a group may move, kick or ban its own level.
- With “reduce motion” turned on in the system, the message after saving now goes away again.

## 1.2.0 (Beta) · 2026-12-05

### New
- Theme for the TeamSpeak 6 client: [Hambot Aurora](https://github.com/NennMichSchinken/TS6Hambot/tree/main/theme) brings the dashboard's look to
  TeamSpeak, with dark surfaces, the dot grid and a soft aurora in six accent colours. Download
  `hambot-aurora-theme.zip` from the [release on GitHub](https://github.com/NennMichSchinken/TS6Hambot/releases/latest).
- Translate without Python: `languages/template.json` holds every text with empty quotes and a short guide. Download
  it, rename it to your language (e.g. `fr.json`), fill it in with a plain text editor and send it as an issue or pull
  request.

### Improved
- Language files are grouped by page in menu order (menu, channels, groups, game servers, …), with a short guide at
  the top and every translation in the same column, so it is easy to see what is still missing.
- `python tools/languages.py <code>` counts the missing texts per page and points to the line of a missing comma or
  quote instead of overwriting a broken file. It writes the file only once it is complete and lists every
  translation it removes because the code no longer has its English text.

### Security
- Translations come from outside now, so each one is checked before it is used: it may only use the `{placeholders}`
  of the English text, without attributes, keys or formats of its own (they could have read settings or built huge
  texts), and no extra `<` `>` `"` `'` that could open a tag or end an attribute. A straight apostrophe becomes ’.
  A translation that doesn't fit, or fails while it is filled in, shows in English.
- A broken language file is skipped and the console names the line and column. So is one bigger than 2 MB or nested
  too deeply, instead of stopping the bot.

## 1.1.2 (Beta) · 2026-12-03

### New
- Music bot page: says that TS6Hambot brings no music bot of its own and only looks after the one on your server.
  Without a music bot there is one setup card instead of empty status cards.
- Recommended music bot: [Panda](https://github.com/KaanBahaSever/panda) by Kaan Baha Sever, with the steps to set it
  up. TS6Hambot only links to Panda and never controls it, the music stays in Panda.

### Security
- Panel and script keys only go to checked addresses: https with a host name, no `user:password@`, no link-local or
  cloud metadata addresses (`169.254.x`, `fe80::`, Alibaba, Azure, AWS IPv6), no `0.x` and no multicast, also when
  hidden in an IPv6 address. Your own network and this machine stay allowed, panels often run there.
- The bot connects to exactly the address it checked, so the name can't point elsewhere a second later (DNS
  rebinding). A name that can't be found is now an error instead of being tried anyway.
- Panel server IDs are checked before they go into the address. Such setup mistakes now say what is wrong instead of
  “did not answer”.

### Fixed
- Music bot page: an admin saw “An admin can set it up here.” while the bot was not connected to the TS server.

### Thanks
- To [Kaan Baha Sever](https://github.com/KaanBahaSever) for the permission to recommend Panda here.

## 1.1.1 (Beta) · 2026-12-03

### Fixed
- Changelog: the page behind it no longer scrolls along while it is open.
- Changelog: after opening it through a link, the page could stay locked once it was closed.
- The version badge in the README still showed 1.0.1. It is now made from the bot's version number.

## 1.1.0 (Beta) · 2026-12-03

### New
- Light mode: under My account → Appearance choose System, Light or Dark, per account.
- Sun/moon button at the top right of every page: switches between light and dark with one click.
- Version number at the bottom of the menu, with a “New” chip after an update and this changelog.

### Improved
- Phone menu: a real button for screen readers, Esc closes it, it also works without JavaScript.
- Quick pick buttons wrap on small screens, wide tables scroll inside their card.
- “Online today” chart: room for the “now” label and a cleaner axis.
- Side panels lie above a dark layer on medium-wide screens instead of squeezing the cards.
- The + between ranks stays visible on touch screens.
- Number fields with arrows accept 0.5 and 0,5, whole-number fields stay whole.
- One broken game server no longer stops the status of all others.
- The rest of the German texts in the code can now be translated.

### Security
- Passwords: 12 to 256 characters, easy-to-guess ones are refused, stored with PBKDF2 (600,000 rounds). Older
  passwords are renewed at the next sign-in.
- Failed sign-ins are limited per address and per account; one-time codes are salted and work only once.
- Deleting an account or changing a password signs it out everywhere. Start passwords must be changed first.
- Friend accounts can’t assign server groups that can change the server.
- Forms only count from the dashboard itself (Origin and Sec-Fetch-Site checked); oversized forms are refused.
- manage.json and data.json are saved safely in one step, so a crash can’t leave half a file.
- Saved API keys only stay with the same server address.
- Game servers: the search in the internal network only runs when it is switched on for that server.
- Unencrypted Web Query connections only go into the own network.
- Trap: a nickname can’t blame someone else any more, a music-bot-like nickname no longer escapes it, groups created
  later are protected, and switching it off takes back the assign power.
- Answers of the TS server, Twitch, GitHub and game servers are size-limited and checked.
- No Server header and no details for visitors on errors. HSTS only when switched on.
- Pterodactyl egg: automatic updates off by default, safer update script.

### Thanks
- To [Kaan Baha Sever](https://github.com/KaanBahaSever), maker of the music bot
  [Panda](https://github.com/KaanBahaSever/panda), for the security and UI review most of this version is based on.

## 1.0.1 (Beta) · 2026-11-30

### Improved
- Code, settings and data use English names now; German is a translation (languages/de.json). Older settings are
  renamed automatically at the start, after a backup.
- README with screenshots and a demo of the dashboard on GitHub Pages.
- English dashboard texts throughout, German leftovers translated.

### Fixed
- Fonts, links that open side panels without JavaScript and a few texts that stayed German.

## 1.0.0 (Beta) · 2026-11-29

### New
- First public version: dashboard with overview, statistics, activity, channels, groups, game servers, music bot,
  features (AFK, welcome, own rooms), ranks, Twitch, trap and accounts for friends.
