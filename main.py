#!/usr/bin/env python3
"""
Main script for running pump.fun chat client.

This script demonstrates how to use the PumpChatClient to connect 
to a pump.fun chat room and display messages in real-time.
"""

import sys 
import time
from pump_chat_client import PumpChatClient

def on_new_message(message):
    # Print new message from the chat
    print(f"Last message: [{message.get('username', 'Unknown')}] {message.get('message', '')}")

if __name__ == "__main__":
    # Chat configuration
    room_id = "your_token_address"
    username = "your_name"
    history_limit = 100

    # Initialize client
    client = PumpChatClient(
        room_id=room_id,
        username=username,
        message_history_limit=history_limit
    )
    client.connect()

    try:
        while True:
            # Print the latest message from history
            latest = client.get_latest_message()
            if latest:
                on_new_message(latest)
            # Polling interval
            time.sleep(5)
    except KeyboardInterrupt:
        client.stop()
        print("Exited.")
        sys.exit(0)
