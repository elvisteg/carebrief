"""Probe: mail records for sanivius.com (ImprovMX forwarding, SPF, Brevo DKIM, DMARC)."""
import subprocess
for t, name in (("MX", "sanivius.com"), ("TXT", "sanivius.com"), ("CNAME", "brevo1._domainkey.sanivius.com"),
                ("CNAME", "brevo2._domainkey.sanivius.com"), ("TXT", "_dmarc.sanivius.com")):
    out = subprocess.run(["dig", "+short", t, name, "@8.8.8.8"], capture_output=True, text=True).stdout.strip()
    print(f"## {t} {name}: {out.replace(chr(10), ' | ') or '(none)'}")
