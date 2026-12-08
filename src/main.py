"""Greets people who join the configured Slack channels."""

import logging
import os
import signal
import sys

from slack_bolt import Ack, App
from slack_bolt.adapter.socket_mode import SocketModeHandler
from slack_sdk import WebClient

logger = logging.getLogger("first-uninteresting-bot")


def welcome_message(user_id: str, channel_id: str, operator_id: str) -> str:
    return f"welcome <@{user_id}> to <#{channel_id}>, <@{operator_id}> personal channel."


JOIN_ACTION = "join_ping_group"
INVITE_COMMAND = "/ping-invite"


def joined_message(group_name: str) -> str:
    return f"you have been added to {group_name} for pings"


def invite_text(user_id: str | None, group_name: str) -> str:
    who = f"<@{user_id}>, want" if user_id else "Want"
    return f"{who} to be pinged? Join {group_name}."


def group_name(client: WebClient, group_id: str) -> str:
    """The group's @handle as plain text: a real mention would ping the whole group."""
    groups = client.usergroups_list()["usergroups"]
    return "@" + next(g["handle"] for g in groups if g["id"] == group_id)


def invite_blocks(user_id: str | None, group_id: str, group_name: str) -> list[dict]:
    return [
        {
            "type": "section",
            "text": {"type": "mrkdwn", "text": invite_text(user_id, group_name)},
        },
        # A row of its own keeps the button under the text, not off to the right.
        {
            "type": "actions",
            "elements": [
                {
                    "type": "button",
                    "action_id": JOIN_ACTION,
                    "style": "primary",
                    "text": {"type": "plain_text", "text": f"Join {group_name}"},
                    "value": group_id,
                }
            ],
        },
    ]


def is_person(client: WebClient, user_id: str) -> bool:
    return not client.users_info(user=user_id)["user"]["is_bot"]


def add_to_group(client: WebClient, group_id: str, user_id: str) -> None:
    current = client.usergroups_users_list(usergroup=group_id)["users"]
    if user_id in current:
        return
    # The update replaces the whole member list, so send everyone.
    client.usergroups_users_update(usergroup=group_id, users=[*current, user_id])
    logger.info("added %s to %s", user_id, group_id)


def greet(
    event: dict[str, str],
    client: WebClient,
    channel_ids: frozenset[str],
    operator_id: str,
    group_id: str,
    group_name: str,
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
    post_invite(client, channel_id, user_id, group_id, group_name)
    logger.info("greeted and invited %s in %s", user_id, channel_id)


def post_invite(
    client: WebClient, channel_id: str, user_id: str | None, group_id: str, group_name: str
) -> None:
    """Posts a Join button; user_id names who it is for, None means everyone."""
    client.chat_postMessage(
        channel=channel_id,
        text=invite_text(user_id, group_name),
        blocks=invite_blocks(user_id, group_id, group_name),
    )


def join(client: WebClient, channel_id: str, user_id: str, group_id: str, group_name: str) -> None:
    """Adds whoever clicked Join and tells only them."""
    add_to_group(client, group_id, user_id)
    client.chat_postEphemeral(channel=channel_id, user=user_id, text=joined_message(group_name))


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

    # Comma-separated, so more channels can be added without a code change.
    channel_ids = frozenset(os.environ["WELCOME_CHANNEL_IDS"].split(","))
    operator_id = os.environ["OPERATOR_USER_ID"]
    group_id = os.environ["PING_GROUP_ID"]
    app = App(token=os.environ["SLACK_BOT_TOKEN"])
    name = group_name(app.client, group_id)

    @app.event("member_joined_channel")
    def on_join(event: dict[str, str], client: WebClient) -> None:
        greet(event, client, channel_ids, operator_id, group_id, name)

    @app.action(JOIN_ACTION)
    def on_join_click(ack: Ack, body: dict, client: WebClient) -> None:
        ack()
        join(client, body["channel"]["id"], body["user"]["id"], group_id, name)

    @app.command(INVITE_COMMAND)
    def on_invite_command(ack: Ack, command: dict, client: WebClient) -> None:
        # Only the operator, so the channel cannot be flooded with invites.
        if command["user_id"] != operator_id:
            ack(f"Only <@{operator_id}> can post invites.")
            return
        ack()
        post_invite(client, command["channel_id"], None, group_id, name)

    # Python as PID 1 ignores SIGTERM unless told otherwise.
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    SocketModeHandler(app, os.environ["SLACK_APP_TOKEN"]).start()


if __name__ == "__main__":
    main()
