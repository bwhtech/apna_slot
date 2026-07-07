import frappe


def execute():
	# Runs pre-model-sync so the role exists before Venue permissions reference it.
	if frappe.db.exists("Role", "Venue Publisher"):
		return
	frappe.get_doc(
		{
			"doctype": "Role",
			"role_name": "Venue Publisher",
			"desk_access": 0,
		}
	).insert(ignore_permissions=True)
