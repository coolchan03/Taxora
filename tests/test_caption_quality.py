"""No entry field may be shown as a bare "Amount", "No" or field number: the preparer must be able to tell the line."""
import re

from taxora import form_screens


def test_every_field_says_what_it_is():
    weak = [f.name for key in form_screens.available_forms() for s in form_screens.sections_for(key) for f in s.fields
            if re.fullmatch(r"Amount|No|Field \d+|Line \S+|\W*|.{0,3}", f.caption.split(" \u00b7 ")[-1].strip())
            or re.match(r"Field \d+", f.caption)]
    assert weak == []
