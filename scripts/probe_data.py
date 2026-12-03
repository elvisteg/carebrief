"""Probe: can sanivius.com receive email (MX records)?"""
import subprocess
for t in ("MX", "TXT"):
    print(f"## {t} sanivius.com")
    print(subprocess.run(["dig", "+short", t, "sanivius.com"], capture_output=True, text=True).stdout)
