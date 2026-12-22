import base64
import binascii
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))
from hushsplit import create_bill

raw = bytes(range(131))
crc = (binascii.crc32(raw) & 0xFFFFFFFF).to_bytes(4, "big")
demo_addr = base64.urlsafe_b64encode(raw + crc).decode().rstrip("=")

bill = create_bill("Community dinner", "USDT", 12000, demo_addr,
                   ["alice", "bob", "carol", "dave"])
bill.record_payment("alice", 3000)
bill.record_payment("carol", 3000)
print("PUBLIC VIEW (what the world sees):")
print(json.dumps(bill.public_view(), indent=2))
print("\nDISCLOSURE RECEIPT (organizer token only):")
print(json.dumps(bill.disclosure_receipt(bill.reveal_token), indent=2))
