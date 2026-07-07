import frappe

no_cache = 1


def get_context():
	# Public venue page — served to guests; the SPA fetches data via /api/method.
	frappe.db.commit()
	context = frappe._dict()
	context.boot = get_boot()
	return context


def get_boot():
	return frappe._dict(
		{
			"csrf_token": frappe.sessions.get_csrf_token(),
			"site_name": frappe.local.site,
			"frappe_version": frappe.__version__,
		}
	)
