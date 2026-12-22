"""Optional integration check against actual installed LiveKit event models."""
from datetime import datetime
import unittest

try:
    from livekit.agents import ConversationItemAddedEvent
    from livekit.agents.llm import ChatMessage
except ImportError:
    ConversationItemAddedEvent = None

from agentproof import Ledger
from agentproof.adapters.livekit import LiveKitObserver
from examples.livekit_reconciliation import START, MID, demo_extractor


@unittest.skipIf(ConversationItemAddedEvent is None, "Optional LiveKit SDK not installed")
class SDKContractTests(unittest.TestCase):
    def test_actual_livekit_chat_message(self):
        item = ChatMessage(id="sdk-1", role="assistant",
                           content=["Reservation DEMO-42 is confirmed."])
        event = ConversationItemAddedEvent(item=item,
                                          created_at=datetime.fromisoformat(START).timestamp())
        with Ledger() as ledger:
            observer = LiveKitObserver(ledger, tenant_id="synthetic", conversation_id="sdk-test",
                                       allowed_sources={"booking"}, extractor=demo_extractor)
            ids = observer.ingest(event)
            self.assertEqual(len(ids), 1)
            self.assertEqual(ledger.verify("synthetic", ids[0], now=MID)["verdict"], "pending")
