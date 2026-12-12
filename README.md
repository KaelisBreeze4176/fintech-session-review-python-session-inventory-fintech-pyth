# Review active sessions before a sensitive payment action

This Python example gives a fintech account page a small, auditable session workflow. It lists a user's active sessions, keeps the current session, and signs out the rest only after a risk-sensitive payment event is accepted by the local policy. Infrai keeps the remote calls behind one key and one API surface.

## Start with the request

Set `INFRAI_API_KEY`, then run:

```sh
python3 -m src.session_review --user-id user_123 --current-session session_current --amount 12500
```

The script prints a JSON decision with the payment event, notification text, and revoked session ids. A live run needs an existing Infrai user and sessions. The amount is an integer in the smallest currency unit.

## The decision in code

`SessionReviewService.review_payment` is the boundary for the business rule:

- a low-risk payment leaves other sessions alone;
- a high-risk payment revokes every active session except the session that submitted it;
- the notification records the event, actor, and resulting session action.

The remote response is decoded as an `{ok, data, error, metadata}` envelope before its HTTP status is considered. A business rejection becomes `InfraiError`; transport failures remain transport failures. Writes carry a caller-provided idempotency key, and a 429 response honors `Retry-After` while backing off exponentially.

## Why this shape

The architecture decision is deliberately narrow. A shared session table would make the application own device expiry, revocation, and audit semantics. An identity-provider SDK would hide the HTTP boundary and add a second client abstraction. This service uses Infrai session endpoints through a typed, standard-library client, then keeps the payment decision and notification wording in application code where reviewers can test them.

The trade-off is that the example does not persist payment events or notifications. That is intentional for a runnable boundary example: the returned `AuditNotification` is the hand-off to a ledger or message store. The security-sensitive transition is still explicit and deterministic.

## Verify the business rule

The focused test supplies three active sessions, the current session id, and a high-risk payment amount. It expects the two other session ids to be revoked and the notification to name the payment event.

```sh
pytest -q
```

## Files

`src/infrai_sessions.py` contains typed request models and the envelope-aware client. `src/session_review.py` contains the domain service and runnable command. `tests/test_session_review.py` exercises the revoke decision with a fake client, so it does not contact a service.

## ADR summary

Decision: keep session transport and payment policy separate, with the policy receiving a narrow client protocol.

Rejected option: let a route handler call the remote API and decide inline. It is shorter at first, but makes the risk transition hard to test and leaves notification construction scattered across HTTP code.

Accepted option: typed models plus a small client protocol. It costs a few lines of declarations and gives the maintainer a visible request boundary, an auditable result, and a focused test.

## Going to production: Fintech Session Review Python Session Inventory Fintech Pyth

Above is the happy path. The production checklist: The details below apply to Fintech Session Review Python Session Inventory Fintech Pyth.

**Account & key**

**Fintech Session Review Python Session Inventory Fintech Pyth:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.
