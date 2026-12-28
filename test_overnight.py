from datetime import date, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import calendrino_render as renderer


class OvernightRenderTest(TestCase):
    def render(self, events):
        lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Calendrino test//EN"]
        for i, (summary, start, end) in enumerate(events):
            lines.extend(["BEGIN:VEVENT", "UID:%d@test" % i,
                          "DTSTAMP:20250101T000000Z", "SUMMARY:" + summary,
                          "DTSTART:" + start, "DTEND:" + end, "END:VEVENT"])
        lines.append("END:VCALENDAR")
        with TemporaryDirectory() as directory:
            output = Path(directory) / "rendered.html"
            with patch.dict(renderer.config, html_output_file=str(output)), \
                 patch.multiple(renderer, create=True, today=date(2025, 1, 1),
                                startdate=date(2025, 1, 1), enddate=date(2025, 1, 31),
                                localtz=timezone.utc):
                renderer.render_caldata_html(renderer.parse_ical_str("\r\n".join(lines)))
            return output.read_text(encoding="utf-8")

    def day(self, page, day):
        return page.split('>%d<' % day, 1)[1].split("</td>", 1)[0]

    def test_overnight_event_keeps_its_place_on_both_days(self):
        page = self.render([
            ("Social", "20250107T210000Z", "20250108T073000Z"),
            ("Tuesday lunch", "20250107T120000Z", "20250107T130000Z"),
            ("Wednesday lunch", "20250108T120000Z", "20250108T130000Z"),
        ])
        tuesday, wednesday = self.day(page, 7), self.day(page, 8)
        self.assertLess(tuesday.index("Tuesday lunch"), tuesday.index("Social"))
        self.assertLess(wednesday.index("Social"), wednesday.index("Wednesday lunch"))
        self.assertIn("21:00&mdash;...", tuesday)
        self.assertIn("...&mdash;07:30", wednesday)

    def test_middle_day_of_multiday_event_precedes_new_appointments(self):
        page = self.render([
            ("Morning", "20250108T080000Z", "20250108T090000Z"),
            ("Conference", "20250107T220000Z", "20250109T110000Z"),
        ])
        wednesday = self.day(page, 8)
        self.assertLess(wednesday.index("Conference"), wednesday.index("Morning"))
