# first-uninteresting-bot

A Slack bot that welcomes people who join a channel:

> welcome @someone to #channel, @operator personal channel.

It also invites each person who joins to a Slack user group, so they can be
pinged together: a Join button adds whoever clicks it and tells them
"you have been added to <group> for pings".
The operator can post an invite for everyone with `/ping-invite`.

It uses [Bolt for Python](https://github.com/slackapi/bolt-python) in Socket Mode,
so it only makes outbound connections and needs no public URL.

## Setup

1. At <https://api.slack.com/apps>, choose **Create New App** → **From a manifest**
   and paste `manifest.yaml`.
2. **Basic Information**: upload `icon.png` as the app icon, then create an
   app-level token with the `connections:write` scope (`xapp-…`).
3. **Install App**: install it and copy the bot token (`xoxb-…`).
4. In each channel to greet in, run `/invite @first-uninteresting-bot`.

## Configuration

| Variable              | Meaning                                        |
| --------------------- | ---------------------------------------------- |
| `SLACK_BOT_TOKEN`     | Bot token (`xoxb-…`), secret                   |
| `SLACK_APP_TOKEN`     | App-level token (`xapp-…`), secret             |
| `WELCOME_CHANNEL_IDS` | Comma-separated channel IDs to greet in        |
| `OPERATOR_USER_ID`    | User ID mentioned as the channel's owner       |
| `PING_GROUP_ID`       | User group ID (`S…`) the Join button adds to   |

## Run

```sh
uv run --env-file .env src/main.py
```

## Credits

The icon is the TBH creature by [@acmeiku](https://x.com/acmeiku/status/1345224350551732225).

## AI usage

The code and docs were written with Claude Code.
