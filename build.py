#!/usr/bin/env python3
"""Join the fragments in src/ into the two files Homepage loads: config/custom.js and config/custom.css.
Fragments are joined byte for byte in file-name order (00-, 10-, 20-, 90-), so the number in the name is the order."""
import pathlib
here = pathlib.Path(__file__).parent
for out, folder, pattern in (("config/custom.js", "src/js", "*.js"), ("config/custom.css", "src/css", "*.css")):
    parts = sorted((here / folder).glob(pattern))
    (here / out).write_bytes(b"".join(p.read_bytes() for p in parts))
    print("wrote", out, "from", len(parts), "fragments")
