# QA Review — Phase 5.4 Gateway Create-Order Seam

**Commit:** `3cea9dd` — feat: implement Phase 5.4 gateway create-order seam
**Reviewer:** Senior QA
**Date:** 2026-07-08
**Status:** ✅ PASS — correct, symmetric to the verify seam; no regression (71/71). Ship. Closes prior
review NIT #2 (verify never signs over `None`). 3 latent NITs, all deferred/keyless, none blocking.

---

## Scope reviewed

Only the last commit `3cea9dd`: `engine/payments.py` (+`create_order` on both gateways, `_razorpay_key_id`,
`_in_paise`), `api/public.py` (`_create_payment` allocates `gateway_order_id` at hold time),
`tests/test_payment_gateway.py` (+3 tests), `PROGRESS.md` / `specs/phase-5-roadmap-deferred.md` (doc, excluded).

## The change

Symmetric to the verify seam. At **hold** time `_create_payment` now allocates a gateway order id:

```python
payment.insert(ignore_permissions=True)
payment.db_set("gateway_order_id", gateway_for(payment).create_order(payment))
```

`MockGateway.create_order` returns `MOCK-ORDER-<name>`. `RazorpayGateway.create_order` lazily imports
`razorpay`, builds a client from `frappe.conf` key-id + secret, calls the standard Orders API
(`client.order.create({amount: paise, currency: "INR", receipt: payment.name})`) and returns `order["id"]`.

## Verification done

- **Tests:** `run-tests --module apna_slot.tests.test_payment_gateway` → **9/9 green** (6 prior + 3 new).
  Full app `run-tests --app apna_slot` → **71/71 green** — no regression. Both commit claims confirmed.
- **razorpay is really present:** `env/bin/python -c "import razorpay"` OK in the bench env, so the
  lazy `import razorpay` + `patch("razorpay.Client")` test path is real, not skipped/vacuous. (The
  system python has no razorpay — must run under the bench env; tests do.)
- **Prior NIT #2 closed:** `gateway_order_id` is now populated at hold, so `verify` always signs over a
  real order id, never `"None|<payment_id>"`. `create_order` and `verify` both dispatch on the same
  `payment.gateway` via `gateway_for`, so the pair can never drift — whatever gateway a row uses, both
  seams agree. `test_mock_gateway_order_id_set_at_hold` pins `gateway_order_id == MOCK-ORDER-<name>`.
- **Mock (default/prod) path unchanged:** `_create_payment` still hardcodes `gateway="Mock"`, so
  `create_order` is a trivial string format — no I/O on the guest hold path. Hold→pay→confirm and the
  full prior suite stay green.
- **Amount binding correct:** `_in_paise = int(round((amount or 0) * 100))` — rounds before int, so
  `500 → 50000` paise; Razorpay wants integer paise. `test_razorpay_create_order_binds_amount_and_receipt`
  asserts `amount == int(round(pay.amount*100))`, `receipt == pay.name`, and `auth == (KEY_ID, SECRET)` —
  non-vacuous (MagicMock captures the call args).
- **Fails closed, unconfigured:** `_razorpay_key_id`/`_razorpay_secret` throw if unset;
  `test_razorpay_create_order_unconfigured_rejected` pops the secret and asserts `ValidationError`
  (key-id present, secret evaluated second in the `auth` tuple → throws before the HTTP call).
- **`create_order` must run post-insert:** `receipt = payment.name` (naming_series) exists only after
  `insert`, so the `insert` → `db_set` ordering is necessary, not wasteful. `db_set` updates the
  in-memory doc too, so `order.db_set("payment", payment.name)` on the next line still resolves.
- **Secret handling:** key-id + secret read from `frappe.conf`, never persisted to a doc or logged;
  `create_order` sends only amount/currency/receipt to the gateway — no sensitive leak.

## Findings (non-blocking)

### 1. 🔵 NIT (latent) — Razorpay `create_order` makes an external HTTP call inside the guest hold txn
When Razorpay is flipped on, `create_order` does a synchronous `client.order.create` HTTP roundtrip at
`public.py:417`, inside the guest-facing `hold_slots` request **after** the slot rows are inserted (so
their `slot_key` unique-index locks are held). A slow/hung Razorpay API would hold DB row locks for the
roundtrip → contention on the hold path. Also `_create_payment` runs **outside** the `hold_slots`
savepoint try/except, so a gateway failure 500s the hold (request-level rollback → no partial state,
**fails closed** — but ungraceful, no clean "gateway busy" reason). Cannot fire while Mock is the
hardcoded default; worth a timeout + graceful handling when the real cutover lands.

### 2. 🔵 NIT (latent) — currency hardcoded `"INR"` in `create_order`
Same INR-only assumption as the verify seam and the frontend `money()` (`₹`). A non-INR venue would
create the order in the wrong currency. Consistent with the rest of the app today; revisit at cutover.

### 3. 🔵 NIT — `test_razorpay_create_order_unconfigured_rejected` is env-coupled
It does not patch `razorpay.Client` and relies on `import razorpay` succeeding (line runs before the
secret throw). If razorpay were absent it would error with `ImportError`, not the asserted
`ValidationError`. Passes because the bench env has razorpay, but the assertion isn't isolated from the
import. Purely test hygiene — the code under test is correct.

## New defects introduced

None blocking. Three latent/hygiene NITs above. No regression (71/71), Mock default path untouched, the
once-only Held→Confirmed guarantee + `_assert_confirmable` gate intact, and the verify seam now always
signs over a real order id.

## Verdict

