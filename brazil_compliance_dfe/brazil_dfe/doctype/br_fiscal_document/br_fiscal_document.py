"""Fiscal document issued or received by a company, in no provider's format."""

import re

import frappe
from brazil_compliance.api import get_invoice_services, get_legal_name
from frappe import _
from frappe.core.doctype.version.version import get_diff
from frappe.model.document import Document
from frappe.utils import add_to_date, cint, flt, get_datetime, now_datetime, strip_html

from brazil_compliance_dfe.files import FILE_FIELDS
from brazil_compliance_dfe.numbering import clean_tax_id, get_numbering_key, get_settings
from brazil_compliance_dfe.providers import is_available

# Where each status can go. A rejected document is corrected and sent again as the same document.
TRANSITIONS = {
	"Draft": ("Pending",),
	"Pending": ("Authorized", "Rejected"),
	"Rejected": ("Pending",),
	"Authorized": ("Cancelled", "Replaced"),
	"Cancelled": (),
	"Replaced": (),
}
# Statuses in which the content can change: nothing is valid, or waiting for an answer, at the provider.
EDITABLE = ("Draft", "Rejected")
# Statuses that release the invoice for another document.
CLOSED = ("Cancelled", "Replaced")

# Fields that only `set_status` and `record_event` change.
NUMBER_FIELDS = {"series", "number", "numbering_key", "provider"}
QUEUE_FIELDS = {"attempts", "next_attempt_at", "needs_attention", "last_error"}
STATUS_FIELDS = {
	"status",
	"access_key",
	"authorized_at",
	"events",
	*NUMBER_FIELDS,
	*QUEUE_FIELDS,
	*FILE_FIELDS,
}
# Minutes until the next attempt, after each failure. After about a day, someone has to look at it.
RETRY_DELAYS = (1, 5, 15, 60, 360, 360, 360, 360)
# What a number belongs to: with another value, it would be a number of another sequence.
NUMBER_SCOPE = ("company", "document_type", "environment", "direction")

# Formats of the official schemas of the NFS-e 1.02, with room for the alphanumeric CNPJ.
NFE_KEY = re.compile(r"[0-9]{6}[0-9A-Z]{14}[0-9]{24}")
ACCESS_KEYS = {
	"NFS-e": re.compile(r"[0-9]{9}[0-9A-Z]{14}[0-9]{22}[0-9A-Z]{4}[0-9]"),
	"NF-e": NFE_KEY,
	"NFC-e": NFE_KEY,
}


