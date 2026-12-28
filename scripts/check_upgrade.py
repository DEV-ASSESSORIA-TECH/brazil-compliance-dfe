"""Check, on a disposable site, that a new version keeps the data of the last published one.

`create` runs with the published version: it issues documents with the simulated provider and saves their values.
`check` runs after the migration to the new version: the values are the same, and the documents that were waiting
are issued. Both run from the `sites` folder of the Bench.
"""

import argparse
import json
import sys
from pathlib import Path

import frappe
from freezegun import freeze_time

COMPANY, CUSTOMER, SERVICE = "Upgrade Issuer", "Upgrade Customer", "Upgrade Service"
SAO_PAULO, SOFTWARE = "3550308", "010701"
INVOICE_DATE = "2027-03-15"

# With their child tables. The data of Brazil Compliance is checked in its own repository.
DOCTYPES = ("BR Issuing Settings", "BR Fiscal Document", "Sales Invoice")
# Changed by the migration or by the use of the site, and not by the user.
IGNORED = {"modified", "modified_by", "_user_tags"}
# Status of the documents created with the published version, in the order of their numbers.
STATUSES = ("Authorized", "Cancelled", "Rejected", "Draft")


def insert(doctype, **values):
	return frappe.get_doc({"doctype": doctype, **values}).insert()


def new_document():
	invoice = insert(
		"Sales Invoice",
		company=COMPANY,
		customer=CUSTOMER,
		set_posting_time=1,
		posting_date=INVOICE_DATE,
		due_date=INVOICE_DATE,
		items=[{"item_code": SERVICE, "qty": 1, "rate": 1000}],
	)
	invoice.submit()
	return insert("BR Fiscal Document", company=COMPANY, sales_invoice=invoice.name)


def process(function, name, *args):
	"""Ask something to the provider and wait for the answer, without the queue."""
	frappe.get_attr(f"brazil_compliance_dfe.issuing.{function}")(name, *args)
	frappe.db.commit()
	frappe.get_attr("brazil_compliance_dfe.issuing.process")(name)
	return frappe.get_doc("BR Fiscal Document", name)


def create():
	"""Data that a site in use would have, with functions that both versions have."""
	from frappe.desk.page.setup_wizard.setup_wizard import setup_complete

	setup_complete(
		{
			"language": "Português (Brasil)",
			"country": "Brazil",
			"timezone": "America/Sao_Paulo",
			"currency": "BRL",
			"full_name": "Upgrade Test",
			"email": "upgrade@example.com",
			"password": frappe.generate_hash(),
			"company_name": COMPANY,
			"company_abbr": "UI",
			"chart_of_accounts": "Brasileira - Planilha de Contas",
			"fy_start_date": "2027-01-01",
			"fy_end_date": "2027-12-31",
			"setup_demo": 0,
		}
	)
	frappe.set_user("Administrator")
	company = frappe.get_doc("Company", COMPANY)
	company.update(
		{
			"tax_id": "11.222.333/0001-81",
			"br_legal_name": f"{COMPANY} Ltda",
			"br_crt": "3 - Regime Normal",
			"br_tax_regime": "Lucro Presumido",
			"br_ibge_municipality_code": SAO_PAULO,
		}
	)
	company.save()
	insert(
		"Customer",
		customer_name=CUSTOMER,
		customer_type="Company",
		tax_id="33.000.167/0001-01",
		br_legal_name=f"{CUSTOMER} Ltda",
	)
	insert(
		"Item",
		item_code=SERVICE,
		item_group=frappe.db.get_value("Item Group", {"is_group": 0}),
		stock_uom=frappe.db.get_value("UOM", {}),
		is_stock_item=0,
		br_national_service=SOFTWARE,
	)
	settings = insert("BR Issuing Settings", company=COMPANY)
	process("issue", new_document().name)
	cancelled = new_document().name
	process("issue", cancelled)
	process("cancel", cancelled, "The service was not provided")
	settings.reload().update({"simulated_answer": "Reject"})
	settings.save()
	process("issue", new_document().name)
	settings.reload().update({"simulated_answer": "Authorize"})
	settings.save()
	new_document()


def read_values():
	"""Every column of the records, by DocType and name, as text."""
	values = {}
	for doctype in DOCTYPES:
		tables = [field.options for field in frappe.get_meta(doctype).get_table_fields()]
		for table in dict.fromkeys([doctype, *tables]):
			filters = {} if table == doctype else {"parenttype": doctype}
			for row in frappe.get_all(table, filters=filters, fields=["*"], limit=0):
				values.setdefault(table, {})[row.name] = {
					field: str(value) for field, value in row.items() if field not in IGNORED
				}
	return values


def get_differences(before, after):
	"""What the new version lost or changed. New records and fields are not a problem."""
	differences = []
	for doctype, records in before.items():
		for name, old in records.items():
			new = after.get(doctype, {}).get(name)
			if new is None:
				differences.append(f"{doctype} {name}: missing")
				continue
			differences += [
				f"{doctype} {name}: {field} was {value!r} and is {new.get(field)!r}"
				for field, value in old.items()
				if new.get(field) != value
			]
	return differences


def issue_waiting():
	"""Issue in the new version what the old one left waiting. Returns what is not as expected."""
	differences = []
	for status, number in (("Rejected", 3), ("Draft", 4)):
		name = frappe.db.get_value("BR Fiscal Document", {"status": status})
		document = process("issue", name)
		if (document.status, document.number) != ("Authorized", number):
			differences.append(f"{status} {name}: is {document.status}, with the number {document.number}")
	return differences


def main():
	parser = argparse.ArgumentParser(description=__doc__)
	parser.add_argument("step", choices=("create", "check"))
	parser.add_argument("--site", required=True)
	parser.add_argument("--values", type=Path, required=True, help="file with the values of the old version")
	args = parser.parse_args()
	# The same date in both versions and in every run: the rates depend on it.
	with freeze_time(INVOICE_DATE):
		return run(args)


def run(args):
	frappe.init(args.site)
	frappe.connect()
	try:
		if args.step == "create":
			create()
			frappe.db.commit()
			values = read_values()
			args.values.write_text(json.dumps(values))
			documents = sorted(values["BR Fiscal Document"].values(), key=lambda row: row["creation"])
			statuses = tuple(document["status"] for document in documents)
			print(f"Documents: {statuses}")
			return 0 if statuses == STATUSES else 1
		before = json.loads(args.values.read_text())
		differences = get_differences(before, read_values()) + issue_waiting()
		print("\n".join(differences))
		print(f"{sum(map(len, before.values()))} records compared, {len(differences)} differences")
		return 1 if differences else 0
	finally:
		frappe.destroy()


if __name__ == "__main__":
	sys.exit(main())