Clean, minimal, symmetric seam. `create_order` mirrors `verify` through the same `gateway_for` dispatch,
so the order id used for signing is always allocated by the same gateway that verifies it — closing the
`None`-signing NIT structurally, not by patch. Amount/receipt binding is correct, unconfigured fails
closed, and the Mock default keeps the whole prior flow and test suite green. The three NITs are all
latent-until-Razorpay-cutover or test hygiene. **Approved.**

---

# QA Review — Phase 5.4 Gateway Verify Seam

**Commit:** `e80e099` — feat: implement Phase 5.4 gateway verify seam
**Reviewer:** Senior QA
**Date:** 2026-07-08
**Status:** ✅ PASS — correct, well-tested security seam; no regression (68/68). Ship. One MEDIUM
scoping note + minor NITs, all documented/deferred, none blocking.

---

## Scope reviewed

Only the last commit `e80e099`: `apna_slot/engine/payments.py` (new — `gateway_for` +
`MockGateway`/`RazorpayGateway` strategy), `api/public.py` (`confirm_payment` dispatches to the
gateway before confirming), `payment_transaction.json` (+`gateway_order_id` Data field),
`tests/test_payment_gateway.py` (+6 tests), `PROGRESS.md` / `specs/phase-5-roadmap-deferred.md`
(doc only, excluded).

## The change

`confirm_payment` was a trusting pass-through (`gateway_ref = f"MOCK-{name}"`). Now it dispatches on
`pay.gateway` to a strategy and stores the verifier's return as `gateway_ref`:

```python
_assert_confirmable(pay, order)
pay.gateway_ref = gateway_for(pay).verify(pay, {"razorpay_payment_id": ..., "razorpay_signature": ...})
pay.status = "Success"; pay.paid_on = now_datetime(); pay.save(...)
order.sync_status("Confirmed", ...)
```

`MockGateway.verify` always accepts (`MOCK-<name>`). `RazorpayGateway.verify` recomputes
`hmac_sha256(f"{gateway_order_id}|{payment_id}", secret).hexdigest()` and `compare_digest`s it
against the callback signature.

## Verification done

- **Tests:** `run-tests --module apna_slot.tests.test_payment_gateway` → **6/6 green**. Full app
  `run-tests --app apna_slot` → **68/68 green** — no regression. Both claims in the commit confirmed.
- **Signature scheme matches Razorpay:** body is `razorpay_order_id + "|" + razorpay_payment_id`
  signed HMAC-SHA256 hex — the exact scheme Razorpay's `verify_payment_signature` uses. Order of the
  two ids is correct.
- **Order-id is server-side, not client-trusted:** `verify` uses the **stored**
  `pay.gateway_order_id`, not a `razorpay_order_id` from the callback. So a valid signature for some
  *other* order can't confirm this one — the payment is bound to the server's order. Stronger than
  the naive "trust all three callback fields" pattern.
- **Fails closed / no partial state:** `verify` runs **after** `_assert_confirmable` and **before**
  any DB write. A tampered/missing/unconfigured throw exits before `pay.save`, so pay stays Pending
  and order stays Held (the Frappe request txn also rolls back). `test_razorpay_tampered_signature_rejected`
  asserts exactly this (order Held, pay Pending after the throw). Non-vacuous.
- **Constant-time compare:** `hmac.compare_digest(expected, signature)` — no timing side-channel on
  the signature check.
- **Replay/duplicate:** handled by the pre-existing `_assert_confirmable` (`pay.status != "Pending"
  → throw`); after one success the row is `Success`, so a replayed callback rejects.
  `test_razorpay_duplicate_callback_is_rejected` proves it.
- **Backward-compatible:** the two new params are optional kwargs; `_create_payment` still defaults
  `gateway="Mock"`; Mock always accepts → the existing hold→pay→confirm flow, the frontend mock
  button, and all prior tests are unchanged. `MockGateway` is also the `.get(..., MockGateway)`
  fallback for any unknown gateway value.
- **Secret handling:** read from `frappe.conf` (site config), never persisted to a doc or logged;
  `_razorpay_secret` throws if unset. `gateway_order_id` field exists in DB (tests' `db.set_value`
  on it would have errored otherwise → migration applied).
- **Tests non-vacuous:** all 6 exercise real paths — mock confirm, valid→Confirmed +
  `gateway_ref=="pay_123"`, tampered→reject+state-unchanged, missing params→reject, duplicate→reject,
  unconfigured secret→reject. A reverted verify (trust-all) would fail the tampered/missing/duplicate
  assertions.

## Findings (non-blocking)

### 1. 🟠 MEDIUM (scoping, documented) — the seam does not yet close the trusting-confirm hole in prod
The **default** gateway is still `Mock`, which always accepts. So in production today
`confirm_payment(payment)` still drives any Held order to Confirmed with no real payment — the
guest-endpoint trust gap is unchanged. This commit only builds the *seam*; flipping the default to
Razorpay + the Orders-API `create_order` at hold time are **explicitly deferred** (need real keys).
Correct as a tracer-bullet slice and clearly documented in PROGRESS/spec — flagging only so the
"real payment gateway" phase is not read as *done*. No action this commit.

### 2. 🔵 NIT — `gateway_order_id` unset when Razorpay is flipped on
`_create_payment` never populates `gateway_order_id` (deferred `create_order`). If the default is
flipped to Razorpay before that lands, `verify` would sign over `"None|<payment_id>"` and every real
callback would fail closed (reject, never confirm — safe, but a hard outage). The next widening must
set `gateway_order_id` at hold time; worth a guard/assert then. Latent, cannot fire this slice.