class BRFiscalDocument(Document):
	def onload(self):
		"""Whether the form shows the buttons that talk to the provider."""
		self.set_onload("can_issue", self.direction == "Issued" and is_available(self))
		self.set_onload("can_query", self.can_be_queried())

	def set_status(
		self,
		status: str,
		*,
		code: str | None = None,
		message: str | None = None,
		access_key: str | None = None,
		authorized_at=None,
	) -> None:
		"""Move the document to `status`, record the event and save. The only way to change the status.

		`save` locks the row and refuses a copy older than the database: of two simultaneous calls,
		only one succeeds."""
		if status not in TRANSITIONS[self.status]:
			frappe.throw(
				_("A document with status {0} cannot change to {1}").format(
					frappe.bold(_(self.status)), frappe.bold(_(status))
				),
				title=_("Invalid Status"),
			)
		if status == "Pending":
			# Before the locks of `save`, so that simultaneous documents wait here instead of in a deadlock.
			get_settings(self, for_update=True)
		self.status = status
		if status == "Authorized":
			self.access_key = access_key
			self.authorized_at = authorized_at or now_datetime()
		if status == "Pending":
			self.schedule()
		else:
			self.settle(message if status == "Rejected" else None, needs_attention=status == "Rejected")
		self.add_event("Queued" if status == "Pending" else status, code, message)
		self.save_status()

	def record_event(self, event: str, code: str | None = None, message: str | None = None) -> None:
		"""Record what happened at the provider without changing the status, and save."""
		self.add_event(event, code, message)
		self.save_status()

	def schedule(self, minutes: int = 0) -> None:
		"""Put the document in the queue, with all the attempts ahead. The caller saves."""
		self.settle()
		self.next_attempt_at = add_to_date(now_datetime(), minutes=minutes)

	def postpone(self, error: str) -> None:
		"""Schedule the attempt after a failed one, or ask for attention after the last. The caller saves."""
		self.attempts = cint(self.attempts) + 1
		if self.attempts > len(RETRY_DELAYS):
			self.next_attempt_at, self.needs_attention = None, 1
		else:
			self.next_attempt_at = add_to_date(now_datetime(), minutes=RETRY_DELAYS[self.attempts - 1])
		self.last_error = error

	def settle(self, error: str | None = None, needs_attention: bool = False) -> None:
		"""Take the document out of the queue. The caller saves."""
		self.update(
			{
				"attempts": 0,
				"next_attempt_at": None,
				"needs_attention": cint(needs_attention),
				"last_error": error,
			}
		)

	def is_due(self) -> bool:
		return bool(self.next_attempt_at) and get_datetime(self.next_attempt_at) <= now_datetime()

	def is_answer_missing(self) -> bool:
		"""Whether the provider may have received a sending or a cancellation that has no answer. Then it
		is queried before anything else. A document that only waits in the queue was never sent."""
		for row in reversed(self.events):
			if row.event not in ("No Answer", "Failed"):
				return row.event in ("Sent", "Cancellation Requested")
		return False

	def is_file_missing(self) -> bool:
		"""Whether a cancelled document lacks one of its XML, which a query can still bring."""
		return self.status == "Cancelled" and not (self.xml_file and self.cancellation_xml_file)

	def can_be_queried(self) -> bool:
		return self.status == "Authorized" or self.is_answer_missing() or self.is_file_missing()

	def save_status(self) -> None:
		self.flags.changing_status = True
		try:
			self.save()
		finally:
			self.flags.changing_status = False

	def add_event(self, event: str, code: str | None = None, message: str | None = None) -> None:
		self.append(
			"events",
			{
				"event": event,
				"event_time": now_datetime(),
				"user": frappe.session.user,
				"code": code,
				"message": message,
			},
		)

	def validate(self):
		# Empty is zero in the database.
		for field in ("series", "number", "attempts", "needs_attention"):
			self.set(field, cint(self.get(field)))
		before = self.get_doc_before_save()
		if before:
			self.validate_changes(before)
		else:
			self.set_initial_status()
		if not before or before.status in EDITABLE:
			self.set_content()
			self.validate_number_scope(before)
			if self.status == "Pending":
				self.assign_number()
		self.validate_access_key()

	def validate_changes(self, before) -> None:
		"""Refuse changes to the status outside `set_status`, and to the content after the document is sent."""
		diff = get_diff(before, self)
		if not diff:
			return
		changed = {row[0] for row in (*diff.changed, *diff.added, *diff.removed, *diff.row_changed)}
		if changed & STATUS_FIELDS and not self.flags.changing_status:
			frappe.throw(_("The status is not changed by hand"), title=_("Invalid Status"))
		if before.status not in EDITABLE and changed - STATUS_FIELDS:
			frappe.throw(
				_("A document with status {0} cannot be changed").format(frappe.bold(_(before.status))),
				title=_("Document Already Sent"),
			)

	def set_initial_status(self) -> None:
		if self.status not in (None, "", "Draft") or self.events:
			frappe.throw(_("The status is not changed by hand"), title=_("Invalid Status"))
		# Only a sending puts a document in the queue.
		self.settle()
		# And only the provider's answer brings the files.
		self.update(dict.fromkeys(FILE_FIELDS))
		if self.direction == "Received":
			# It exists because its issuer had it authorized.
			self.status = "Authorized"
			self.add_event("Authorized")
		else:
			self.status = "Draft"
			if any(self.get(field) for field in NUMBER_FIELDS):
				frappe.throw(
					_("The number comes with the sending of the document"), title=_("Invalid Number")
				)
			if self.access_key or self.authorized_at:
				frappe.throw(
					_("The access key comes with the authorization of the document"),
					title=_("Invalid Access Key"),
				)

	def set_content(self) -> None:
		if self.sales_invoice:
			self.copy_sales_invoice()
		if frappe.get_cached_value("Company", self.company, "country") != "Brazil":
			frappe.throw(_("{0} is not a company in Brazil").format(frappe.bold(self.company)))
		self.company_legal_name = get_legal_name("Company", self.company)
		self.company_tax_id = frappe.get_cached_value("Company", self.company, "tax_id")
		self.party_type = "Customer" if self.direction == "Issued" else "Supplier"
		if self.party:
			self.party_name = get_legal_name(self.party_type, self.party)
			self.party_tax_id = frappe.db.get_value(self.party_type, self.party, "tax_id")
		self.total = flt(sum(flt(row.amount) for row in self.items), self.precision("total"))
		if self.status == "Pending" and not self.items:
			frappe.throw(_("Add the items before sending the document"), title=_("Missing Items"))

	def validate_number_scope(self, before) -> None:
		if not before or not before.number:
			return
		if clean_tax_id(before.company_tax_id) != clean_tax_id(self.company_tax_id):
			frappe.throw(
				_(
					"The number of this document belongs to the CNPJ {0}, and the company now has another"
				).format(frappe.bold(before.company_tax_id)),
				title=_("CNPJ Changed"),
			)
		if any(before.get(field) != self.get(field) for field in NUMBER_SCOPE):
			frappe.throw(
				_(
					"A document that has a number keeps its company, type and environment. Create another one."
				),
				title=_("Document Already Numbered"),
			)

	def assign_number(self) -> None:
		"""Number of the first sending, kept in the next ones. The settings stay locked until the commit."""
		settings = get_settings(self, for_update=True)
		if not self.number:
			self.series, self.number = settings.series, settings.take_number()
		self.provider = settings.provider
		# The unique index refuses the same number twice, whatever happens to the settings.
		self.numbering_key = get_numbering_key(
			self.document_type, self.environment, self.company_tax_id, self.series, self.number
		)

	def copy_sales_invoice(self) -> None:
		"""Company, customer, items and ISS of one service of the invoice, in the currency of the company."""
		if self.direction != "Issued" or self.document_type != "NFS-e":
			frappe.throw(_("Only an issued NFS-e comes from a Sales Invoice"))
		# The lock makes a simultaneous document of the same invoice wait, and then find this one.
		invoice = frappe.get_doc("Sales Invoice", self.sales_invoice, for_update=True)
		service = self.get_service(get_services(invoice))
		self.validate_single_document()

		self.company = invoice.company
		self.party = invoice.customer
		self.set_rows(
			"items",
			[
				{
					"item_code": row.item_code,
					"description": strip_html(row.description or "").strip() or row.item_name,
					"national_service": row.br_national_service,
					"nbs": row.get("br_nbs")
					or (row.item_code and frappe.get_cached_value("Item", row.item_code, "br_nbs")),
					"qty": row.qty,
					"uom": row.uom,
					"rate": row.base_net_rate,
					"amount": row.base_net_amount,
					"sales_invoice_item": row.name,
				}
				for row in invoice.items
				if row.name in service.item_rows
			],
		)
		iss = {
			"tax": "ISS",
			"withheld": service.iss_withheld,
			"base": service.iss_base,
			"rate": service.iss_rate,
			"amount": service.iss_amount,
		}
		self.set_rows("taxes", [iss] if service.iss_base else [])

	def get_service(self, services: list):
		"""The service of this document: the chosen one, or the first without a document."""
		# The API can send it as text.
		self.service_number = cint(self.service_number)
		before = self.get_doc_before_save()
		if before and before.sales_invoice != self.sales_invoice:
			# The number belongs to the other invoice.
			self.service_number = 0
		if not self.service_number:
			documents = get_documents(self.sales_invoice, self.document_type, self.environment, self.name)
			free = (service.number for service in services if service.number not in documents)
			self.service_number = next(free, services[0].number)
		for service in services:
			if service.number == self.service_number:
				return service
		frappe.throw(
			_("{0} does not have the service {1}").format(
				frappe.bold(self.sales_invoice), frappe.bold(self.service_number)
			),
			title=_("Invalid Service"),
		)

	def validate_single_document(self) -> None:
		"""One service never has two documents that are, or can become, valid in the same environment."""
		documents = get_documents(self.sales_invoice, self.document_type, self.environment, self.name)
		if other := documents.get(self.service_number):
			frappe.throw(
				_("The service {0} of {1} already has the document {2}").format(
					self.service_number,
					frappe.bold(self.sales_invoice),
					frappe.utils.get_link_to_form(self.doctype, other),
				),
				title=_("Duplicate Fiscal Document"),
			)

	def set_rows(self, table: str, rows: list[dict]) -> None:
		"""Replace the rows only when they differ: the history of the document shows real changes."""
		current = self.get(table)
		if len(current) == len(rows) and all(
			(old.get(field) or None) == (value or None)
			for old, new in zip(current, rows, strict=True)
			for field, value in new.items()
		):
			return
		self.set(table, rows)

	def validate_access_key(self) -> None:
		self.access_key = re.sub(r"\s", "", self.access_key or "").upper() or None
		if not self.access_key:
			if self.status in ("Authorized", *CLOSED):
				frappe.throw(_("Enter the access key"), title=_("Missing Access Key"))
			return
		if not ACCESS_KEYS[self.document_type].fullmatch(self.access_key):
			frappe.throw(
				_("{0} is not an access key of an {1}").format(
					frappe.bold(self.access_key), self.document_type
				),
				title=_("Invalid Access Key"),
			)
		# The unique index refuses a simultaneous one, with a generic message.
		other = frappe.db.get_value(
			self.doctype,
			{"company": self.company, "access_key": self.access_key, "name": ("!=", self.name or "")},
		)
		if other:
			frappe.throw(
				_("The access key is already in the document {0}").format(
					frappe.utils.get_link_to_form(self.doctype, other)
				),
				title=_("Duplicate Fiscal Document"),
			)

	def on_trash(self):
		if self.status != "Draft":
			frappe.throw(
				_("A document with status {0} cannot be deleted").format(frappe.bold(_(self.status))),
				title=_("Document Already Sent"),
			)


