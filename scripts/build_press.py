"""Build site/press.html: the Sanivius press kit (problem, product, market, model, logo, screenshots).

Market figures cite their public source. Sanivius estimates are labeled as estimates, never as forecasts.
Run: python3 scripts/build_press.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from item_pages import _page  # noqa: E402

STYLE = """<style>
.pk h2{font-size:22px;margin:34px 0 10px;letter-spacing:-.01em}.pk h3{margin:0 0 4px;font-size:17px}
.pk .lede{font-size:18px;color:#2A3A55;margin:6px 0 18px}
.pk .grid{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(min(220px,100%),1fr))}
.pk .box{background:#fff;border:1px solid #E3E8EF;border-radius:16px;padding:16px}
.pk .box p{margin:0;color:#2A3A55;font-size:15px}
.pk .box .big{font-size:30px;font-weight:800;letter-spacing:-.02em;color:#1F5FCC;line-height:1.1;margin:0 0 4px}
.pk table{width:100%;border-collapse:collapse;background:#fff;border:1px solid #E3E8EF;border-radius:16px;overflow:hidden;font-size:15px}
.pk th,.pk td{text-align:left;padding:10px 12px;border-bottom:1px solid #E3E8EF;vertical-align:top}.pk th{background:#F1F5FB;font-size:14px}
.pk tr:last-child td{border-bottom:0}.pk td.n{white-space:nowrap;font-weight:700}
.pk .tot td{background:#EEF4FF;font-weight:800}
.pk .comp .tot td{font-weight:400}.pk .comp .tot td:first-child{font-weight:800}.pk .comp td,.pk .comp th{vertical-align:top}
@media (max-width:640px){.pk .comp td[data-l]::before{content:attr(data-l) ': ';font-weight:700;color:#0F2A55}}
.pk .note{font-size:13.5px;color:#505E75}
.pk .shots{display:grid;gap:12px;grid-template-columns:repeat(3,minmax(0,1fr))}
.pk .shots figure{margin:0}.pk .shots img{width:100%;height:auto;border-radius:18px;border:1px solid #E3E8EF;display:block}
.pk .shots figcaption{font-size:13.5px;color:#505E75;margin-top:6px}
.pk .copy{background:#fff;border:1px dashed #B9C7DD;border-radius:14px;padding:14px 16px;font-size:15px}
.pk ul{padding-left:20px}.pk li{margin:4px 0}
.pk .logo-row{display:flex;gap:16px;align-items:center;flex-wrap:wrap}.pk .logo-row img{width:72px;height:72px;border-radius:16px}
@media (max-width:560px){.pk .shots{grid-template-columns:1fr 1fr}.pk .shots figure:last-child{display:none}.pk table,.pk tbody,.pk tr,.pk td{display:block;width:100%}.pk tr:first-child{display:none}.pk tr{border-bottom:1px solid #E3E8EF;padding:10px 12px}.pk tr:last-child{border-bottom:0}.pk td{border:0;padding:2px 0}.pk td:first-child{font-size:16px}.pk td.n{white-space:normal;color:#1F5FCC}}
</style>"""

BODY = STYLE + """<div class="pk">
<h1>Sanivius press kit</h1>
<p class="lede">Sanivius is an app that watches health and safety for your family: medicine reminders, recall alerts for what a family uses, and local health alerts, in one place a family can share. It is built for America’s 63 million family caregivers.</p>

<h2>The problem</h2>
<div class="grid">
  <div class="box"><p class="big">63 million</p><p>Americans are family caregivers, up 45% in ten years, keeping track of someone else’s medicines, appointments and safety. <span class="note">AARP and National Alliance for Caregiving, 2025.</span></p></div>
  <div class="box"><p class="big">Dozens</p><p>of agencies publish health threats separately: outbreaks (CDC and state health departments), food and medicine recalls (FDA, USDA), product and car recalls (CPSC, NHTSA), severe weather (NWS) and scams (FTC). Few people can follow them all.</p></div>
  <div class="box"><p class="big">36%</p><p>of US adults get health information from social media at least sometimes, where accuracy is hard to judge. <span class="note">Pew Research Center, survey of Oct. 2025.</span></p></div>
</div>

<h2>What Sanivius does</h2>
<div class="grid">
  <div class="box"><h3>My household</h3><p>Recall alerts for the things families own and the people and pets they care for: cars, car seats and baby gear, pet food, food allergies and medicines, checked twice a day.</p></div>
  <div class="box"><h3>Early warnings where family lives</h3><p>A heads-up when a heat wave, flood, storm, outbreak or rising flu, COVID-19 or RSV threatens the places a family watches, down to the county. Only threats confirmed by an agency or at least 3 independent outlets, each scored on certainty, severity, timing, trend and proximity.</p></div>
  <div class="box"><h3>Live alerts where you live</h3><p>Outbreaks, recalls, severe weather and scams for every state, county and city, checked every 30 minutes and labeled by how well each is confirmed.</p></div>
  <div class="box"><h3>A 2-week outlook</h3><p>Whether flu, COVID-19 and RSV are likely to rise, from CDC wastewater, ER and hospital data.</p></div>
  <div class="box"><h3>Ask Sanivius</h3><p>A health and safety assistant that answers from live alerts and official guidance, in 17 languages. No diagnosis or dosing; emergencies go to 911, 988 or Poison Control.</p></div>
  <div class="box"><h3>For organizations</h3><p>A free website card and lobby display, a branded Partner edition, and Sanivius Data, a feed of illness trends, alerts and outbreaks for teams’ own tools.</p></div>
</div>
<p class="note">Free, no ads, no tracking, no sign-up. Every alert shows its source and how sure it is.</p>

<h2>Where Sanivius fits</h2>
<p><b>Nobody else combines disease outbreaks, recalls, medicines, safety alerts and disasters</b> in one place, for the places each family member lives. Each of these companies covers one part.</p>
<table class="comp">
  <tr><th>Company</th><th>What it covers</th><th>Built for</th><th>What it doesn’t cover</th></tr>
  <tr class="tot"><td>Sanivius</td><td data-l="Covers">Outbreaks, food, medicine, product and car recalls, medicine shortages and reminders, severe weather and scams, for each place family lives, with how sure each alert is</td><td data-l="Built for">Family caregivers</td><td data-l="Doesn’t cover">Crime, location tracking</td></tr>
  <tr><td><b>American Red Cross Emergency</b></td><td data-l="Covers">Weather and disaster alerts, including for family members’ locations</td><td data-l="Built for">Everyone</td><td data-l="Doesn’t cover">Health threats, recalls, medicines</td></tr>
  <tr><td><b>FEMA app</b></td><td data-l="Covers">Disaster alerts, shelters and preparedness</td><td data-l="Built for">Everyone</td><td data-l="Doesn’t cover">Health threats, recalls, medicines</td></tr>
  <tr><td><b>Watch Duty</b></td><td data-l="Covers">Wildfires and floods, verified by trained professionals</td><td data-l="Built for">People in fire and flood areas</td><td data-l="Doesn’t cover">Health threats, recalls, medicines</td></tr>
  <tr><td><b>Citizen</b></td><td data-l="Covers">Crime and 911 incidents nearby</td><td data-l="Built for">City residents</td><td data-l="Doesn’t cover">Health threats, recalls, medicines</td></tr>
  <tr><td><b>NewsBreak</b></td><td data-l="Covers">Local news, weather and crime alerts</td><td data-l="Built for">Local news readers</td><td data-l="Doesn’t cover">Medicine and product recall tracking</td></tr>
  <tr><td><b>BlueDot</b></td><td data-l="Covers">Infectious disease early warning</td><td data-l="Built for">Governments and companies</td><td data-l="Doesn’t cover">No consumer app</td></tr>
  <tr><td><b>Medisafe</b></td><td data-l="Covers">Medicine reminders and adherence</td><td data-l="Built for">Patients and drug makers</td><td data-l="Doesn’t cover">Outbreaks, recalls of things families own, weather</td></tr>
  <tr><td><b>Caring Village</b></td><td data-l="Covers">Care coordination among family members</td><td data-l="Built for">Family caregivers</td><td data-l="Doesn’t cover">Safety alerts and early warnings</td></tr>
</table>
<p class="note">Based on each company’s public app listing and website, December 2026.</p>

<h2>Who it serves</h2>
<p><b>Family caregivers.</b> Adults looking after a parent, a partner, children or themselves: 63 million Americans, nearly 1 in 4 adults. 29% are in the “sandwich generation,” caring for children and adults at the same time, and caregivers spend about $7,200 a year of their own money on care. <span class="note">AARP and National Alliance for Caregiving, Caregiving in the US 2025.</span></p>
<p>Organizations that serve caregivers (senior living, home care, clinics, pharmacies and employers) and health data teams are later channels, not the focus.</p>

<h2>Business model</h2>
<table>
  <tr><th>Plan</th><th>For</th><th>Price</th></tr>
  <tr><td><b>Sanivius</b></td><td>Everyone: alerts, outlook, official guidance</td><td class="n">Free</td></tr>
  <tr><td><b>Sanivius Pro</b></td><td>The whole family, up to 6 people in 2 homes: early warnings where each lives, My household recall alerts, medicine cabinet with reminders, family sharing, AI answers</td><td class="n">$5.99 a month (free during the beta)</td></tr>
  <tr><td><b>Partner</b></td><td>Schools, senior living, clinics, employers: branded card, county detail, weekly briefing</td><td class="n">Annual license (2027)</td></tr>
  <tr><td><b>Sanivius Data</b></td><td>Health brands, pharma, insurers, public health: feed and daily history</td><td class="n">Subscription, free trial</td></tr>
</table>

<h2>Market size</h2>
<p>The core market is family caregivers. Sanivius estimates it at <b>over $1 billion a year</b> in subscriptions, inside a total of about $4.5 billion if every caregiver paid for Pro:</p>
<table>
  <tr><th>Market</th><th>Basis</th><th>Per year</th></tr>
  <tr><td><b>Total (TAM)</b></td><td>63 million family caregivers × Pro at $71.88 a year</td><td class="n">≈ $4.5B</td></tr>
  <tr class="tot"><td>Core (SAM)</td><td>About 15 million intensive caregivers (nearly 1 in 4 give 40+ hours of care a week) × Pro at $71.88 a year</td><td class="n">Over $1B</td></tr>
</table>
<p>Later growth on top of the core, not counted above:</p>
<table>
  <tr><th>Channel</th><th>Basis</th><th>Per year</th></tr>
  <tr><td><b>Pet owners and food allergies</b></td><td>2% of 95 million pet households and 5% of 33 million people with food allergies choosing Pro</td><td class="n">≈ $255M</td></tr>
  <tr><td><b>Organizations</b></td><td>10,000 to 20,000 senior living, home care, clinic, pharmacy and employer buyers × $1,000 to $5,000</td><td class="n">$10–100M</td></tr>
  <tr><td><b>Sanivius Data</b></td><td>A few thousand health brands, pharma, insurers and public health teams × $10,000 to $50,000</td><td class="n">$50–150M</td></tr>
</table>
<p class="note">Context: the US mobile health app market was estimated at $12.3 billion in 2024 (Grand View Research), and digital epidemiology and outbreak monitoring at $4.9 billion worldwide in 2025 (HTF Market Intelligence). Sources: AARP and National Alliance for Caregiving, Caregiving in the US 2025; American Pet Products Association, 2026 State of the Industry; FARE (Food Allergy Research &amp; Education). Adoption rates, segment sizes for organizations and data, and prices are Sanivius estimates, not revenue forecasts. Segments can overlap.</p>

<h2>Fast facts</h2>
<div class="grid">
  <div class="box"><h3>Coverage</h3><p>All 50 states, Washington DC and Puerto Rico</p></div>
  <div class="box"><h3>Updates</h3><p>Every 30 minutes, from official agencies and hundreds of news sources</p></div>
  <div class="box"><h3>Languages</h3><p>17, including Spanish, Chinese, Vietnamese and Tagalog</p></div>
  <div class="box"><h3>Contact</h3><p><a href="mailto:hello@sanivius.com">hello@sanivius.com</a></p></div>
</div>

<h2>Screenshots</h2>
<div class="shots">
  <figure><a href="press/sanivius-home.jpg?v=4"><img src="press/sanivius-home.jpg?v=4" width="780" height="1560" loading="lazy" alt="Sanivius home screen: health and safety for your family, with Add your household"></a><figcaption>Home: one place for the people you care for</figcaption></figure>
  <figure><a href="press/sanivius-ask.jpg"><img src="press/sanivius-ask.jpg" width="780" height="1560" loading="lazy" alt="Ask Sanivius answering how to keep track of a parent's medicines"></a><figcaption>Ask Sanivius</figcaption></figure>
  <figure><a href="press/sanivius-trends.jpg"><img src="press/sanivius-trends.jpg" width="780" height="1560" loading="lazy" alt="Sanivius flu, COVID-19 and RSV outlook"></a><figcaption>Trends from CDC data</figcaption></figure>
</div>

<h2>Logo</h2>
<div class="logo-row"><img src="icons/icon-512.png" width="72" height="72" alt="Sanivius app icon"><p><a href="icons/icon-512.png" download>App icon (PNG, 512 × 512)</a><br><span class="note">Please don’t change the colors or add effects.</span></p></div>

<h2>About Sanivius (to copy)</h2>
<p class="copy">Sanivius is an app for family caregivers. It watches health and safety for your family: medicine reminders, recall alerts for the medicines, car, baby gear, pet food and allergens in a family’s life from FDA, CPSC and NHTSA, and local health alerts where each person lives. Families can share one encrypted list. Sanivius has no ads, does not track its visitors and keeps medicine lists on the phone. Learn more at sanivius.com.</p>
</div>"""


def main():
    html = _page("press.html", "Press kit", "Sanivius for investors and press: family caregivers, the problem, the product, the market and the business model, with screenshots, logo and a short description to copy.",
                 BODY, [("Sanivius", ""), ("Press kit", None)],
                 {"@context": "https://schema.org", "@type": "Organization", "name": "Sanivius", "url": "https://sanivius.com/", "email": "hello@sanivius.com",
                  "logo": "https://sanivius.com/icons/icon-512.png"}, "")
    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "site", "press.html")
    open(out, "w", encoding="utf-8").write(html)
    print(out)


if __name__ == "__main__":
    main()
