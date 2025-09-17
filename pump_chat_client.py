"""
Pump.fun Chat WebSocket Client

This module provides a WebSocket client for connecting to pump.fun chat rooms,
receiving messages, and handling chat events in real-time.
"""

import re
import time
import json
import websocket
import threading
from typing import List, Dict, Any, Optional

class PumpChatClient:
    """
    WebSocket client for pump.fun chat rooms.

    This client handles connection, message reception, acknowledgments,
    and automatic reconnection to pump.fun chat services.
    """

    def __init__(self, room_id: str, username: str = "", message_history_limit: int = 100):
        """
        Initialize the chat client.

        Args:
            room_id (str): Chat room ID to join
            username (str): Username for display in chat
            message_history_limit (int): Maximum number of messages to keep in history
        """
        self.room_id = room_id
        self.username = username
        self.message_history_limit = message_history_limit

        # WebSocket connection instance
        self.ws = None

        # Message history storage
        self.message_history = []

        # Connection status flag
        self.is_connected = False

        # Acknowledgment ID counter (0-9 cycle)
        self.ack_id = 0

        # Pending acknowledgment requests
        self.pending_acks = {}

        # Ping timer for keep-alive
        self.ping_timer = None

        # Reconnection handling
        self.reconnect_attempts = 0
        self.max_reconnect_attempts = 5
        self.reconnect_lock = threading.Lock()
        
        # Message sequence counter for unique IDs
        self.message_seq = 0

    def get_connection_status(self):
        """
        Get current connection status.

        Returns:
            bool: True if connected, False otherwise
        """
        return self.is_connected

    def on_open(self, ws):
        """
        WebSocket connection opened callback.
        """
        print("Connected to pump.fun chat")
        self.is_connected = True
        self.reconnect_attempts = 0

    def on_message(self, ws, message):
        """
        Handle incoming WebSocket messages.

        Args:
            ws: WebSocket instance
            message (str): Raw message from server
        """

        type_message = message[:4]
        if type_message.startswith("0"):
            connect_data = json.loads(message[1:])
            if 'pingInterval' in connect_data:
                interval = connect_data['pingInterval'] / 1000.0
                self.start_ping(interval)
            self.send(f'40{{"origin":"https://pump.fun","timestamp":{int(time.time()*1000)},"token":null}}')

        elif type_message.startswith("40"):
            self.join_room()

        elif type_message.startswith("42"):
            self.handle_event(message[2:])

        elif type_message.startswith("43"):
            # Handle acknowledgment messages (43X where X can be digit or empty)
            if len(message) > 2 and message[2].isdigit():
                # Numbered acknowledgment (430-439)
                self.handle_numbered_ack(message)
            else:
                # Generic acknowledgment (43)
                self.handle_event_with_ack(message[2:])

        elif (
            type_message.startswith("430") or type_message.startswith("431") or
            type_message.startswith("432") or type_message.startswith("433") or
            type_message.startswith("434") or type_message.startswith("435") or
            type_message.startswith("436") or type_message.startswith("437") or
            type_message.startswith("438") or type_message.startswith("439")
        ):
            self.handle_numbered_ack(message)

        elif type_message.startswith("2"):
            # Ping message - respond with pong
            self.send("3")

    def on_close(self, ws, close_status_code, close_msg):
        """
        WebSocket connection closed callback.
        """
        print("Disconnected from chat:")

        self.is_connected = False
        self.stop_ping()
        self.attempt_reconnect()

    def on_error(self, ws, error):
        """
        WebSocket error callback.
        """
        print("Error:", error)

    def connect(self) -> bool:
        """
        Establish WebSocket connection to pump.fun chat.

        Returns:
            bool: True if connection attempt initiated successfully
        """
        self.ws = websocket.WebSocketApp(
            "wss://livechat.pump.fun/socket.io/?EIO=4&transport=websocket",
            on_open=self.on_open,
            on_message=self.on_message,
            on_close=self.on_close,
            on_error=self.on_error
        )
        self.ws.run_forever()
        return True

    def disconnect(self):
        """Disconnect from chat by triggering close callback."""
        self.on_close()

    def stop(self):
        """Stop the client and cleanup resources."""
        print("Stop from chat:")
        self.is_connected = False
        self.ws.close()
        self.stop_ping()

    def send(self, data: str):
        """
        Send data through WebSocket connection.

        Args:
            data (str): Data to send
        """
        if self.is_connected and self.ws:
            self.ws.send(data)
        else:
            print("Not connected. Cannot send data.")

    def attempt_reconnect(self):
        """Attempt to reconnect with exponential backoff."""
        with self.reconnect_lock:
            if self.reconnect_attempts < self.max_reconnect_attempts:
                self.reconnect_attempts += 1
                delay = min(2 ** self.reconnect_attempts, 30)
                print(f"Reconnection attempt #{self.reconnect_attempts} in {delay} seconds...")

                def delayed_reconnect():
                    print("Reconnecting...")
                    self.connect()

                timer = threading.Timer(delay, delayed_reconnect)
                timer.start()
            else:
                print("Maximum reconnection attempts reached")

    def join_room(self):
        """Send room join request with acknowledgment."""
        ack_id = self.get_next_ack_id()
        join_json = json.dumps(["joinRoom", {"roomId": self.room_id, "username": self.username}])
        msg = f"42{ack_id}{join_json}"

        self.pending_acks[ack_id] = {"event": "joinRoom", "timestamp": time.time()}
        self.send(msg)

    def get_next_ack_id(self) -> int:
        """
        Get next acknowledgment ID in cycling sequence (0-9).
        """
        current = self.ack_id
        self.ack_id = (self.ack_id + 1) % 10
        return current

    def start_ping(self, interval_seconds: float):
        """
        Start periodic ping to keep connection alive.

        Args:
            interval_seconds (float): Ping interval in seconds
        """
        if self.ping_timer:
            self.ping_timer.cancel()

        def ping_loop():
            if self.is_connected:
                self.send("2")

        self.ping_timer = threading.Timer(interval_seconds, ping_loop)
        self.ping_timer.start()

    def stop_ping(self):
        """Stop the ping timer."""
        if self.ping_timer:
            self.ping_timer.cancel()
            self.ping_timer = None

    def handle_event(self, json_str: str):
        """
        Handle regular chat events.

        Args:
            json_str (str): JSON string containing event data
        """
        try:
            event = json.loads(json_str)
            event_name = event[0]
            payload = event[1]

            if event_name == "newMessage":
                # Add local timestamp and monotonically increasing ID
                try:
                    payload['timestamp'] = time.time()
                except Exception:
                    pass

                self.message_seq += 1
                payload['_id'] = self.message_seq

                # Maintain message history limit
                if len(self.message_history) >= self.message_history_limit:
                    self.message_history.pop(0)

                self.message_history.append(payload)
                print(f"[{payload.get('username')}]: {payload.get('message')}")

            elif event_name == "setCookie":
                # Cookie set event - request message history
                self.request_message_history()

            elif event_name == "userLeft":
                # user left the chat
                print(f"User left: {payload}")

        except Exception as e:
            print("Error handling event:", e)

    def handle_event_with_ack(self, json_str: str):
        """
        Handle acknowledgment messages without specific IDs (type "43").
        These are usually responses to requests without acknowledgment ID.
        Based on original JavaScript code implementation.

        Args:
            json_str (str): JSON string containing acknowledgment data
        """
        try:
            # Parse response data (json_str already without "43" prefix)
            ack_data = json.loads(json_str)

            # Log for debugging
            print(f"Received generic acknowledgment: {json_str[:100]}...")

            event_data = ack_data[0] if ack_data and len(ack_data) > 0 else None

            # Handle different response formats for message history
            if event_data and isinstance(event_data, dict) and 'messages' in event_data:
                # Response contains message array in object
                messages = event_data['messages']
                if isinstance(messages, list):
                    print(f"Received message history via eventWithAck (format 1): {len(messages)} messages")
                    self._process_message_history(messages)

            elif isinstance(event_data, list):
                # Response is directly a message array
                print(f"Received message history via eventWithAck (format 2): {len(event_data)} messages")
                self._process_message_history(event_data)

            elif isinstance(ack_data, list) and len(ack_data) > 0 and isinstance(ack_data[0], list):
                # Response wrapped in additional array
                messages = ack_data[0]
                print(f"Received message history via eventWithAck (format 3): {len(messages)} messages")
                self._process_message_history(messages)

            else:
                print(f"Unknown eventWithAck format: {type(event_data)}")

        except json.JSONDecodeError as e:
            print(f"Error parsing eventWithAck JSON: {e}")
        except Exception as e:
            print(f"Error handling eventWithAck: {e}")

    def _process_message_history(self, messages: List[Dict[str, Any]]):
        """
        Helper function for processing message history.
        Adds unique IDs and updates message_history.
        """
        if not isinstance(messages, list):
            return

        # Add unique IDs to historical messages
        for msg in messages:
            if isinstance(msg, dict) and '_id' not in msg:
                self.message_seq += 1
                msg['_id'] = self.message_seq

        # Update message history
        if not self.message_history:
            self.message_history = messages[-self.message_history_limit:]
        else:
            # Merge with existing history
            combined_history = messages + self.message_history
            self.message_history = combined_history[-self.message_history_limit:]

        print(f"Message history updated: {len(self.message_history)} total messages")

    def handle_numbered_ack(self, message: str):
        """
        Handle numbered acknowledgments (430-439).
        """
        try:
            # Extract message type (e.g., "431" from "431[...]")
            match = re.match(r'^(\d+)', message)
            if not match:
                return

            message_type = match.group(1)

            # Get acknowledgment ID (last digit: 0-9)
            if len(message_type) >= 3:
                ack_id = int(message_type[-1])
            else:
                return

            # Find pending acknowledgment
            pending_ack = self.pending_acks.get(ack_id)
            if pending_ack:
                # Remove from pending list
                del self.pending_acks[ack_id]
                print(f"Received ack {message_type} for {pending_ack['event']}")

            # Parse response data (remove 3-character prefix)
            try:
                ack_data = json.loads(message[3:])
            except json.JSONDecodeError:
                print(f"Failed to parse ack data: {message[3:]}")
                return

            #Handle response based on original request type
            if pending_ack and pending_ack['event'] == "joinRoom":
                # Successfully joined room, request message history
                print("Successfully joined room, requesting message history...")
                self.request_message_history()

            elif pending_ack and pending_ack['event'] == "getMessageHistory":
                # Received message history
                messages = ack_data[0] if ack_data and len(ack_data) > 0 else []

                if isinstance(messages, list):
                    print(f"Received {len(messages)} historical messages via numbered ack")
                    self._process_message_history(messages)
                else:
                    print(f"Unexpected message history format in numbered ack: {type(messages)}")

            elif pending_ack and pending_ack['event'] == "sendMessage":
                # Handle message send response
                if ack_data and len(ack_data) > 0 and isinstance(ack_data[0], dict):
                    if 'error' in ack_data[0]:
                        print(f"Server error: {ack_data[0]}")

        except Exception as e:
            print(f"Error parsing numbered acknowledgment: {e}")

    def request_message_history(self, limit: Optional[int] = None):
        """Request message history from server"""
        ack_id = self.get_next_ack_id()
        limit_history = limit if limit else self.message_history_limit

        history_json = json.dumps(["getMessageHistory", {
            "roomId": self.room_id, 
            "before": None,
            "limit": limit_history
        }])

        msg = f"42{ack_id}{history_json}"
        self.pending_acks[ack_id] = {"event": "getMessageHistory", "timestamp": time.time()}

        print(f"Requesting message history with limit {limit_history}")
        self.send(msg)

    def get_count_messages(self, count: int = 5) -> List[Dict[str, Any]]:
        """Get messages from last count position"""
        if len(self.message_history) > 0:
            return self.message_history[-count:] if count <= len(self.message_history) else self.message_history
        return []

    def get_new_messages(self, last_id: int, limit: int) -> tuple:
        """
        Return messages with _id greater than last_id, up to limit.
        Also returns max _id seen.

        Args:
            last_id (int): Last seen message ID
            limit (int): Maximum number of messages to return

        Returns:
            tuple: (new_messages, max_id) where new_messages is list of message objects
                  and max_id is the highest _id encountered
        """
        new_messages = []
        max_id = last_id

        for msg in self.message_history:
            msg_id = msg.get('_id', 0)
            if msg_id > last_id:
                new_messages.append(msg)
                if len(new_messages) >= limit:
                    break
            if msg_id > max_id:
                max_id = msg_id

        return new_messages, max_id

    def get_message_history(self) -> List[Dict[str, Any]]:
        """Get complete message history."""
        return self.message_history.copy()

    def get_recent_messages(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent messages up to specified limit."""
        return self.message_history[-limit:] if limit <= len(self.message_history) else self.message_history

    def get_latest_message(self) -> Optional[Dict[str, Any]]:
        """
        Get the most recent message.

        Returns:
            Optional[Dict[str, Any]]: Latest message object or None if no messages
        """
        return self.message_history[-1] if self.message_history else None