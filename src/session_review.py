from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from typing import Any

from .infrai_sessions import InfraiSessionClient, SessionClient, SessionListRequest, SessionRevokeRequest


@dataclass(frozen=True)
class PaymentEvent:
    user_id: str
    amount: int
    current_session_id: str
    event_type: str = "payment_authorization"


@dataclass(frozen=True)
class AuditNotification:
    event_type: str
    message: str
    revoked_session_ids: list[str]


class SessionReviewService:
    def __init__(self, client: SessionClient, high_risk_amount: int = 10000) -> None:
        self.client = client
        self.high_risk_amount = high_risk_amount

    def review_payment(self, event: PaymentEvent) -> AuditNotification:
        sessions = self.client.list_for_user(SessionListRequest(event.user_id))
        should_revoke = event.amount >= self.high_risk_amount
        revoked: list[str] = []
        if should_revoke:
            for session in sessions:
                if session.session_id == event.current_session_id:
                    continue
                self.client.revoke(SessionRevokeRequest(session.session_id, f"payment:{event.user_id}:{event.current_session_id}"))
                revoked.append(session.session_id)
        action = "signed out other sessions" if revoked else "left other sessions active"
        return AuditNotification(event.event_type, f"Payment review for {event.user_id}: {action}.", revoked)


def main() -> None:
    parser = argparse.ArgumentParser(description="Review sessions around a payment event")
    parser.add_argument("--user-id", required=True)
    parser.add_argument("--current-session", required=True)
    parser.add_argument("--amount", required=True, type=int)
    args = parser.parse_args()
    event = PaymentEvent(args.user_id, args.amount, args.current_session)
    notification = SessionReviewService(InfraiSessionClient()).review_payment(event)
    print(json.dumps({"event": asdict(event), "notification": asdict(notification)}, sort_keys=True))


if __name__ == "__main__":
    main()
