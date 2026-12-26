"""Series and numbers of the issued documents. Each sequence belongs to a CNPJ, a document type and an environment."""

import re

import frappe
from frappe import _
from frappe.utils import cint

SETTINGS = "BR Issuing Settings"

# Highest series and number of the official schemas: DPS 1.02 and NF-e 4.00.
LIMITS = {
	"NFS-e": (89999, 999_999_999_999_999),
	"NF-e": (999, 999_999_999),
	"NFC-e": (999, 999_999_999),
}


def get_settings(doc, for_update: bool = False):
	"""Issuing settings of the company, type and environment of `doc`."""
	name = find_settings(doc)
	if not name:
		frappe.throw(
			_("Create the {0} of {1} for {2} in the environment {3}").format(
				_(SETTINGS), frappe.bold(doc.company), doc.document_type, frappe.bold(_(doc.environment))
			),
			title=_("Missing Issuing Settings"),
		)
	return frappe.get_doc(SETTINGS, name, for_update=for_update)


def find_settings(doc) -> str | None:
	return frappe.db.get_value(
		SETTINGS,
		{"company": doc.company, "document_type": doc.document_type, "environment": doc.environment},
	)


def get_numbering_key(document_type: str, environment: str, tax_id: str, series: int, number: int) -> str:
	return f"{get_sequence(document_type, environment, tax_id, series)}|{number}"


def get_sequence(document_type: str, environment: str, tax_id: str, series: int) -> str:
	cnpj = clean_tax_id(tax_id)
	if not cnpj:
		frappe.throw(_("Fill in the CNPJ of the company"), title=_("Missing CNPJ"))
	return f"{document_type}|{environment}|{cnpj}|{cint(series)}"


def clean_tax_id(tax_id: str | None) -> str:
	return re.sub(r"[^0-9A-Z]", "", (tax_id or "").upper())


def get_last_number(sequence: str) -> int:
	"""Highest number used in the sequence, or zero."""
	return cint(
		frappe.db.get_value(
			"BR Fiscal Document",
			{"numbering_key": ("like", f"{sequence}|%")},
			"number",
			order_by="number desc",
		)
	)
