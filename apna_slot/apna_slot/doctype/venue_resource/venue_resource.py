from frappe.model.document import Document

WEEKDAYS = (
	"Monday",
	"Tuesday",
	"Wednesday",
	"Thursday",
	"Friday",
	"Saturday",
	"Sunday",
)


class VenueResource(Document):
	def validate(self):
		self.seed_weekly_availability()

	def seed_weekly_availability(self):
		"""Fill inheriting weekday rows the first time an override is switched on."""
		if not self.override_schedule or self.weekly_availability:
			return
		for weekday in WEEKDAYS:
			self.append(
				"weekly_availability",
				{"weekday": weekday, "is_open": 1, "open_time": "09:00:00", "close_time": "21:00:00"},
			)
