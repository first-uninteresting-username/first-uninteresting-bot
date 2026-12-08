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


def group_message(group_id: str) -> str:
    return f"you have been added to {group_id} for pings"


def is_person(client: WebClient, user_id: str) -> bool:
    return not client.users_info(user=user_id)["user"]["is_bot"]


def add_to_group(client: WebClient, group_id: str, user_ids: set[str]) -> set[str]:
    """Adds people to the user group and returns those who were not in it yet."""
    current = set(client.usergroups_users_list(usergroup=group_id)["users"])
    added = user_ids - current
    if added:
        # The update replaces the whole member list, so send the union.
        client.usergroups_users_update(usergroup=group_id, users=sorted(current | added))
        logger.info("added %s to %s", sorted(added), group_id)
    return added


def sync_group(client: WebClient, channel_ids: frozenset[str], group_id: str) -> None:
    """Adds everyone already in the channels, including joins missed while offline."""
    members: set[str] = set()
    for channel_id in channel_ids:
        for page in client.conversations_members(channel=channel_id, limit=1000):
            members.update(page["members"])
    add_to_group(client, group_id, {u for u in members if is_person(client, u)})


def greet(
    event: dict[str, str],
    client: WebClient,
    channel_ids: frozenset[str],
    operator_id: str,
    group_id: str,
) -> None:
    channel_id, user_id = event["channel"], event["user"]
    if channel_id not in channel_ids:
        return
    # Only people get greeted. This also skips the bot's own join.
    if not is_person(client, user_id):
        return
    client.chat_postMessage(
        channel=channel_id,
        text=welcome_message(user_id, channel_id, operator_id),
    )
    logger.info("greeted %s in %s", user_id, channel_id)
    if add_to_group(client, group_id, {user_id}):
        client.chat_postMessage(channel=channel_id, text=group_message(group_id))


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

    # Comma-separated, so more channels can be added without a code change.
    channel_ids = frozenset(os.environ["WELCOME_CHANNEL_IDS"].split(","))
    operator_id = os.environ["OPERATOR_USER_ID"]
    group_id = os.environ["PING_GROUP_ID"]
    app = App(token=os.environ["SLACK_BOT_TOKEN"])
    sync_group(app.client, channel_ids, group_id)

    @app.event("member_joined_channel")
    def on_join(event: dict[str, str], client: WebClient) -> None:
        greet(event, client, channel_ids, operator_id, group_id)

    # Python as PID 1 ignores SIGTERM unless told otherwise.
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    SocketModeHandler(app, os.environ["SLACK_APP_TOKEN"]).start()


if __name__ == "__main__":
    main()
