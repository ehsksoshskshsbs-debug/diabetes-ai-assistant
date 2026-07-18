from dataclasses import dataclass, field
from threading import Lock
from uuid import uuid4


@dataclass
class Conversation:
    messages: list[str] = field(default_factory=list)


class ConversationStore:
    def __init__(self) -> None:
        self._items: dict[str, Conversation] = {}
        self._lock = Lock()

    def append(self, conversation_id: str | None, message: str) -> tuple[str, list[str]]:
        with self._lock:
            key = conversation_id or f"conv_{uuid4().hex[:16]}"
            conversation = self._items.setdefault(key, Conversation())
            conversation.messages.append(message)
            conversation.messages = conversation.messages[-6:]
            return key, list(conversation.messages)


store = ConversationStore()
