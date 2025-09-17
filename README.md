# Pump.fun Chat Client (Python)

Python WebSocket client for connecting to chats with pump.fun tokens. The module processes data using the socket.io protocol and provides access to chat messages in real time.

## 📝 About

This project is a **Python port** of the original TypeScript/JavaScript library [`pump-chat-client`](https://www.npmjs.com/package/pump-chat-client). The original implementation was created for Node.js environments, and this version adapts the functionality for Python with additional features.

### Original Library
- **Original Package:** [pump-chat-client on NPM](https://www.npmjs.com/package/pump-chat-client)
- **Language:** TypeScript/JavaScript (Node.js)
- **License:** MIT

## 🚀 Installation

### Prerequisites
- Python 3.7 or higher
- pip package manager

### Install Dependencies
```bash
pip install -r requirements.txt
```

### Using the Main Script

```bash
python main.py
```

Edit the configuration in `main.py`:
```python
ROOM_ID = "your_token_address"  # Replace with actual pump.fun token address
USERNAME = "your_name"          # Your display name in chat
HISTORY_LIMIT = 100             # Number of messages to keep in memory
```

## 🔧 API Reference

### Class: `PumpChatClient`

#### Constructor
```python
PumpChatClient(room_id: str, username: str = "", message_history_limit: int = 100)
```

**Parameters:**
- `room_id` (str): The pump.fun token address/room ID to join
- `username` (str, optional): Display name in chat (default: "")
- `message_history_limit` (int, optional): Maximum messages to store in memory (default: 100)

#### Methods

##### Connection Management
- `connect() -> bool`: Connect to the chat room (blocking operation)
- `disconnect()`: Disconnect from the chat room
- `stop()`: Stop the client and cleanup resources
- `get_connection_status() -> bool`: Check if currently connected

##### Message Retrieval
- `get_message_history() -> List[Dict]`: Get complete message history
- `get_recent_messages(limit: int = 10) -> List[Dict]`: Get recent messages
- `get_latest_message() -> Optional[Dict]`: Get the most recent message
- `get_new_messages(last_id: int, limit: int) -> Tuple[List[Dict], int]`: Get new messages since last ID
- `get_count_messages(count: int = 5) -> List[Dict]`: Get last N messages

##### Utility Methods
- `request_message_history(limit: Optional[int] = None)`: Request message history from server

#### Message Format

Messages are returned as dictionaries with the following structure:
```python
{
    'username': str,        # Sender's username
    'message': str,         # Message content
    'timestamp': float,     # Unix timestamp
    '_id': int,             # Unique message ID (local)
    'roomId': str,          # Room/token ID
    # ... other pump.fun specific fields
}
```

## 🎯 Features

### ✅ Current Features
- **WebSocket Connection**: Socket.io protocol support for pump.fun
- **Real-time Messages**: Receive chat messages as they arrive
- **Message History**: Request and store historical messages
- **Automatic Reconnection**: Exponential backoff reconnection strategy
- **Connection Management**: Robust connection handling with error recovery
- **Message Tracking**: Unique message IDs and timestamp tracking
- **Thread-Safe**: Safe for use in multi-threaded applications

### ⚠️ Limitations
- **Read-Only**: This client can only read messages, not send them
- **No Authentication**: Sending messages requires pump.fun authentication (not implemented)
- **Console Output**: Currently outputs to console (can be modified for custom handling)

## 🐛 Known Issues

- Connection may require multiple attempts on first run
- Some pump.fun servers may have rate limiting
- WebSocket connection might timeout during periods of inactivity

## 📚 Examples

### Getting Room ID

To find the `room_id` (token address):
1. Go to [pump.fun](https://pump.fun)
2. Navigate to a token's page
3. The token address is in the URL: `https://pump.fun/[TOKEN_ADDRESS]`
4. Use this TOKEN_ADDRESS as your room_id

### Running in Background

```python
import time
import threading
from pump_chat_client import PumpChatClient

def message_handler():
    room_id = "your_room_id"
    username = "your_name"
    history_limit = 100

    # Initialize client
    client = PumpChatClient(
        room_id=room_id,
        username=username,
        message_history_limit=history_limit
    )
    client.connect()

# Run in background thread
thread = threading.Thread(target=message_handler, daemon=True)
thread.start()

try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    print("Stopping program")
```

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- **Original Library**: [pump-chat-client](https://www.npmjs.com/package/pump-chat-client) - The TypeScript/JavaScript implementation that inspired this Python port