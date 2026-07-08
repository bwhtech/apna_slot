app_name = "apna_slot"
app_title = "Apna Slot"
app_publisher = "BWH"
app_description = "Slot booking made simple"
app_email = "developers@bwh.tech"
app_license = "mit"

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "apna_slot",
# 		"logo": "/assets/apna_slot/logo.png",
# 		"title": "Apna Slot",
# 		"route": "/apna_slot",
# 		"has_permission": "apna_slot.api.permission.has_app_permission"
# 	}
# ]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/apna_slot/css/apna_slot.css"
# app_include_js = "/assets/apna_slot/js/apna_slot.js"

# include js, css files in header of web template
# web_include_css = "/assets/apna_slot/css/apna_slot.css"
# web_include_js = "/assets/apna_slot/js/apna_slot.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "apna_slot/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "apna_slot/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# The SPA (www/v.html) also serves the marketplace browse page at `/`.
home_page = "v"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# automatically load and sync documents of this doctype from downstream apps
# importable_doctypes = [doctype_1]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "apna_slot.utils.jinja_methods",
# 	"filters": "apna_slot.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "apna_slot.install.before_install"
# after_install = "apna_slot.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "apna_slot.uninstall.before_uninstall"
# after_uninstall = "apna_slot.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "apna_slot.utils.before_app_install"
# after_app_install = "apna_slot.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "apna_slot.utils.before_app_uninstall"
# after_app_uninstall = "apna_slot.utils.after_app_uninstall"

# Build
# ------------------
# To hook into the build process

# after_build = "apna_slot.build.after_build"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "apna_slot.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways

# Scope publishers to their own venues + everything hanging off them (System Managers unscoped).
permission_query_conditions = {
	"Venue": "apna_slot.permissions.venue_query",
	"Venue Resource": "apna_slot.permissions.venue_resource_query",
	"Booking Order": "apna_slot.permissions.booking_order_query",
	"Booking": "apna_slot.permissions.booking_query",
	"Venue Review": "apna_slot.permissions.venue_review_query",
}

has_permission = {
	"Venue": "apna_slot.permissions.has_venue_permission",
	"Venue Resource": "apna_slot.permissions.has_venue_resource_permission",
	"Booking Order": "apna_slot.permissions.has_booking_order_permission",
	"Booking": "apna_slot.permissions.has_booking_permission",
	"Venue Review": "apna_slot.permissions.has_venue_review_permission",
}

# Document Events
# ---------------
# Send confirmation emails on the transition to Confirmed (Phase 4).
doc_events = {
	"Booking Order": {
		"on_update": "apna_slot.notifications.on_booking_order_update",
	},
}

# Scheduled Tasks
# ---------------

# Free lapsed 10-minute holds every minute (Phase 3).
scheduler_events = {
	"cron": {
		"* * * * *": ["apna_slot.tasks.expire_holds"],
	},
}

# scheduler_events = {
# 	"all": [
# 		"apna_slot.tasks.all"
# 	],
# 	"daily": [
# 		"apna_slot.tasks.daily"
# 	],
# 	"hourly": [
# 		"apna_slot.tasks.hourly"
# 	],
# 	"weekly": [
# 		"apna_slot.tasks.weekly"
# 	],
# 	"monthly": [
# 		"apna_slot.tasks.monthly"
# 	],
# }

# Website
# -------

# One SPA (www/v.html) serves both route groups; vue-router dispatches by path.
# `/manage` is the publisher app (login-gated in the SPA); `/v` is the public page.
website_route_rules = [
	{"from_route": "/v/<path:app_path>", "to_route": "v"},
	{"from_route": "/manage/<path:app_path>", "to_route": "v"},
	{"from_route": "/manage", "to_route": "v"},
	{"from_route": "/my/<path:app_path>", "to_route": "v"},
	{"from_route": "/my", "to_route": "v"},
]

# Testing
# -------

# before_tests = "apna_slot.install.before_tests"

# Extend DocType Class
# ------------------------------
#
# Specify custom mixins to extend the standard doctype controller.
# extend_doctype_class = {
# 	"Task": "apna_slot.custom.task.CustomTaskMixin"
# }

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "apna_slot.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "apna_slot.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["apna_slot.utils.before_request"]
# after_request = ["apna_slot.utils.after_request"]

# Job Events
# ----------
# before_job = ["apna_slot.utils.before_job"]
# after_job = ["apna_slot.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"apna_slot.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
export_python_type_annotations = True

# Require all whitelisted methods to have type annotations
require_type_annotated_api_methods = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []
