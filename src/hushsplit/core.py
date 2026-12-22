import base64
import binascii
import hashlib
import secrets
from dataclasses import dataclass, field


def is_valid_pay_address(addr: str) -> bool:
    """Validate AnomaPay Pay Address format per docs.anoma.net/key-management:
    135 raw bytes (33+33+33+32 public keys/commitment + 4 CRC32), Base64URL.
    CRC32 covers first 131 bytes. Format check only; no key material handled.
    """
    if not addr or not isinstance(addr, str):
        return False
    try:
        raw = base64.urlsafe_b64decode(addr + "=" * (-len(addr) % 4))
    except (binascii.Error, ValueError):
        return False
    if len(raw) != 135:
        return False
    expected = int.from_bytes(raw[131:135], "big")
    return (binascii.crc32(raw[:131]) & 0xFFFFFFFF) == expected


def _commitment(salt: str, participant: str, amount_minor: int) -> str:
    return hashlib.sha256(f"{salt}:{participant}:{amount_minor}".encode()).hexdigest()


@dataclass
class Participant:
    pseudonym: str
    share_minor: int
    salt: str = field(default_factory=lambda: secrets.token_hex(16))

    @property
    def commitment(self) -> str:
        return _commitment(self.salt, self.pseudonym, self.share_minor)


@dataclass
class Payment:
    commitment: str
    amount_minor: int
    mock_proof: str


@dataclass
class Bill:
    title: str
    currency: str
    total_minor: int
    organizer_pay_address: str
    participants: list
    payments: list = field(default_factory=list)

    def record_payment(self, pseudonym: str, amount_minor: int) -> Payment:
        """Mock shielded payment: caller proves knowledge of pseudonym+share
        by matching commitment; amount must equal the committed share."""
        match = [p for p in self.participants if p.pseudonym == pseudonym]
        if not match:
            raise ValueError("unknown participant")
        p = match[0]
        if amount_minor != p.share_minor:
            raise ValueError("amount does not match committed share")
        if any(pay.commitment == p.commitment for pay in self.payments):
            raise ValueError("already paid")
        proof = hashlib.sha256(
            f"mock-shielded:{p.commitment}:{amount_minor}".encode()
        ).hexdigest()
        payment = Payment(p.commitment, amount_minor, proof)
        self.payments.append(payment)
        return payment

    @property
    def collected_minor(self) -> int:
        return sum(p.amount_minor for p in self.payments)

    def public_view(self) -> dict:
        """What the world sees: aggregate progress only. No names, no
        per-person amounts, no who-has-paid list."""
        pct = round(100 * self.collected_minor / self.total_minor, 1) if self.total_minor else 0.0
        return {
            "title": self.title,
            "currency": self.currency,
            "progress_percent": pct,
            "paid_count": len(self.payments),
            "participant_count": len(self.participants),
            "settled": self.collected_minor == self.total_minor,
        }

    def disclosure_receipt(self, reveal_token: str) -> dict:
        """Selective disclosure for organizer/auditor: full breakdown,
        gated by a token only the organizer holds."""
        if reveal_token != self._reveal_token:
            raise PermissionError("invalid reveal token")
        paid = {pay.commitment for pay in self.payments}
        return {
            "title": self.title,
            "currency": self.currency,
            "total_minor": self.total_minor,
            "collected_minor": self.collected_minor,
            "participants": [
                {
                    "pseudonym": p.pseudonym,
                    "share_minor": p.share_minor,
                    "paid": p.commitment in paid,
                    "commitment": p.commitment,
                }
                for p in self.participants
            ],
        }

    _reveal_token: str = field(default_factory=lambda: secrets.token_hex(16), repr=False)

    @property
    def reveal_token(self) -> str:
        return self._reveal_token


def split_equal(total_minor: int, n: int) -> list:
    if n <= 0:
        raise ValueError("need at least one participant")
    base, rem = divmod(total_minor, n)
    return [base + (1 if i < rem else 0) for i in range(n)]


def create_bill(title, currency, total_minor, organizer_pay_address, pseudonyms, shares_minor=None):
    if total_minor <= 0:
        raise ValueError("total must be positive")
    if not is_valid_pay_address(organizer_pay_address):
        raise ValueError("invalid organizer Pay Address")
    if len(set(pseudonyms)) != len(pseudonyms) or not pseudonyms:
        raise ValueError("pseudonyms must be unique and non-empty")
    shares = shares_minor if shares_minor is not None else split_equal(total_minor, len(pseudonyms))
    if len(shares) != len(pseudonyms) or sum(shares) != total_minor:
        raise ValueError("shares must sum exactly to total")
    if any(s <= 0 for s in shares):
        raise ValueError("shares must be positive")
    participants = [Participant(name, share) for name, share in zip(pseudonyms, shares)]
    return Bill(title, currency, total_minor, organizer_pay_address, participants)
