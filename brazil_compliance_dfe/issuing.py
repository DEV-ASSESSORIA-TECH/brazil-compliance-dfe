"""Sending, query and cancellation of fiscal documents. The only module that calls the providers.

`issue` numbers the document and puts it in the queue. The queue is in the document, in `next_attempt_at`:
a background job, `process`, makes each attempt, and `enqueue_due` creates the jobs that are missing.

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
from frappe.desk.doctype.notification_log.notification_log import enqueue_create_notification
from frappe.translate import get_user_lang
from frappe.utils import now_datetime, strip_html

from brazil_compliance_dfe.files import attach_files
from brazil_compliance_dfe.providers import get_provider
from brazil_compliance_dfe.providers.base import AUTHORIZED, CANCELLED, NOT_FOUND, REJECTED, Answer, NoAnswer

DOCTYPE = "BR Fiscal Document"
# Limits of the reason in the official schemas.
MIN_REASON, MAX_REASON = 15, 255
# Attempts to save when the database chooses this transaction to end a deadlock. The provider is called once.
SAVE_ATTEMPTS = 8
# Minutes that a cancellation has to be answered before the queue queries it.
CANCELLATION_WAIT = 5
# Documents of one batch, and of one run of `enqueue_due`.
BATCH_SIZE = 500


@frappe.whitelist(methods=["POST"])
def issue(name: str) -> str:
	"""Put the document in the queue, with its number. A pending document is tried again now."""
	doc = load(name)
	if doc.status == "Pending":
		doc, _saved = save(doc, restart)
	else:
		doc, _saved = save(doc, lambda doc: doc.set_status("Pending"))
	enqueue_process(name)
	notify(_("The document is in the sending queue"), "blue")
	return doc.status


@frappe.whitelist(methods=["POST"])
def issue_many(names: list | str) -> dict:
	"""`issue` for each document. One that is refused does not stop the others."""
	names = frappe.parse_json(names)
	if len(names) > BATCH_SIZE:
		frappe.throw(_("Send up to {0} documents at a time").format(BATCH_SIZE))
	errors = {}
	for name in names:
		try:
			issue(name)
			frappe.db.commit()
		except (frappe.ValidationError, frappe.PermissionError, frappe.QueryDeadlockError) as error:
			frappe.db.rollback()
			errors[name] = strip_html(str(error)) or _("The document could not be sent")
	# The caller shows one message for all of them.
	frappe.clear_messages()
	return {"queued": len(names) - len(errors), "errors": errors}


def restart(doc) -> None:
	doc.schedule()
	doc.save_status()


def enqueue_process(name: str) -> None:
	frappe.enqueue(
		"brazil_compliance_dfe.issuing.process",
		queue="short",
		job_id=f"br-fiscal-document-{name}",
		deduplicate=True,
		enqueue_after_commit=True,
		name=name,
	)


def enqueue_due() -> None:
	"""Create the jobs of the documents whose next attempt is due. Runs every five minutes."""
	due = frappe.get_all(
		DOCTYPE,
		filters=[["next_attempt_at", "is", "set"], ["next_attempt_at", "<=", now_datetime()]],
		order_by="next_attempt_at",
		limit=BATCH_SIZE,
		pluck="name",
	)
	for name in due:
		enqueue_process(name)


def process(name: str) -> None:
	"""Background job: one attempt of a document in the queue. It owns the transaction."""
	lang = frappe.local.lang
	try:
		try:
			doc = attempt(name)
		except Exception as error:
			doc = record_failure(name, error)
		frappe.db.commit()
		if doc and doc.needs_attention:
			notify_sender(doc)
			frappe.db.commit()
	finally:
		frappe.local.lang = lang


def attempt(name: str):
	"""Returns the document, or None when there was nothing to do."""
	# The document is read as it is after the lock, not as it was when the job started.
	frappe.db.commit()
	doc = lock(name)
	if not doc.is_due():
		return None
	frappe.local.lang = get_user_lang(get_sender(doc))
	if doc.is_answer_missing():
		doc, status = ask(doc, get_provider(doc).query)
		if status != NOT_FOUND:
			return doc
	if doc.status != "Pending":
		return doc
	doc, saved = save(doc, lambda doc: doc.record_event("Sent"))
	return ask_after_commit(doc, get_provider(doc).issue) if saved else None


def record_failure(name: str, error: Exception):
	"""Schedule another attempt after an unexpected error. Its text goes only to the Error Log: it can have
	data of the request."""
	frappe.db.rollback()
	frappe.log_error(title="Fiscal document", reference_doctype=DOCTYPE, reference_name=name)
	frappe.db.commit()
	doc = lock(name)
	if not doc.is_due():
		return None
	message = _("Unexpected error: {0}. The details are in the Error Log.").format(type(error).__name__)

	def fail(doc):
		doc.postpone(message)
		doc.record_event("Failed", message=message)

	doc, saved = save(doc, fail)
	return doc if saved else None


def get_sender(doc) -> str:
	"""Who asked for the last sending or cancellation."""
	for row in reversed(doc.events):
		if row.event in ("Queued", "Cancellation Requested"):
			return row.user
	return doc.owner


def notify_sender(doc) -> None:
	sender = get_sender(doc)
	lang = get_user_lang(sender)
	# The subject is HTML, and the error can be a text of the provider.
	reason = frappe.utils.escape_html(doc.last_error or _(doc.status, lang))
	enqueue_create_notification(
		frappe.db.get_value("User", sender, "email"),
		{
			"type": "Alert",
			"document_type": DOCTYPE,
			"document_name": doc.name,
			"subject": _("The fiscal document {0} needs attention: {1}", lang).format(
				frappe.bold(doc.name), reason
			),
		},
	)


@frappe.whitelist(methods=["POST"])
def query(name: str) -> str:
	"""Ask the provider for the situation of a document that was sent."""
	doc = load(name)
	if doc.status not in ("Pending", "Authorized") and not doc.is_file_missing():
		frappe.throw(
			_("A document with status {0} is not queried").format(frappe.bold(_(doc.status))),
			title=_("Invalid Status"),
		)
	if doc.status == "Pending" and not doc.is_answer_missing():
		frappe.throw(_("The document is still in the queue"), title=_("Not Sent Yet"))
	needed_attention = doc.needs_attention
	doc, _status = ask(doc, get_provider(doc).query)
	if doc.needs_attention and not needed_attention and get_sender(doc) != frappe.session.user:
		# Who queries sees the answer. Who sent the document would not know.
		notify_sender(doc)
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
	if doc.is_answer_missing():
		# The previous request may have been accepted.
		doc, status = ask(doc, provider.query)
		if status != AUTHORIZED:
			return doc.status

	def request(doc):
		# If this request is lost, the queue queries the provider. It never asks for a cancellation.
		doc.schedule(minutes=CANCELLATION_WAIT)
		doc.record_event("Cancellation Requested", message=reason)

	doc, saved = save(doc, request)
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
		message = str(error) or _("The provider did not answer")

		def record_no_answer(doc):
			if doc.is_answer_missing():
				doc.postpone(message)
			doc.record_event("No Answer", message=message)

		doc, _saved = save(doc, record_no_answer)
		if doc.next_attempt_at:
			notify(_("The provider did not answer. The app will query it again."), "orange")
		else:
			notify(_("The provider did not answer. Try again later."), "orange")
		return doc, None
	doc, saved = save(doc, lambda doc: record_with_files(doc, answer))
	return doc, answer.status if saved else None


def record_with_files(doc, answer: Answer) -> None:
	"""Save the answer and its files together. Files that could not be saved ask for attention: a query
	brings them again."""
	attached, failed = attach_files(doc, answer)
	if attached and not doc.next_attempt_at:
		doc.settle()
	if doc.status != "Cancelled":
		record(doc, answer)
	elif attached and not failed:
		notify(_("The files were saved"), "green")
	elif not failed:
		notify(_("The provider did not return the missing files"), "orange")
	if failed:
		doc.settle(_("The files could not be saved. Query the document to try again."), needs_attention=True)
	if attached or failed:
		doc.save_status()


def record(doc, answer: Answer) -> None:
	details = {"code": answer.code, "message": answer.message}
	if answer.status == NOT_FOUND:
		if doc.status == "Pending":
			doc.record_event("Not Found", **details)
			notify(_("The provider did not receive the document. It can be sent again."), "orange")
		else:
			message = _("The provider did not find the document")
			doc.settle(message, needs_attention=True)
			doc.record_event("Not Found", code=answer.code, message=answer.message or message)
			notify(message, "red")
	elif answer.status == AUTHORIZED:
		if doc.status == "Pending":
			doc.set_status(
				"Authorized", access_key=answer.access_key, authorized_at=answer.authorized_at, **details
			)
		elif doc.is_answer_missing():
			message = _("The provider did not receive the cancellation. The document is still authorized.")
			doc.settle(message, needs_attention=True)
			doc.record_event("Not Found", message=message)
			notify(message, "orange")
			return
		notify(_("The document is authorized"), "green")
	elif answer.status == REJECTED:
		if doc.status == "Pending":
			doc.set_status("Rejected", **details)
			notify(_("The provider refused the document. See the events."), "red")
		else:
			doc.settle()
			doc.record_event("Cancellation Refused", **details)
			notify(_("The provider refused the cancellation. See the events."), "red")
	elif answer.status == CANCELLED:
		doc.set_status("Cancelled", **details)
		notify(_("The document is cancelled"), "green")
	else:
		raise ValueError(f"Unknown answer: {answer.status}")


def notify(message: str, indicator: str) -> None:
	frappe.msgprint(message, indicator=indicator, alert=True)
