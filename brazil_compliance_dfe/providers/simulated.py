"""Provider without network or certificate, for tests and demonstrations."""

from frappe import _
from frappe.utils import cint

from brazil_compliance_dfe.numbering import clean_tax_id
from brazil_compliance_dfe.providers.base import (
	AUTHORIZED,
	CANCELLED,
	NOT_FOUND,
	REJECTED,
	Answer,
	NoAnswer,
	Provider,
)


class SimulatedProvider(Provider):
	"""Answers what `simulated_answer` says, and remembers nothing: it reads what it would have received
	from the document. The same document always has the same access key."""

	environments = ("Test",)

	def issue(self, doc) -> Answer:
		return self.answer(self.authorized(doc))

	def query(self, doc) -> Answer:
		received = self.settings.simulated_answer != "Not Received"
		if doc.status == "Authorized":
			requested = any(row.event == "Cancellation Requested" for row in doc.events)
			refused = doc.events[-1].event == "Cancellation Refused"
			return Answer(CANCELLED) if received and requested and not refused else self.authorized(doc)
		if not received:
			return Answer(NOT_FOUND)
		return self.rejected() if self.settings.simulated_answer == "Reject" else self.authorized(doc)

	def cancel(self, doc, reason: str) -> Answer:
		return self.answer(Answer(CANCELLED))

	def answer(self, success: Answer) -> Answer:
		if self.settings.simulated_answer == "Reject":
			return self.rejected()
		if self.settings.simulated_answer in ("No Answer", "Not Received"):
			raise NoAnswer(_("Simulated answer: {0}").format(_(self.settings.simulated_answer)))
		return success

	def rejected(self) -> Answer:
		return Answer(REJECTED, code="SIM001", message=_("Simulated refusal"))

	def authorized(self, doc) -> Answer:
		return Answer(AUTHORIZED, access_key=get_access_key(doc))


def get_access_key(doc) -> str:
	"""Key in the official format, with a municipality or state of zeros, which does not exist."""
	cnpj = clean_tax_id(doc.company_tax_id).zfill(14)
	series, number = cint(doc.series), cint(doc.number)
	if doc.document_type == "NFS-e":
		return f"{0:09}{cnpj}{number:015}{series:07}{0:05}"
	model = {"NF-e": 55, "NFC-e": 65}[doc.document_type]
	return f"{0:06}{cnpj}{model}{series:03}{number:09}{0:010}"
