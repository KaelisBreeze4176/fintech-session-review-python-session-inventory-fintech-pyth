from dataclasses import dataclass

from src.infrai_sessions import Session, SessionListRequest, SessionRevokeRequest
from src.session_review import PaymentEvent, SessionReviewService


@dataclass
class FakeClient:
    sessions: list[Session]

    def __post_init__(self) -> None:
        self.revoked: list[SessionRevokeRequest] = []

    def list_for_user(self, request: SessionListRequest) -> list[Session]:
        return self.sessions

    def revoke(self, request: SessionRevokeRequest) -> None:
        self.revoked.append(request)


def test_high_risk_payment_revokes_every_other_session() -> None:
    client = FakeClient([
        Session("session_current", "browser", "203.0.113.10", True),
        Session("session_phone", "phone", "203.0.113.11"),
        Session("session_tablet", "tablet", "203.0.113.12"),
    ])
    notification = SessionReviewService(client).review_payment(PaymentEvent("user_123", 12500, "session_current"))

    assert [item.session_id for item in client.revoked] == ["session_phone", "session_tablet"]
    assert notification.revoked_session_ids == ["session_phone", "session_tablet"]
    assert "payment_authorization" == notification.event_type
    assert "signed out other sessions" in notification.message