### 3. 🔵 NIT — custom HMAC vs. the bench's `payments`/`razorpay_frappe` app
The verify re-implements Razorpay's signature check instead of reusing the existing app's
`verify_payment_signature` (mild deviation from the reuse guideline). Justified for a keyless seam
without installing/configuring an external app, and documented. Revisit when the real app is wired.

### 4. 🔵 NIT — non-ASCII signature 500s instead of clean reject
`hmac.compare_digest` on two `str` raises `TypeError` if the incoming signature carries non-ASCII
chars, so a crafted non-hex signature 500s rather than throwing the clean "verification failed"
ValidationError. Still **fails closed** (order never confirmed); purely a tidy-error nit.

## New defects introduced

None blocking. Items above are one documented scoping note + 3 NITs. No regression (68/68), no
double-confirm, no crash on the happy/mock path, and the once-only Held→Confirmed guarantee +
`_assert_confirmable` gate are intact.

## Verdict

Clean, minimal, correctly-ordered security seam. Signature scheme matches Razorpay, the order-id is
bound server-side, verification fails closed before any state change, replay is covered by the
existing gate, and Mock-default keeps the whole prior flow and test suite green. Tests are
non-vacuous and pin the exact reject paths. The only thing to keep visible is #1 — this is the seam,
not the live cutover. **Approved.**

---

# QA Verification — Phase 5.3 NIT Fix Commit `e757f61`

**Commit:** `e757f61` — fix: skip dark-gateway signal for phone-less confirmation SMS
**Reviewer:** Senior QA
**Date:** 2026-07-08
**Status:** ✅ PASS — the NIT flagged in the `98fd3da` review is genuinely fixed; no regression. Ship.

---

## Scope reviewed

Only the last commit `e757f61`: `apna_slot/notifications.py` (1-line change in `send_confirmation_sms`
— build messages before probing the gateway), `tests/test_notifications.py` (+1 test), `PROGRESS.md`
(doc). `scripts/REVIEWS.md` excluded.

## The change

```python
def send_confirmation_sms(order_doc, lines=None):
	messages = build_confirmation_messages(order_doc, lines)
	if not messages or not _sms_configured():
		return
	for message in messages:
		_deliver(send_sms, message, order_doc.name, "SMS")
```

Messages built **first**; `not messages or not _sms_configured()` short-circuits on `or`, so a
phone-less order (`build_confirmation_messages → []`) returns on the empty list and **never calls
`_sms_configured()`** → no dark-gateway `Error Log`. Exactly the NIT from the `98fd3da` review.

## Verification done

- **Tests:** `run-tests --module apna_slot.tests.test_notifications` → **8/8 green**. Full app
  `run-tests --app apna_slot` → **62/62 green** — no regression.
- **Short-circuit correct:** `not` binds tighter than `or` → `(not messages) or (not _sms_configured())`.
  Phone absent → `messages == []` → `not messages` True → gate never evaluated. Phone present →
  `not messages` False → gate evaluated → unconfigured logs+returns, configured delivers. Real-SMS
  path behavior identical to before.
- **New test non-vacuous:** `test_no_phone_never_touches_gateway_gate` nulls the phone, patches
  `_sms_configured` (bare mock), asserts `gate.assert_not_called()`. Revert the fix (gate first) and
  the gate **would** be called → test fails. Tight guard on the exact regression. The two pre-existing
  gate tests still pass with phone present (fixture `customer()` carries `phone="9999999999"`):
  `test_sms_skipped_when_gateway_unconfigured` (gate→False, `send` not called) and
  `test_sms_outage_never_raises` (gate→True, `_deliver` swallows).
- **No new failure surface:** building messages before gating adds one `get_cached_doc("Venue")` on
  the unconfigured-with-phone path — but `send_confirmations` always runs the **email** builder first,
  which already fetches that same cached Venue unconditionally. So SMS-first-build exposes no new
  raise path; `send_confirmation_sms` remains as safe as before. Cost is a cached fetch on a bg job —
  negligible.
- **NIT intent preserved:** phone-**present** orders on an unconfigured gateway still log one
  "gateway dark" signal each (a real SMS would be dropped — operator should know). Only the
  phone-**less** churn is killed. Correct scoping of the fix.

## New defects introduced

None. Minimal, correct, well-tested one-liner. No blocking, LOW, or NIT items.

## Verdict

Clean resolution of the sole open NIT from the `98fd3da` review. Short-circuit is correctly ordered,
the new test pins the exact behavior, no regression (62/62), no new exception surface, and the
once-only Held→Confirmed guarantee and best-effort dispatch are untouched. **Approved.**

---

# QA Verification — Phase 5.3 Fix Commit `98fd3da`

**Commit:** `98fd3da` — fix: resolve Phase 5.3 QA review findings
**Reviewer:** Senior QA
**Date:** 2026-07-08
**Status:** ✅ PASS — all 4 findings verified fixed; no regression. The one NIT is now resolved
(see Resolution below). Ship.

---

## Scope reviewed

Only the last commit `98fd3da`: `apna_slot/notifications.py` (new `_sms_configured` gate, `lines=`
threaded through `send_confirmations` → both channel builders, `success_msg=False`, phone strip),
`tests/test_notifications.py` (+1 test, `_sms_configured` patch on the outage test), `PROGRESS.md`,
`scripts/REVIEWS.md` (doc only, excluded).

## Verification done

- **Tests:** `run-tests --module apna_slot.tests.test_notifications` → **7/7 green**. Full app
  `run-tests --app apna_slot` → **61/61 green** — no regression.
- **Gateway guard mirrors reality:** `_sms_configured` checks
  `frappe.db.get_single_value("SMS Settings", "sms_gateway_url")` — the **exact same** condition
  `send_sms` itself uses to decide send-vs-noop (`sms_settings.py:87`). So the guard is true iff a
  real send would happen; no drift between guard and gateway. `sms_gateway_url` is a real field
  (`sms_settings.py:25`), SMS Settings is a Single → `get_single_value` correct.
- **`success_msg` honored:** `send_via_gateway` only fires the "SMS sent successfully" msgprint under
  `if arg.get("success_msg")` (`sms_settings.py:115`), so `success_msg=False` suppresses it. Payload
  kwargs still match `send_sms(receiver_list, msg, sender_name="", success_msg=True)`.
- **Tests non-vacuous:** `test_sms_outage_never_raises` now patches `_sms_configured→True`, else the
  new gate would short-circuit before `send_sms` in the (unconfigured) test env and the outage test
  would go vacuous — correctly guarded. New `test_sms_skipped_when_gateway_unconfigured` patches
  `→False` and asserts `send_sms.assert_not_called()`. `test_no_sms_without_phone` hits
  `build_confirmation_messages` directly (ungated) → `[]`. All exercise real paths.

## Finding-by-finding

- **#1 silent-dark SMS** ✅ — `send_confirmation_sms` short-circuits through `_sms_configured()`;
  unconfigured gateway `log_error`s once and returns instead of handing a doomed payload to
  `send_sms` that silently no-ops. Operator now gets a signal. Verified by the new skip test.
- **#2 double `_slot_lines` + wasted N+1** ✅ — `send_confirmations` builds `_slot_lines(order_doc)`
  **once** (`notifications.py:33`) and passes it into both builders; each builder keeps a
  `lines=None → _slot_lines(...)` fallback so single-arg unit calls still work. The rows and their
  `resource_name` N+1 fetch once per confirmed order, not twice. Grep confirms no other `_slot_lines`
  caller re-fetches on the fan-out path.
- **#3 `success_msg=True` noise** ✅ — payload carries `success_msg=False` (`notifications.py:89`);
  verified suppresses the msgprint at `sms_settings.py:115`.
- **#4 whitespace phone** ✅ — `phone = (order_doc.customer_phone or "").strip()` before the guard;
  `"   "` → `[]`, never reaches `validate_receiver_nos`. `receiver_list` also now carries the
  stripped value.

## New defects introduced

None blocking. One NIT:

### 🔵 NIT — `_sms_configured()` gate runs before the phone-guard → over-eager Error Log churn
`send_confirmation_sms` checks `_sms_configured()` **before** `build_confirmation_messages` (which
holds the no-phone guard). So on a fresh **unconfigured** install, **every** confirmed order writes
one `Error Log` — including guest/phone-less orders where no SMS would ever be sent. The signal
fires on "gateway dark," not on "a real SMS was dropped." Behaviorally safe (booking unaffected,
nothing sent), but a busy marketplace on the default install accretes one identical Error Log per
confirmation. **Fix (optional):** only signal when a phone is actually present (build/guard first,
gate second), or throttle the log. Observability polish, not a defect.

## Resolution (NIT fixed)

`send_confirmation_sms` now builds the messages **first** and only calls `_sms_configured()` when at
least one message exists (`if not messages or not _sms_configured(): return`). A phone-less order
short-circuits on the empty message list before ever probing the gateway, so the dark-gateway signal
fires only when a real SMS would have been dropped — no more one-Error-Log-per-confirmation churn on
guest/phone-less orders. New `test_no_phone_never_touches_gateway_gate` asserts `_sms_configured` is
not called when the phone is absent. 8/8 `test_notifications` green, full app **62/62** green.

## Verdict

Clean resolution commit. All 4 Phase 5.3 findings genuinely fixed — verified by tests, live source
audit of `send_sms`/`send_via_gateway`, and the guard-mirrors-gateway proof. Tests are non-vacuous
and the outage test was correctly re-armed against the new gate. No regression (61/61), no security
or correctness defect, once-only Held→Confirmed guarantee untouched. The single new item is a NIT —
the dark-gateway signal over-fires on phone-less orders. **Approved.**

---

# QA Review — Phase 5.3 SMS Confirmation Channel

**Commit:** `25e3b1a` — feat: implement Phase 5.3 SMS confirmation channel
**Reviewer:** Senior QA
**Date:** 2026-07-08
**Status:** ✅ DONE — shipped; all 4 findings resolved in follow-up (see Resolution).

---

## Scope reviewed

Only the last commit `25e3b1a`: `apna_slot/notifications.py` (channel fan-out: `send_confirmations`
→ `send_confirmation_emails` + `send_confirmation_sms`, best-effort `_deliver`, new pure
`build_confirmation_messages` / `_confirmation_sms`), `tests/test_notifications.py` (3 new tests +
spy renames), `PROGRESS.md`, `specs/phase-5-roadmap-deferred.md` (doc/status only).

## Verification done

- **Tests:** `run-tests --module apna_slot.tests.test_notifications` → **6/6 green** (4 email + 3 SMS,
  minus 1 recount — module runs 6). Full app `run-tests --app apna_slot` → **60/60 green** — no regression.
- **`send_sms` contract:** verified against source
  (`frappe/core/doctype/sms_settings/sms_settings.py:67`) —
  `send_sms(receiver_list, msg, sender_name="", success_msg=True)`. The payload passes exactly
  `receiver_list` + `msg` — kwargs match. Standard-API reuse, no bespoke gateway. Correct.
