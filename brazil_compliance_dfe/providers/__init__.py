"""Adapters of the issuing providers. Only they know the format of a provider."""

import frappe
from frappe import _

from brazil_compliance_dfe.numbering import find_settings, get_settings
from brazil_compliance_dfe.providers.base import Provider
from brazil_compliance_dfe.providers.simulated import SimulatedProvider

# Options of the field `provider` of BR Issuing Settings and BR Fiscal Document.
PROVIDERS: dict[str, type[Provider]] = {"Simulated": SimulatedProvider}


def get_provider_class(name: str) -> type[Provider]:
	if name not in PROVIDERS:
		frappe.throw(_("Unknown provider: {0}").format(frappe.bold(name)), title=_("Invalid Provider"))
	return PROVIDERS[name]


def get_provider(doc) -> Provider:
	"""Provider that received `doc`, even if the company has changed to another one."""
	provider = get_provider_class(doc.provider)
	if doc.environment not in provider.environments:
		frappe.throw(
			_("The provider {0} does not work in the environment {1}").format(
				frappe.bold(_(doc.provider)), frappe.bold(_(doc.environment))
			),
			title=_("Invalid Provider"),
		)
	return provider(get_settings(doc))


def is_available(doc) -> bool:
	return bool(find_settings(doc))
