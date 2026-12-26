"""Provider, series and next number of a company, for a document type and an environment."""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint

from brazil_compliance_dfe.numbering import LIMITS, clean_tax_id, get_last_number, get_sequence
from brazil_compliance_dfe.providers import get_provider_class


class BRIssuingSettings(Document):
	@property
	def company_tax_id(self) -> str | None:
		return frappe.get_cached_value("Company", self.company, "tax_id")

	def validate(self):
		self.validate_company()
		self.validate_provider()
		self.validate_limits()
		self.validate_shared_series()
		self.validate_next_number()

	def get_sequence(self) -> str:
		return get_sequence(self.document_type, self.environment, self.company_tax_id, self.series)

	def validate_company(self) -> None:
		if frappe.get_cached_value("Company", self.company, "country") != "Brazil":
			frappe.throw(_("{0} is not a company in Brazil").format(frappe.bold(self.company)))

	def validate_provider(self) -> None:
		if self.environment not in get_provider_class(self.provider).environments:
			frappe.throw(
				_("The provider {0} does not work in the environment {1}").format(
					frappe.bold(_(self.provider)), frappe.bold(_(self.environment))
				),
				title=_("Invalid Provider"),
			)

	def validate_limits(self) -> None:
		max_series, max_number = LIMITS[self.document_type]
		if not 0 <= cint(self.series) <= max_series:
			frappe.throw(
				_("The series of an {0} goes from 0 to {1}").format(self.document_type, max_series),
				title=_("Invalid Series"),
			)
		if not 1 <= cint(self.next_number) <= max_number:
			frappe.throw(
				_("The number of an {0} goes from 1 to {1}").format(self.document_type, max_number),
				title=_("Invalid Number"),
			)

	def validate_shared_series(self) -> None:
		"""The provider identifies a document by the CNPJ, not by the company."""
		others = frappe.get_all(
			self.doctype,
			filters={
				"document_type": self.document_type,
				"environment": self.environment,
				"series": cint(self.series),
				"company": ("!=", self.company),
			},
			pluck="company",
		)
		for company in others:
			tax_id = frappe.get_cached_value("Company", company, "tax_id")
			if clean_tax_id(tax_id) == clean_tax_id(self.company_tax_id):
				frappe.throw(
					_("{0} has the same CNPJ and already uses the series {1}").format(
						frappe.bold(company), cint(self.series)
					),
					title=_("Series Already Used"),
				)

		# The unique index refuses the series when two companies are saved at the same time.
		self.sequence = self.get_sequence()

	def validate_next_number(self) -> None:
		last = get_last_number(self.sequence)
		if cint(self.next_number) <= last:
			frappe.throw(
				_("The number {0} of the series {1} was already used. The next one is {2}.").format(
					last, cint(self.series), last + 1
				),
				title=_("Number Already Used"),
			)

	def take_number(self) -> int:
		"""Use the next number. The caller holds the lock of this record."""
		if self.sequence != self.get_sequence():
			frappe.throw(
				_("The CNPJ of {0} changed. Check the series and the next number in {1} and save it.").format(
					frappe.bold(self.company), _(self.doctype)
				),
				title=_("CNPJ Changed"),
			)
		number = cint(self.next_number)
		if number > LIMITS[self.document_type][1]:
			frappe.throw(_("The series reached its last number. Use another one."), title=_("Invalid Number"))
		# Also changes `modified`: a form opened before this cannot save the previous number.
		self.db_set("next_number", number + 1)
		return number


def on_doctype_update():
	# The name has the company as it was called when the record was created.
	frappe.db.add_unique(
		"BR Issuing Settings", ["company", "document_type", "environment"], "unique_company_type_environment"
	)
