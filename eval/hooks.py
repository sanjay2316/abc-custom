app_name = "eval"
app_title = "Eval"
app_publisher = "sanjay"
app_description = "eval"
app_email = "sanjay@email.com"
app_license = "mit"

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "eval",
# 		"logo": "/assets/eval/logo.png",
# 		"title": "Eval",
# 		"route": "/eval",
# 		"has_permission": "eval.api.permission.has_app_permission",
# 	}
# ]

# The dock, the rail down the left of the desk, is a document rather than a hook. Author it in
# Manage Dock on a developer-mode site and press Export to App, and it is written to
# `eval/dock/eval/eval.json` for git to carry. An app that ships none has no
# rail: its sidebar gets a switcher in the header instead.
#
# A companion app, one that extends a host app rather than standing on its own, says so with
# `mount_on` on that same record, and its entries are appended to the host's rail. Mounting keeps
# the companion off the apps screen, so it takes precedence over any add_to_apps_screen above.

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/eval/css/eval.css"
# app_include_js = "/assets/eval/js/eval.js"

# include js, css files in header of web template
# web_include_css = "/assets/eval/css/eval.css"
# web_include_js = "/assets/eval/js/eval.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "eval/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
doctype_js = {"PO Processing" : "public/js/po_processing.js",
"Purchase Order" : "public/js/purchase_order.js"
}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_kanban_js = {"doctype" : "public/js/doctype_kanban.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "eval/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }
role_home_page = {
    "Purchase Master Manager": "http://frappe.finaleval:8001/desk/eval/pop-search"
}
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
# 	"methods": "eval.utils.jinja_methods",
# 	"filters": "eval.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "eval.install.before_install"
# after_install = "eval.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "eval.uninstall.before_uninstall"
# after_uninstall = "eval.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "eval.utils.before_app_install"
# after_app_install = "eval.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "eval.utils.before_app_uninstall"
# after_app_uninstall = "eval.utils.after_app_uninstall"

# Build
# ------------------
# To hook into the build process

# after_build = "eval.build.after_build"

# To hook into the build process of other apps
# The list of apps being built is passed as an argument

# after_app_build = "eval.build.after_app_build"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "eval.notifications.get_notification_config"

# Awesome Bar
# -----------
# Extra search results: list of dicts with label, description, route, index.
# route: ["List", "ToDo"], "/desk/docs/some/page", or "https://example.com"
# awesomebar_search = ["eval.search.awesomebar_results"]

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# Document Events
# ---------------
# Hook on document methods and events

# doc_events = {
# 	"*": {
# 		"on_update": "method",
# 		"on_cancel": "method",
# 		"on_trash": "method"
# 	}
# }
doc_events = {
    "Quotation": {
        "validate": "eval.portal.quotation.validate_quotation",
        "on_update": "eval.portal.quotation.link_quotation",
        "on_submit": "eval.portal.quotation.submit_quotation",
        "on_cancel": "eval.portal.quotation.unlink_quotation",
        "on_trash": "eval.portal.quotation.unlink_quotation"
    }
}
# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"eval.tasks.all"
# 	],
# 	"daily": [
# 		"eval.tasks.daily"
# 	],
# 	"hourly": [
# 		"eval.tasks.hourly"
# 	],
# 	"weekly": [
# 		"eval.tasks.weekly"
# 	],
# 	"monthly": [
# 		"eval.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "eval.install.before_tests"

# Extend DocType Class
# ------------------------------
#
# Specify custom mixins to extend the standard doctype controller.
# extend_doctype_class = {
# 	"Task": "eval.custom.task.CustomTaskMixin"
# }

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "eval.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "eval.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["eval.utils.before_request"]
# after_request = ["eval.utils.after_request"]

# Job Events
# ----------
# before_job = ["eval.utils.before_job"]
# after_job = ["eval.utils.after_job"]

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
# 	"eval.auth.validate"
# ]

# on_social_login = "eval.auth.on_social_login"

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []



# BEGIN ABC PHASE 2 REMAINING HOOKS
# Append this block to eval/hooks.py, after all existing hook definitions.
# Existing Phase 1 and other event handlers are preserved.
doc_events = globals().get("doc_events") or {}
for _abc_dt, _abc_events in {
    "Sales Order": {
        "validate": "eval.portal.sales_order.validate_sales_order",
        "before_update_after_submit": "eval.portal.sales_order.validate_sales_order",
    },
    "Quotation": {
        "before_update_after_submit": "eval.portal.sales_order.protect_response",
    },
    "Work Order": {
        "before_submit": "eval.portal.sales_order.validate_work_order",
    },
}.items():
    _abc_target = doc_events.setdefault(_abc_dt, {})
    for _abc_event, _abc_handler in _abc_events.items():
        _abc_old = _abc_target.get(_abc_event)
        _abc_handlers = [_abc_old] if isinstance(_abc_old, str) else list(_abc_old or [])
        if _abc_handler not in _abc_handlers:
            _abc_handlers.append(_abc_handler)
        _abc_target[_abc_event] = _abc_handlers

doctype_js = globals().get("doctype_js") or {}
_abc_old_js = doctype_js.get("Sales Order")
_abc_js = [_abc_old_js] if isinstance(_abc_old_js, str) else list(_abc_old_js or [])
if "public/js/abc_sales_order.js" not in _abc_js:
    _abc_js.append("public/js/abc_sales_order.js")
doctype_js["Sales Order"] = _abc_js
# END ABC PHASE 2 REMAINING HOOKS