- **Field audit:** `Booking Order` has `customer_phone` (Data), `total_amount` (Currency),
  `venue` (Link), `customer_email`; `Venue.venue_name` exists; `_slot_lines` sets `.start`/`.end`
  so `_confirmation_sms`'s `first.start` / `first.booking_date` resolve. All fields real.
- **Tests are non-vacuous:** `fixtures.customer()` returns `phone="9999999999"`, mapped to
  `order.customer_phone` in `public.py:383`. So `test_sms_built_for_customer_with_phone` returns a
  real 1-message list, and `test_sms_outage_never_raises` actually reaches `_deliver(send_sms, …)`
  (phone present → loop body runs → patched `send_sms` raises → `_deliver` swallows). Neither passes
  trivially. `test_no_sms_without_phone` nulls the phone → `[]`. All three exercise the real path.
- **Idempotency:** `_confirmed_transition` + single `enqueue` are unchanged; SMS rides the same
  Held→Confirmed edge as email. No double-send introduced. `hooks.py` doc_event target
  (`on_booking_order_update`) unchanged — only the enqueued function name moved.

## What is correct

- Best-effort per-channel dispatch: `_deliver` wraps each send in `try/except → log_error`, so an
  email **or** SMS gateway outage never fails an already-paid booking. `test_sms_outage_never_raises`
  proves the SMS half; the email half is the proven Phase 4 behavior, now shared through one helper.
- `build_confirmation_messages` is pure/testable and mirrors `build_confirmation_emails`: one
  customer SMS per order, skipped when no phone on file. Clean OO/reuse shape.
- No new security surface: bg job, self-scoped to the order's own `customer_phone`; SMS text leaks
  nothing the customer doesn't already own.

---

## Findings (all non-blocking)

### 1. 🟡 LOW — Unconfigured SMS Settings silently no-ops (and the commit's "caught by `_deliver`" claim is wrong)
`send_sms` (`sms_settings.py:87-90`) does **not raise** when `sms_gateway_url` is unset — it calls
`msgprint("Please Update SMS Settings")` and returns `None`. So on a fresh install (the default
state) every confirmation "sends" an SMS that goes nowhere, with **no exception, no `log_error`, no
observability**. The PROGRESS/spec deviation note "(unconfigured → caught by `_deliver`)" is
inaccurate: `_deliver`'s `except` never fires for the unconfigured case; the msgprint is discarded
in the background job. Behaviorally safe (nothing fails), but an operator gets zero signal that SMS
is silently dark. **Fix:** either short-circuit when SMS Settings is unconfigured (skip the send +
log once), or correct the note. Doc/observability, not a crash.

### 2. 🟡 LOW — `_slot_lines` recomputed per channel, and its N+1 `resource_name` lookups are wasted for SMS
`send_confirmations` builds emails then messages; each builder calls `_slot_lines(order_doc)`
independently, so the same rows are fetched **twice** per confirmed order. Worse, `_slot_lines`
resolves `resource_name` via a per-line `frappe.db.get_value("Venue Resource", …)` (N+1) — the SMS
text uses only `len(lines)`, `first.booking_date`, and `first.start`, so **every resource_name
lookup on the SMS path is discarded**. Bounded per-order (few slots) and off the request path (bg
job), so low blast radius — but it's the exact N+1 shape flagged in 5.1 #1 / 5.2 #2. **Fix:** build
lines once in `send_confirmations` and pass them into both channel builders.

### 3. 🔵 NIT — `send_sms` called with default `success_msg=True`
On a successful send, `send_via_gateway` fires `frappe.msgprint("SMS sent successfully")` inside the
background job — harmless (buffered/discarded) but noise. **Fix:** pass `success_msg=False`.

### 4. 🔵 NIT — Whitespace-only phone slips the guard
`if not order_doc.customer_phone` catches `None`/`""` but not `"   "`; a malformed phone reaches
`validate_receiver_nos`, which `throw`s → caught + logged by `_deliver` as a "confirmation SMS
failed" error. Benign (booking unaffected) but logs a spurious error. **Fix:** strip before the guard.

---

## New defects introduced

None blocking. The four items above are LOW/NIT. No regression (60/60), no security or correctness
defect, no double-send, no crash path on the confirmation flow.

## Verdict

Clean thinnest-slice widening. Confirmations now fan email + SMS over one best-effort dispatcher;
the once-only Held→Confirmed guarantee is preserved; the new `build_confirmation_messages` is pure
and genuinely tested (all 3 SMS tests exercise real paths). The only item worth acting on is #1 —
silent-dark SMS on the default unconfigured install has zero operator signal, and the deviation note
overstates the safety net. Everything else is efficiency/noise. **Approved.**

---

## Resolution (all findings fixed)

