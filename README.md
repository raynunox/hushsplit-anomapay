# HushSplit — split the bill, not your privacy

**BNB Chain Privacy Hackathon · AnomaPay track "Onchain Privacy Made Easy" ($10,000)**
Deadline: 15 January 2027, 23:59 UTC · Submit on HackQuest

Group bills onchain are public by default: everyone can see who paid,
who has not, and exactly how much each person owes. HushSplit uses
AnomaPay shielded payments so a bill shows only aggregate progress
("2 of 4 paid · 50%") while each participant's share and payment stay
private. The organizer alone can open a selective-disclosure receipt
for bookkeeping or disputes.

## What is real vs simulated (honest scope)

| Layer | Status |
|---|---|
| Bill creation, exact integer splits | Real, tested |
| Participant commitments (salted SHA-256) | Real |
| Public view hiding names/amounts | Real, tested |
| Selective-disclosure receipt gated by organizer token | Real, tested |
| AnomaPay Pay Address format validation (135 bytes, CRC32) | Real per docs.anoma.net/key-management |
| Shielded settlement | **Simulated** — no funds move, no fake tx hash |

Why simulated settlement: Anoma's documented transfer flow submits
proofs to the production backend with Permit2 signatures on live
chains, and backend/indexer access requires Heliax-issued credentials.
There is no documented BNB Chain testnet deployment we could verify.
Production path: organizer shares Pay Address → participant mints
(deposit) → shielded transfer → organizer burns (withdraw), per
docs.anoma.net. This prototype never asks for private keys and never
moves real funds.

## Run

```
python3 demo.py
python3 -m unittest discover tests -v   # 11 tests
```

Open `web/index.html` for the static demo page.

## Privacy model

- World sees: bill title, currency, progress %, paid count.
- World does not see: participant names, individual shares, who paid.
- Organizer sees: full breakdown via reveal token (selective disclosure).
- Shielding/unshielding edges remain public onchain in AnomaPay;
  sender, amount, and recipient inside a shielded transfer are hidden
  from public observers (docs.anoma.net privacy guarantees).

## AI disclosure

AI-assisted build (LLM), as explicitly welcomed by the AnomaPay track.
All tests above were run for real; settlement simulation is labelled
as such everywhere it appears.
