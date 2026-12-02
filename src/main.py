"""Greets people who join the configured Slack channels."""

import logging
import os
import signal
import sys

from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler
from slack_sdk import WebClient

logger = logging.getLogger("first-uninteresting-bot")


def welcome_message(user_id: str, channel_id: str, operator_id: str) -> str:
    return f"welcome <@{user_id}> to <#{channel_id}>, <@{operator_id}> personal channel."


def greet(
    event: dict[str, str],
    client: WebClient,
    channel_ids: frozenset[str],
    operator_id: str,
) -> None:
    channel_id, user_id = event["channel"], event["user"]
    if channel_id not in channel_ids:
        return
    # Only people get greeted. This also skips the bot's own join.
    if client.users_info(user=user_id)["user"]["is_bot"]:
        return
    client.chat_postMessage(
        channel=channel_id,
        text=welcome_message(user_id, channel_id, operator_id),
    )
    logger.info("greeted %s in %s", user_id, channel_id)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

    # Comma-separated, so more channels can be added without a code change.
    channel_ids = frozenset(os.environ["WELCOME_CHANNEL_IDS"].split(","))
    operator_id = os.environ["OPERATOR_USER_ID"]
    app = App(token=os.environ["SLACK_BOT_TOKEN"])

    @app.event("member_joined_channel")
    def on_join(event: dict[str, str], client: WebClient) -> None:
        greet(event, client, channel_ids, operator_id)

    # Python as PID 1 ignores SIGTERM unless told otherwise.
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    SocketModeHandler(app, os.environ["SLACK_APP_TOKEN"]).start()


if __name__ == "__main__":
    main()
