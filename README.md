# lowtide

[![BloodPkg](https://bloodpkg.org/badge/jorgehn98/lowtide.svg)](https://bloodpkg.org/pkg/jorgehn98/lowtide/)

How much is left of your AI subscriptions, and when they fill up again. It lives in the system tray.

![The summary, a subscription in the dark theme and another in the light one, with made-up numbers](docs/panel.png)

For Linux with KDE Plasma 6 on Wayland. It reads Codex, Claude, OpenCode Go and MiniMax. The interface is in Spanish.

## Install

```sh
curl -fLO https://github.com/jorgehn98/lowtide/releases/latest/download/lowtide-linux-x86_64.tar.gz
curl -fLO https://github.com/jorgehn98/lowtide/releases/latest/download/SHA256SUMS
sha256sum -c SHA256SUMS && tar xzf lowtide-linux-x86_64.tar.gz && ./lowtide/install.sh
```

No `sudo`: it goes to `~/.local`, opens and stays in the tray. The same steps update it, and `./lowtide/install.sh --uninstall` removes everything but the settings. It needs `curl`, glibc 2.38 or later and a processor with AVX2: Fedora 40, Debian 13 and Kubuntu 24.10 have both that and Plasma 6, though it has only been tried on Plasma 6.8. It does not work on GNOME, which lacks the piece of Wayland (layer-shell) that lets the panel sit next to the icon.

It finds the logins that Codex, Claude Code and OpenCode already keep on the computer and shows one subscription for each; services without a login stay out of sight. It never changes, stores or renews them: when one has expired, it tells you how to sign in again. OpenCode's are in an SQLite database, and reading it takes a few milliseconds of the usual SQLite locks.

`~/.local/bin/lowtide --print` asks right away, once, and writes the answer.

### Several accounts

- **Codex and Claude** keep one account per folder. Next to `~/.codex` and `~/.claude`, folders named after them count as more accounts: `~/.codex-work`, `~/.claude-home`. Sign in to one with `CODEX_HOME=~/.codex-work codex login` or `CLAUDE_CONFIG_DIR=~/.claude-home claude`.
- **OpenCode Go and MiniMax**: every key saved in OpenCode.

Two copies of the same login count as one.

An account that nobody uses ends up expired, because only its own program renews it.

### Settings

«Ajustes», at the foot of the panel, chooses which subscriptions to see and in what order: the first three get a tab and a bar in the icon, the rest go behind the three dots. It also has the switches for the notifications and to open Lowtide when the session starts.

There is a notification when a limit has 10 % left or less, when it runs out, and when one that had run out is back. Each comes once per limit and round, only from what the services answer, and never for how things already were when Lowtide started.

It writes two files, and only from there: `~/.config/lowtide/settings.json` with the choices, and `~/.config/autostart/lowtide.desktop` while that switch is on. The first is read when Lowtide starts: quit it before editing the file by hand.

## How it is made

One process that sleeps until there is a click, an answer or a date. No threads, no C, and no graphics or desktop library to install.

| Package | What it does | What it may touch |
|---|---|---|
| `meter` | Subscriptions, allowances, when to ask again and what deserves a notification | Nothing |
| `providers` | One module per service: what to ask and how to read the answer | Nothing |
| `canvas` | Shapes and text onto pixels, on the CPU | Nothing |
| `panel` | What the panel and the icon look like, and every sentence in them | The clock |
| `app` | Finds and reads logins, asks the services, files the answers, keeps the settings | Disk, processes, clock |
| `linux` | Tray and notifications (D-Bus), window (Wayland), opening with the session and the main loop | The desktop's sockets, disk |
| `preview` | Paints the panel with made-up data | Disk |

The compiler enforces that last column: a provider that tried to open a file would not build.

macOS and Windows would each need a package like `linux`, which puts an icon in the tray, shows a picture and reports clicks. The rest does not know what system it runs on.

### Adding a provider

Write `providers/NAME.blood` with a `provider()` like its neighbors and add it to the list in `providers/registry.blood`. Tabs, summary, icon and tooltip follow from there. The first three subscriptions get a tab and a bar in the icon; the rest are behind the three dots.

### Decisions worth knowing

- **The longest limit speaks for each subscription** in the summary, the tabs, the icon and the tooltip: the month in OpenCode Go, where it is the total, and the week in the rest. Every other limit, and the credits, are on the page of the subscription.
- **Network through `curl`.** Blood's TLS has not been audited. The token goes in through standard input, never as an argument, and redirects are not followed. `app/http.blood` is the only file that knows.
- **At most one question every five minutes** per account. Neither opening the panel, hiding it nor signing in again gets around it, and waits do not depend on the date of the computer. Failures in a row wait longer, `Retry-After` is obeyed, and the last good answer stays on screen marked as old. Only `--print` asks when told, so do not put it in a loop.
- **The panel is a popup with a grab hanging from an invisible layer-shell surface.** Layer-shell is what lets it sit by the icon, and the grab makes the compositor close it on a click anywhere else. A window through XWayland can be placed too, but never hears about clicks on other programs.
- **It connects to Wayland when the panel opens and disconnects when it closes**, so at rest there is nothing to keep alive.

## Working on it

It needs [Blood](https://github.com/anomalyco/blood) 0.0.20 and Clang 16 or later.

```sh
blood build linux.main -o lowtide
blood check && blood test
blood build preview.main -o preview && ./preview DIR    # every tab, theme and density as images
```

`tools/desk` runs a whole Plasma desktop out of sight, with its own home and session, to try the app without touching yours: `desk.sh` starts it, `stage.py` makes up accounts and answers, and `robot.py` clicks and takes screenshots. `tools/font/pack.py` rebuilds `canvas/inter.blood`.

`tools/release.sh` builds the package of a release. The version is in `linux/main.blood`.

Tests and examples must not contain real tokens, addresses or account identifiers.

## License

[MIT](LICENSE). Third-party material and its licenses: [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).
