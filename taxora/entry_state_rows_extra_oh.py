"""Ohio entry screens added with the 2025 missing forms (IT 4708, IT K-1, IT 1041, city business returns, IT/SD 2210).

ROWS: (state code, printed form name, module after "state_", function). UNVERIFIED: form keys built from
non-official copies; empty here because every form uses a pinned official 2025 form.
"""
ROWS = (
    ("OH", "IT 4708", "oh_it4708", "compute_it4708"),
    ("OH", "IT K-1", "oh_it4708", "compute_it_k1"),
    ("OH", "IT 1041", "oh_fiduciary", "compute_it1041"),
    ("OH", "Cincinnati business", "oh_city_business", "compute_cincinnati_business"),
    ("OH", "Toledo business", "oh_city_business", "compute_toledo_business"),
    ("OH", "Dayton R-B", "oh_city_business", "compute_dayton_business"),
    ("OH", "Akron BR", "oh_city_business", "compute_akron_business"),
    ("OH", "IT/SD 2210", "oh_2210", "compute_ohio_2210"),
)
UNVERIFIED = frozenset()
