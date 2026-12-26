"""Sending, query and cancellation of fiscal documents. The only module that calls the providers.

Every call has the same steps, so that a crash or a lost answer never issues a document twice:

1. what will be asked is saved and committed, with the number of the document;
2. the document row is locked again and the provider is called once;
3. the answer is saved. Without one, the document keeps its status, and the provider is queried before
   any new attempt."""

import random
import time
from collections.abc import Callable

import frappe
from frappe import _

from brazil_compliance_dfe.providers import get_provider
from brazil_compliance_dfe.providers.base import AUTHORIZED, CANCELLED, NOT_FOUND, REJECTED, Answer, NoAnswer

DOCTYPE = "BR Fiscal Document"
# Limits of the reason in the official schemas.
MIN_REASON, MAX_REASON = 15, 255
# Attempts to save when the database chooses this transaction to end a deadlock. The provider is called once.
SAVE_ATTEMPTS = 8


@frappe.whitelist(methods=["POST"])
def issue(name: str) -> str:
	"""Send the document, or send it again if the provider says that it did not receive it."""
	doc = load(name)
	if doc.status == "Pending":
		doc, status = ask(doc, get_provider(doc).query)
		if status != NOT_FOUND:
			return doc.status
		doc, saved = save(doc, lambda doc: doc.record_event("Sent"))
	else:
		doc, saved = save(doc, lambda doc: doc.set_status("Pending"))
	if saved:
		doc = ask_after_commit(doc, get_provider(doc).issue)
	return doc.status


@frappe.whitelist(methods=["POST"])
def query(name: str) -> str:
	"""Ask the provider for the situation of a document that was sent."""
	doc = load(name)
	if doc.status not in ("Pending", "Authorized"):
		frappe.throw(
			_("A document with status {0} is not queried").format(frappe.bold(_(doc.status))),
			title=_("Invalid Status"),
		)
	doc, _status = ask(doc, get_provider(doc).query)
	return doc.status


@frappe.whitelist(methods=["POST"])
def cancel(name: str, reason: str) -> str:
	"""Cancel an authorized document at the provider. The Sales Invoice does not change."""
	reason = " ".join((reason or "").split())
	if not MIN_REASON <= len(reason) <= MAX_REASON:
		frappe.throw(
			_("The reason must have from {0} to {1} characters").format(MIN_REASON, MAX_REASON),
			title=_("Invalid Reason"),
		)
	doc = load(name)
	if doc.status != "Authorized":
		frappe.throw(_("Only an authorized document is cancelled"), title=_("Invalid Status"))
	provider = get_provider(doc)
	if doc.events[-1].event in ("Cancellation Requested", "No Answer"):
		# The previous request may have been accepted.
		doc, status = ask(doc, provider.query)
		if status != AUTHORIZED:
			return doc.status
	doc, saved = save(doc, lambda doc: doc.record_event("Cancellation Requested", message=reason))
	if saved:
		doc = ask_after_commit(doc, lambda doc: provider.cancel(doc, reason))
	return doc.status


def load(name: str):
	# Before the lookup: without permission, an unknown name gives the same error as a known one.
	frappe.has_permission(DOCTYPE, "write", throw=True)
	doc = lock(name)
	doc.check_permission("write")
	if doc.direction != "Issued":
		frappe.throw(_("Only an issued document is sent to a provider"))
	if doc.status in ("Pending", "Authorized") and not doc.provider:
		frappe.throw(_("The document was not sent by a provider"))
	return doc


def lock(name: str):
	"""Lock only the row of the document. `get_doc(for_update=True)` also locks gaps of the child tables,
	which would stop other documents during the call to the provider."""
	frappe.db.get_value(DOCTYPE, name, "name", for_update=True)
	return frappe.get_doc(DOCTYPE, name)


def get_last_event(doc) -> str | None:
	return doc.events[-1].name if doc.events else None


def save(doc, change: Callable):
	"""Apply and save `change`, again if there is a deadlock. Returns the document and whether it was saved:
	a simultaneous request can change it before the next attempt."""
	last_event = get_last_event(doc)
	for attempt in range(1, SAVE_ATTEMPTS + 1):
		try:
			change(doc)
			return doc, True
		except frappe.QueryDeadlockError:
			# The database has already undone the transaction, and released the locks.
			frappe.db.rollback()
			if attempt == SAVE_ATTEMPTS:
				raise
			time.sleep(random.uniform(0, 0.05 * attempt))
			doc = lock(doc.name)
			if get_last_event(doc) != last_event:
				break
	return doc, False


def ask_after_commit(doc, call: Callable[..., Answer]):
	"""Commit what will be asked and call the provider with the document locked. Does not call it when a
	simultaneous request did so between the commit and the lock."""
	asked = get_last_event(doc)
	frappe.db.commit()
	doc = lock(doc.name)
	if get_last_event(doc) == asked:
		doc, _status = ask(doc, call)
	return doc


def ask(doc, call: Callable[..., Answer]) -> tuple:
	"""Make one call and save its answer. Returns the document and the status in the answer, or None
	without one or when a simultaneous request changed the document before the answer was saved."""
	try:
		answer = call(doc)
	except NoAnswer as error:
		message = str(error)
		doc, _saved = save(doc, lambda doc: doc.record_event("No Answer", message=message))
		notify(_("The provider did not answer. Query the document before trying again."), "orange")
		return doc, None
	doc, saved = save(doc, lambda doc: record(doc, answer))
	return doc, answer.status if saved else None


def record(doc, answer: Answer) -> None:
	details = {"code": answer.code, "message": answer.message}
	if answer.status == NOT_FOUND:
		doc.record_event("Not Found", **details)
		if doc.status == "Pending":
			notify(_("The provider did not receive the document. It can be sent again."), "orange")
		else:
			notify(_("The provider did not find the document"), "red")
	elif answer.status == AUTHORIZED:
		if doc.status == "Pending":
			doc.set_status(
				"Authorized", access_key=answer.access_key, authorized_at=answer.authorized_at, **details
			)
		notify(_("The document is authorized"), "green")
	elif answer.status == REJECTED:
		if doc.status == "Pending":
			doc.set_status("Rejected", **details)
			notify(_("The provider refused the document. See the events."), "red")
		else:
			doc.record_event("Cancellation Refused", **details)
			notify(_("The provider refused the cancellation. See the events."), "red")
	elif answer.status == CANCELLED:
		doc.set_status("Cancelled", **details)
		notify(_("The document is cancelled"), "green")
	else:
		raise ValueError(f"Unknown answer: {answer.status}")


def notify(message: str, indicator: str) -> None:
	frappe.msgprint(message, indicator=indicator, alert=True)