- **#1** — `send_confirmation_sms` now short-circuits through `_sms_configured()`: when SMS Settings
  has no `sms_gateway_url` it `log_error`s once ("SMS gateway not configured — confirmation SMS
  skipped") and returns, instead of building/dispatching messages that `send_sms` silently drops.
  The operator now gets a signal on a dark gateway. New `test_sms_skipped_when_gateway_unconfigured`
  proves `send_sms` is not called; `test_sms_outage_never_raises` gains a `_sms_configured→True`
  patch so it still reaches `_deliver` (would otherwise go vacuous).
- **#2** — `send_confirmations` builds `_slot_lines(order_doc)` **once** and passes the list into
  both `build_confirmation_emails(order_doc, lines)` and `build_confirmation_messages(order_doc,
  lines)` (both gained an optional `lines=None` fallback, keeping the unit tests' single-arg calls
  working). The rows — and their `resource_name` N+1 — are now fetched once per confirmed order, not
  twice.
- **#3** — the SMS payload carries `success_msg=False`, so a successful send no longer fires
  `frappe.msgprint("SMS sent successfully")` inside the background job.
- **#4** — `build_confirmation_messages` strips the phone before the guard
  (`(order_doc.customer_phone or "").strip()`), so a whitespace-only phone yields `[]` instead of
  reaching `validate_receiver_nos` and logging a spurious "confirmation SMS failed" error.

7/7 `test_notifications` green (added the skip test), full app **61/61** green — no regression.

---

# QA Verification — Phase 5.2 Fix Commit `b2c134a`

**Commit:** `b2c134a` — fix: resolve Phase 5.2 QA review findings
**Reviewer:** Senior QA
**Date:** 2026-07-08
**Status:** ✅ PASS — all 6 findings verified fixed; no regression; no new defect. Ship.

---

## Scope reviewed

Only the last commit `b2c134a`: `api/customer.py` (batching + `_first_slot` fallback + drop
`confirmed_on`), `hooks.py` (`/my` rule), `frontend/src/pages/Browse.vue`, `Confirmation.vue`,
`MyBookings.vue`, `router.js` (`/my` redirect). REVIEWS.md doc change excluded.

## Verification done

- **Tests:** `run-tests --module apna_slot.tests.test_customer_api` → **4/4 green**. Full app
  `run-tests --app apna_slot` → **57/57 green** — no regression.
- **Frontend:** `vite build` → clean, all touched pages compile (Browse, Confirmation, MyBookings).
- **Int/str key audit (the batching risk):** verified naming empirically —
  `Venue.name` is **int** (autoincrement, `384`) but the link `Booking Order.venue` returns **str**;
  `_venue_cards` normalizes **both sides** with `str()` → keys match. `Booking Order.name` is **str**
  (naming_series `BKO-…`) and `Booking.order` link is **str** → order-grouping keys match with **no**
  normalization needed. `Venue Resource.name` is **str** (naming_series) and `Booking.resource` link
  is str → resource keys match. Normalization applied at exactly the one int-named entity; correct.
- **Test coverage of the risk:** `test_lines_carry_venue_and_resource` asserts `order["venue"]["slug"]`
  and `order["lines"][0]["resource_name"]` — a key mismatch would null the venue/lines and fail. Passes.
- **Imports:** `Browse.vue` imports `loadSession, session` from `../publisher` — both exported;
  `session.authenticated` exists. Valid.

## Finding-by-finding

- **#1 UI entry points** ✅ — Browse header `router-link` gated by `v-if="session.authenticated"`
  (`loadSession()` on mount); Confirmation link gated by `v-if="order.has_account"`. Story now navigable.
- **#2 N+1 removed** ✅ — per-order/per-line queries replaced by 3 bulk `get_all(... "in" ...)`
  (`_venue_cards`, `_lines_by_order`, `_resource_names`), all empty-input guarded; `limit=ORDER_LIMIT (100)`.
- **#3 line-less order** ✅ — `_first_slot(order, fallback)` returns `min(slots) if slots else fallback`;
  both call sites pass `now`. Only 2 callers (grep-confirmed). No `min([])` 500.
- **#4 error state** ✅ — `MyBookings.vue` adds `catch → error.value=true` + red error block.
- **#5 dead field** ✅ — `confirmed_on` dropped from the order `fields` list.
- **#6 `/my` route** ✅ — `hooks.py` adds `{"from_route": "/my", "to_route": "v"}`; vue-router adds
  `/my → /my/bookings` redirect (exact path, order-independent). Bare `/my` no longer 404s.

## New defects introduced

None blocking. Minor nits only: `Browse.vue` `loadSession()` is not awaited, so the "My bookings"
link flashes in after the session resolves (cosmetic); `venues.get(str(order.venue))` yields `None`
for a venue-less/deleted-venue order (pre-existing edge, not introduced by this commit).

## Verdict

Clean resolution commit. All 6 findings genuinely fixed — verified by tests, live type audit, and
build. The int/str normalization is placed precisely where it's needed and nowhere it isn't. No
regression (57/57), no security or correctness defect. **Approved.**

---

# QA Review — Phase 5.2 Customer "My Bookings"

**Commit:** `a5e98e1` — feat: implement Phase 5.2 customer "My Bookings"
**Reviewer:** Senior QA
**Date:** 2026-07-08
**Status:** ✅ DONE — shipped; all 6 findings resolved in follow-up (see Resolution).

---

## Scope reviewed

`apna_slot/api/customer.py` (`get_my_bookings`, `_my_confirmed_orders`, `_venue_card`,
`_order_lines`, `_split_by_time`, `_is_upcoming`, `_first_slot`, `_slot_datetime`),
`hooks.py` (`/my/<path>` website route rule), `tests/test_customer_api.py` (4 new tests),
`frontend/src/customer.js`, `frontend/src/pages/MyBookings.vue`, `frontend/src/pages/MyShell.vue`,
`frontend/src/router.js`.

## Verification done

- **Unit/integration:** `run-tests --module apna_slot.tests.test_customer_api` → **4/4 green**.
  Full app suite `run-tests --app apna_slot` → **57/57 green** — no regression. Confirms commit claims.
- **Scoping proof:** `customer` is `Link → User`; Booking Order read perms are System Manager +
  Venue Publisher only. `frappe.get_all` ignores permissions by default, so the guard rests
  **entirely** on the explicit `filters={"customer": frappe.session.user}` — verified correct. The
  commit message's "ignore_permissions" wording is effectively accurate (get_all implies it).
- **Isolation:** `test_cross_customer_isolation` — bob sees only his 1 upcoming (0 past), never
  alice's 1+1. A broken filter would surface 2 upcoming / 1 past. Leak caught by count.
- **Guest:** `test_guest_is_rejected` → `frappe.PermissionError`. Confirmed.
- **Datetime split:** `_slot_datetime` builds naive local datetime from `booking_date`+`start_time`,
  compared to `now_datetime()` (both system-tz naive) — consistent. `end_time` is auto-set by
  `Booking.validate`, so fixtures/UI carry it (no "null" render).

## What is correct

- Own-data-only guard is sound: explicit `customer` filter + auth gate; no injection (dict filter
  is parameterized); guest thrown before any query.
- `_order_lines` / `_venue_card` trust the already-scoped `order.name` — safe (venue is public data).
- Frontend `clockTime`/`money` handle the API payload; `session.fullName || session.user` falls back
  cleanly. `customerGuard` mirrors the proven `manageGuard` login-redirect pattern.
- `/my/bookings` deep-link/refresh works — `/my/<path>` rule serves the SPA.
- Confirmed-only + upcoming/past split by first slot is coherent for the slice.

---

## Findings (all non-blocking)

### 1. 🟠 MEDIUM — Shipped page has zero UI entry points (user story unreachable)
`grep` for `my/bookings` / `MyBookings` across `frontend/src` finds **no `router-link`** anywhere
outside the route def. `MyShell.vue` header links only to `/`. Browse header and the post-booking
`Confirmation.vue` never link to it. So "a logged-in customer views their bookings" is only reachable
by hand-typing the URL — the shipped user story isn't actually navigable in the product.
**Fix:** add one link (Browse header when authenticated, and/or a "View my bookings" link on the
confirmation page). Likely a deliberate "thinnest slice" deferral, but it's a one-line follow-up.

### 2. 🟡 LOW/MEDIUM — N+1 query pattern reintroduced (the exact smell 5.1 finding #1 just fixed)
`customer.py:29,37,43` — `_my_confirmed_orders` runs one `_venue_card` **per order** + one
`_order_lines` **per order** + one `get_value("resource_name")` **per line**, and there is **no
limit/pagination** on the customer's orders. Lower blast radius than 5.1's guest search (auth-gated,
self-scoped, bounded by one customer's history) — but it grows with booking history and reloads
every order on each visit, and it's the same pattern the team just grouped away in 5.1.
**Fix:** batch venue + resource_name lookups (single `get_all` with `IN`), add a `limit` when history widens.

### 3. 🟡 LOW — `_first_slot` crashes on a line-less order
`customer.py:64` — `min(_slot_datetime(line) for line in order["lines"])` raises `ValueError` on an
empty `lines`, 500-ing the whole endpoint. `_is_upcoming` tolerates it (`any([])` → past), but the
sort key does not. A Confirmed order normally has ≥1 line, so this needs data inconsistency to fire —
still unguarded. **Fix:** skip/park orders with no lines, or default the sort key.

### 4. 🟡 LOW — API error is swallowed into the empty state
`MyBookings.vue:14` — `onMounted` uses `try/finally` with **no `catch`**. A mid-session failure
(e.g. session expired after guard passed) leaves `data` at `{upcoming:[],past:[]}`, so the UI shows
"No upcoming bookings yet." — masking the error as an empty account. **Fix:** add `catch` → error state.

### 5. 🔵 NIT — `confirmed_on` selected but never used
`customer.py:27` — fetched into every order payload; neither the API nor `MyBookings.vue` reads it.
Dead field. **Fix:** drop it, or render it.

### 6. 🔵 NIT — `/my` (bare) has no route or rule
`hooks.py` adds only `/my/<path>` (manage got both `/manage` **and** `/manage/<path>`); vue-router
has only `/my/bookings`. Visiting `/my` 404s. Not linked, so harmless — just inconsistent.

---

## Verdict

Thinnest-slice goal met on the backend and page: scoping is correct, guest is rejected, cross-customer
isolation holds, 57/57 tests green. No security, data-leak, or correctness defect blocks shipping.
The one finding worth acting on before calling the *user story* done is #1 — the feature exists but is
undiscoverable in the UI. #2 (N+1) should be batched when the order list widens, consistent with the
5.1 fix. Everything else is LOW/nit.

---

## Resolution (all findings fixed)

- **#1** — added UI entry points: `Browse.vue` header shows a **"My bookings"** link when
  `session.authenticated` (loads session on mount), and `Confirmation.vue` shows a **"View my
  bookings"** link once the account is linked. The user story is now navigable in-product.
- **#2** — `_my_confirmed_orders` no longer runs per-order/per-line queries. It batches into three
  bulk `get_all(... "in" ...)` calls — `_venue_cards`, `_lines_by_order`, `_resource_names` — and
  adds `limit=ORDER_LIMIT (100)`. No N+1; bounded page. (Venue `name` is int but the Booking Order
  `venue` link comes back as a string, so card keys are normalized with `str()`.)
- **#3** — `_first_slot(order, fallback)` returns `min(slots) if slots else fallback` (the `now`
  from `_split_by_time`), so a line-less order no longer 500s the endpoint on `min([])`.
- **#4** — `MyBookings.vue` `onMounted` gains a `catch` that sets an `error` flag; a load failure now
  renders a red "Could not load your bookings" state instead of masquerading as an empty account.
- **#5** — dropped the unused `confirmed_on` from the order payload.
- **#6** — added `{"from_route": "/my", "to_route": "v"}` in `hooks.py` and a `/my → /my/bookings`
  vue-router redirect; visiting bare `/my` no longer 404s.

4/4 `test_customer_api` green, full app 57/57 green, frontend rebuilt.

---

---

# QA Review — Phase 5.1 Marketplace Browse & Search

**Commit:** `fef8124` — feat: implement Phase 5.1 marketplace browse & search
**Reviewer:** Senior QA
**Date:** 2026-07-08
**Status:** ✅ DONE — shipped; all 4 findings resolved in follow-up `fef8124`+ (see Resolution)

---

## Scope reviewed

`apna_slot/api/public.py` (`search_venues`, `_text_filters`, `_venue_card`, `list_cities`),
`hooks.py` (`home_page = "v"`), `test_public_api.py` (4 new tests),
`frontend/src/pages/Browse.vue`, `frontend/src/pages/browse/VenueCard.vue`, `router.js`.

## Verification done

- **Unit/integration:** `bench run-tests --module apna_slot.tests.test_public_api` → **9/9 green** (4 new).
- **Live API:** `list_cities` → `["Bengaluru","Jagdalpur","Mumbai"]`; `search_venues` returns
  Published-only card payloads with `avg_rating`/`review_count`, **no `publisher` / draft leak**.
- **Home page:** `/` serves the SPA (title `ApnaSlot`, `#app`, frontend bundle) → HTTP 200.
  `/app` still 301→`/desk` for system users, so `home_page = "v"` does **not** break desk access.
- Draft-hidden, city-filter, and text-search paths all covered by tests + confirmed live.

## What is correct

- Published-only guard holds under text search: `filters={"status":"Published"}` AND `or_filters`
  combine as AND in Frappe, so `q` never surfaces drafts (test proves it).
- Card payload leaks nothing sensitive — no `publisher`, no draft fields.
- `like` value is parameterized by Frappe → no SQL injection via `q`.
- `list_cities` correctly excludes null/empty city (`["is","set"]`) and de-dupes.
- Frontend collapses empty `city`/`q` to `undefined` — no spurious empty-string filters.

---

## Findings (non-blocking)

### 1. 🟠 MEDIUM — N+1 review query + unbounded `page_length` (guest-facing amplification)
`public.py:106,116` — `search_venues` runs one `_review_summary` query **per venue** in the page,
and `page_length` has **no upper bound**. A guest can call
`search_venues(page_length=100000)` and force ~100k review queries in one request — a cheap DB
amplification / mild DoS vector on an `allow_guest` endpoint. `_review_summary` also fetches every
review row (name/comment/creation) per venue just to compute an average the card discards.
**Fix:** cap `page_length` (e.g. `min(int(page_length), 50)`); compute avg/count with a single
`GROUP BY` aggregate over all venues in the page instead of a per-venue call.

### 2. 🟠 MEDIUM — Search input has no debounce + stale-response race
`Browse.vue:19` — `watch([city, query], load)` fires `load()` on **every keystroke**, so typing
"mumbai" issues 6 requests (each triggering finding #1's N+1). Responses can also resolve
out of order — a slower earlier request can overwrite the latest results with stale data.
**Fix:** debounce the query watcher (~300ms) and guard against stale responses (drop a response
whose request is no longer the latest, e.g. a request token/sequence check).

### 3. 🟡 LOW — `page_length` is deprecated in `frappe.get_all`
`public.py:104` — test run emits `V17FrappeDeprecationWarning: The 'page_length' parameter is
deprecated. Use 'limit' instead.` Works today, breaks on v17.
**Fix:** rename to `limit` in the `get_all` call.

### 4. 🟡 LOW — `money()` ignores the card's `currency`
`VenueCard.vue` / `format.js:1` — card payload carries `currency`, but `money()` hardcodes `₹`.
Harmless while every venue is INR, but a non-INR venue would render the wrong symbol.
**Fix:** either drop `currency` from the card payload, or have `money()` honor it.

---

## Verdict

Thinnest-slice goal met: guest browse + city filter + text search are live, Published-only,
leak-free, tested, and confirmed end-to-end. No correctness or security defect blocks shipping.
Findings #1 and #2 (N+1 + unbounded page + no debounce) should be addressed when pagination/
filters widen in the next slice, since that is exactly when the query volume grows.

---

## Resolution (all findings fixed)

- **#1** — `search_venues` now caps `page_length` at `MAX_PAGE_LENGTH = 50` and replaces the
  per-venue `_review_summary` calls with one grouped query `_review_summaries` (`Avg`/`Count`
  `GROUP BY venue`). No more N+1 and no guest-facing amplification. Verified live:
  `_review_summaries(["274","275"])` → `{274: 4.0/1, 275: 4.5/2}` (matches the old per-venue path).
- **#2** — `Browse.vue` splits the watcher: `city` loads immediately, `query` is debounced 300ms.
  `load()` guards against stale responses via a monotonic `latest` token (out-of-order responses
  dropped).
- **#3** — `get_all` now passes `limit=` instead of the deprecated `page_length=`; the
  `V17FrappeDeprecationWarning` is gone from the test run.
- **#4** — dropped the unused `currency` field from the card payload (the card renders only
  `base_price` via `money()`), so no INR/non-INR symbol mismatch is possible.

9/9 `test_public_api` green after the changes; frontend rebuilt.
