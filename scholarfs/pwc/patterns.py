"""The forms of PwC identifiers that may become path components."""

import re

PWC_ID = re.compile(r"[0-9]{1,12}")
SLUG = re.compile(r"[a-z0-9][a-z0-9-]{0,127}")