def get_services(invoice) -> list:
	"""What each NFS-e of a Sales Invoice has. Refuses an invoice that cannot have documents."""
	invoice.check_permission("read")
	if invoice.docstatus != 1 or invoice.is_return or invoice.is_opening == "Yes":
		frappe.throw(
			_("{0} must be submitted, and not be a return or an opening invoice").format(
				frappe.bold(invoice.name)
			),
			title=_("Invalid Sales Invoice"),
		)
	services = get_invoice_services(invoice)
	if not services:
		codes = {row.br_national_service for row in invoice.items if row.br_national_service}
		if codes:
			message = _(
				"{0} has {1} national tax codes and was submitted before they were separated. Cancel and amend it."
			).format(frappe.bold(invoice.name), len(codes))
		else:
			message = _("{0} has no item with a national tax code").format(frappe.bold(invoice.name))
		frappe.throw(message, title=_("Invalid Sales Invoice"))
	return services


def get_documents(sales_invoice: str, document_type: str, environment: str, except_name=None) -> dict:
	"""Documents of the invoice that are, or can become, valid, by the number of their service."""
	documents = frappe.db.get_values(
		"BR Fiscal Document",
		{
			"sales_invoice": sales_invoice,
			"document_type": document_type,
			"environment": environment,
			"status": ("not in", CLOSED),
			"name": ("!=", except_name or ""),
		},
		["name", "service_number"],
		as_dict=True,
		for_update=True,
	)
	# A document from before the field is of the only service that its invoice has.
	return {row.service_number or 1: row.name for row in documents}


@frappe.whitelist(methods=["POST"])
def create_documents(sales_invoice: str, environment: str = "Test") -> list[str]:
	"""Create a draft of an NFS-e for each service of the invoice that has none. Nothing is sent."""
	frappe.has_permission("BR Fiscal Document", "create", throw=True)
	# The same lock of `copy_sales_invoice`: two simultaneous calls do not create the same drafts.
	invoice = frappe.get_doc("Sales Invoice", sales_invoice, for_update=True)
	services = get_services(invoice)
	documents = get_documents(invoice.name, "NFS-e", environment)
	return [
		frappe.get_doc(
			{
				"doctype": "BR Fiscal Document",
				"document_type": "NFS-e",
				"environment": environment,
				"company": invoice.company,
				"sales_invoice": invoice.name,
				"service_number": service.number,
			}
		)
		.insert()
		.name
		for service in services
		if service.number not in documents
	]


def on_doctype_update():
	# Not the key alone: two companies of the site can be the two parties of the same document.
	frappe.db.add_unique("BR Fiscal Document", ["company", "access_key"], "unique_company_access_key")
