# 🌵 TacticalCacti Bot

A sharp, tactical Discord bot written in Python that tracks your private **Advent of Code** leaderboard. It keeps your squad on point with daily reminders and features a **Tactical AI Assistant** powered by Google Gemini.

## ✨ Features

* **Daily Mission Briefing:** Automatically checks the leaderboard every day at **8:00 AM UTC** during the event (1-12 December). If a squad member hasn't completed Part 2 of the daily puzzle, they get tagged for being 'slow on the draw'.
* **Daily Standings:** Posts the ranking every day at **23:55 UTC** during the event, and a final report the day after it ends.
* **Tactical AI Assistant:** Ping the bot (`@Cactus_Bot`) to chat with a helpful (and slightly prickly) cactus assistant powered by **Google Gemini**.
* **Slash Commands:** Modern, easy-to-use Discord commands (`/`).
* **Countdown:** Check exactly how much time is left until the next puzzle drop.
* **Ready every year:** The bot works out the event year by itself, so nothing has to change between seasons.
* **Polite to Advent of Code:** It asks for the leaderboard at most once every 15 minutes, however many commands are used.
* **Secure:** Uses environment variables to keep your Tokens and API Keys secure, and reads the leaderboard with a read-only view key, so it never holds your Advent of Code login.
* **Modular Code:** Built using `cogs` for easy maintenance and expansion, with automated tests.

## 🛠️ Prerequisites

* Python 3.10 or higher (or Docker)
* A Discord Bot Token, with the **Message Content Intent** switched on (Discord Developer Portal > your application > Bot)
* An Advent of Code Account and a Private Leaderboard that you own (the owner creates the read-only view key)
* A **Google Gemini API Key** (Free tier available at [Google AI Studio](https://aistudio.google.com/app/apikey))

## ⚙️ Installation & Setup

### 1. Clone or Download
Download this repository to your local machine. The folder structure:
```text
/Cactus_Bot
├── bot.py              # starts the bot
├── config.py           # settings
├── requirements.txt
├── cogs/               # Discord commands and timers
│   ├── general.py
│   ├── scheduler.py
│   └── chat.py
├── utils/              # the logic, without any Discord in it
│   ├── aoc.py
│   ├── ai.py
│   ├── season.py
│   ├── leaderboard.py
│   ├── storage.py
│   ├── cooldown.py
│   └── text.py
└── tests/
```

### 2. Install Dependencies
Open your terminal/command prompt in the project folder and run:
```bash
python -m pip install -r requirements.txt
```

### 3. Configure Secrets (.env)
Copy `.env.example` to a file named `.env` in the root folder and fill in the five values. **Do not upload this file to GitHub!**

```env
DISCORD_TOKEN=your_discord_bot_token
AOC_VIEW_KEY=your_leaderboard_view_key
AOC_LEADERBOARD_ID=your_private_leaderboard_id
DISCORD_CHANNEL_ID=your_discord_channel_id
GEMINI_API_KEY=your_google_api_key
```

Three optional settings:

| Setting | Default | Meaning |
| :--- | :--- | :--- |
| `GEMINI_MODEL` | `gemini-flash-latest` | Which Gemini model answers pings. The default follows Google's current Flash model. |
| `GEMINI_FALLBACK_MODEL` | `gemini-flash-lite-latest` | The model asked instead when the main one is overloaded or fails. |
| `DATA_DIR` | `data` | Folder for the `/link` table when the bot runs without Docker. |

#### 🕵️ How to get your AOC_VIEW_KEY:
1.  Go to [adventofcode.com](https://adventofcode.com) and log in as the owner of the private leaderboard.
2.  Open **Leaderboard** > **Private Leaderboard** and view your leaderboard.
3.  Share a read-only view of it. The link you get ends in `view_key=...`.
4.  Copy the part after `view_key=` into `AOC_VIEW_KEY`.
5.  The number after `/view/` in the same link is your `AOC_LEADERBOARD_ID`.

The view key only lets the bot read that one leaderboard. It is not a login, so the bot never holds your Advent of Code session. `/check_api` tells you if Advent of Code stops accepting the key.

## 🚀 Usage

Run the bot locally:
```bash
python bot.py
```

### Commands
| Command | Description |
| :--- | :--- |
| `/next` | Shows a countdown timer to the next puzzle unlock (Midnight EST). |
| `/check_api` | Verifies that the bot can connect to the AoC Leaderboard successfully. |
| `/test` | Simple connectivity check to ensure the bot is online. |
| `/link` | Links your Advent of Code name to your Discord account, so the reports can ping you. |
| `/mission_report` | Posts today's mission report right now (during the event). |
| `/leaderboard` | Posts the current standings. Outside December it shows the most recent event. |
| `@Cactus_Bot [message]` | Chat with the Tactical AI Assistant (one reply per person every 10 seconds). |

## 🐳 Running with Docker

With Docker installed and a `.env` file in the project folder:
```bash
docker compose up -d --build    # start, or update after a code change
docker compose logs -f          # watch the log
docker compose stop             # stop
```
The container starts again by itself after a crash or a reboot. The `/link` table is kept in a Docker volume named `cactus-data`, so it survives updates. Never run `docker compose down -v`: the `-v` deletes that volume.

## ☁️ Hosting on a server

Any small Linux server with Docker will do (1 GB of memory is plenty). The bot only makes outgoing connections, so no ports have to be opened for it.

1.  Install Docker on the server.
2.  Put the project in `~/cactus-bot` and create the `.env` file there.
3.  Run `docker compose up -d --build`.
4.  Check `docker compose logs` for "Logged in as", then try `/check_api` in Discord.

**Only one copy of the bot may run at a time.** Two copies with the same token post every reply and report twice.

### Automatic deploys
Every push to `main` runs the tests on GitHub. When they pass and deploys are switched on, GitHub copies the code to the server and restarts the bot.

To switch deploys on, go to the repository's **Settings > Secrets and variables > Actions** and add:

| Kind | Name | Value |
| :--- | :--- | :--- |
| Variable | `DEPLOY_HOST` | The server's address |
| Variable | `DEPLOY_USER` | The login name on the server |
| Secret | `DEPLOY_SSH_KEY` | A private SSH key whose public half is in the server's `~/.ssh/authorized_keys` |

### Moving to another server
1.  Set up the new server as above, with the same `.env`, but do not start the bot yet.
2.  On the old server, save the `/link` table and stop the bot:
    ```bash
    docker compose cp bot:/app/data/users.json users.json
    docker compose stop
    ```
3.  Copy `users.json` to the new server, start the bot there and hand it the table:
    ```bash
    docker compose up -d --build
    docker compose cp users.json bot:/app/data/users.json
    ```
4.  Point `DEPLOY_HOST`, `DEPLOY_USER` and `DEPLOY_SSH_KEY` on GitHub at the new server.
5.  Delete the old server.

## 🧪 Tests

```bash
python -m pip install -r requirements-dev.txt
python -m pytest
```
The tests never contact Discord, Advent of Code or Gemini.

## 🤝 Contributing

Feel free to fork this project and add features like:
* Leaderboard graphs/images.
* Automatic role assignment based on stars.
* 'First to solve' announcements.

## ⚖️ Disclaimer
This project is not affiliated with Advent of Code or Eric Wastl. Please respect the [Advent of Code automation guidelines](https://www.reddit.com/r/adventofcode/wiki/faqs/automation) (request data max once every 15 minutes).
