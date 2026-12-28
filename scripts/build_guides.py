"""Build site/guides/: plain-language health and safety guides for families, each checked against
official sources (FDA, CDC, CPSC, NHTSA, FTC, Medicare) and linked to the Sanivius feature that does
the job. The guide pages are committed with the site; the deploy adds them to the sitemap.

Run: python3 scripts/build_guides.py
"""
import json
import os
import sys
from html import escape as e

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)
from item_pages import _page  # noqa: E402
from pages import SITE_URL  # noqa: E402

REVIEWED = "2026-12-26"
REVIEWED_TEXT = "December 26, 2026"

MAIL_WHAT = {"Medicines": "medicine recalls and shortages", "Babies and kids": "recalls of baby gear and kids’ products",
             "Food and pets": "food and pet food recalls", "Cars": "car safety recalls", "Home and seasons": "heat, storm and flood warnings",
             "Scams and safety": "new health and insurance scams", "Illnesses": "outbreak warnings"}


def mail_box(root, cat=""):
    """Sign-up for the daily email, at the end of every post and on the blog page (opens the form on Home)."""
    what = MAIL_WHAT.get(cat, "recalls, warnings and health alerts")
    return (f'<aside class="mailbox" aria-labelledby="mail-h"><svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3.5 6.5 12 13l8.5-6.5"/></svg>'
            f'<div><h2 id="mail-h">Get {what} in your inbox</h2><p>One short email each morning with what changed in your state, county or city, '
            f'or where your parents live. Easy to forward to your family.</p><div class="mrow"><a class="btn" href="{root}#alert-signup">Get the daily email</a>'
            f'<a href="{root}daily-email.html">See a sample</a></div></div></aside>')


STYLE = """<style>
.gd h1{font-size:32px;line-height:1.2;letter-spacing:-.015em;margin:0 0 10px}
.gd .byline{color:#505E75;font-size:14.5px;margin:0 0 18px}
.gd .quick{background:#EEF4FF;border:1px solid #C9DAF6;border-radius:16px;padding:16px 18px;margin:0 0 22px}
.gd .quick h2{margin:0 0 6px;font-size:17px}.gd .quick p{margin:0 0 8px}.gd .quick ol,.gd .quick ul{margin:6px 0 0;padding-left:22px}
.gd .toc{background:#fff;border:1px solid #E3E8EF;border-radius:14px;padding:12px 18px;margin:0 0 8px;font-size:15px}
.gd .toc h2{font-size:15px;margin:0 0 4px}.gd .toc ol{margin:0;padding-left:20px}.gd .toc li{margin:2px 0}
.gd h2{font-size:22px;margin:32px 0 10px;letter-spacing:-.01em;scroll-margin-top:16px}.gd h3{font-size:17px;margin:20px 0 6px}
.gd p,.gd li{font-size:16.5px;line-height:1.65}.gd li{margin:5px 0}.gd ol,.gd ul{padding-left:24px}
.gd .tip{border-left:4px solid #2F6FDB;background:#fff;border-radius:0 12px 12px 0;padding:10px 14px;margin:14px 0}
.gd .warn{border-left:4px solid #C0392B;background:#FFF5F4;border-radius:0 12px 12px 0;padding:10px 14px;margin:14px 0}
.gd table{width:100%;border-collapse:collapse;background:#fff;border:1px solid #E3E8EF;border-radius:14px;overflow:hidden;font-size:15.5px;margin:10px 0}
.gd th,.gd td{text-align:left;padding:10px 12px;overflow-wrap:anywhere;border-bottom:1px solid #E3E8EF;vertical-align:top}.gd th{background:#F1F5FB}
@media (max-width:380px){.gd table{font-size:14px}.gd th,.gd td{padding:8px 7px}.gd td li{font-size:14px}}
.gd tr:last-child td{border-bottom:0}.gd td ul{margin:0;padding-left:18px}.gd td li{font-size:15.5px;margin:3px 0}
.gd .mailbox{display:flex;gap:14px;align-items:flex-start;background:#fff;border:1px solid #C9DAF6;border-radius:16px;padding:16px 18px;margin:26px 0 8px}
.gd .mailbox svg{flex:none;width:30px;height:30px;fill:none;stroke:#1F5FCC;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round;margin-top:2px}
.gd .mailbox h2{margin:0 0 4px;font-size:18px}.gd .mailbox p{margin:0 0 10px;font-size:15.5px}
.gd .mailbox .mrow{display:flex;flex-wrap:wrap;gap:8px 18px;align-items:center}.gd .mailbox a.btn{display:inline-block;background:#1F5FCC;color:#fff;font-weight:700;text-decoration:none;border-radius:999px;padding:10px 18px}
.gd .cta{background:#0F2A55;color:#fff;border-radius:18px;padding:18px 20px;margin:30px 0 8px}
.gd .cta h2{color:#fff;margin:0 0 6px;font-size:20px}.gd .cta p{margin:0 0 12px;color:#DCE6F7}
.gd .cta a.btn{display:inline-block;background:#fff;color:#0F2A55;font-weight:800;text-decoration:none;border-radius:999px;padding:11px 20px}
.gd .faq h3{margin:18px 0 4px}.gd .faq p{margin:0}
.gd .srcs{font-size:15px}.gd .srcs li{margin:3px 0}
.gd .rel{display:grid;gap:10px;grid-template-columns:repeat(auto-fit,minmax(min(230px,100%),1fr));margin:10px 0}
.gd .rel a{display:block;background:#fff;border:1px solid #E3E8EF;border-radius:14px;padding:12px 14px;font-weight:700;text-decoration:none;color:#0E1A2B}
.gd .rel a:hover{border-color:#2F6FDB}.gd .rel small{display:block;font-weight:400;color:#505E75;font-size:14px;margin-top:2px}
.gd .fine{font-size:14px;color:#505E75;margin-top:26px}
.gd .cat{margin:28px 0 6px}.gd .cards{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(min(300px,100%),1fr))}
.gd .cards a{display:block;background:#fff;border:1px solid #E3E8EF;border-radius:16px;padding:14px 16px;text-decoration:none;color:#0E1A2B}
.gd .cards a:hover{border-color:#2F6FDB}.gd .cards b{display:block;font-size:17px;line-height:1.3}.gd .cards span{display:block;color:#505E75;font-size:15px;margin-top:4px}
.gd .kicker{margin:0 0 6px;font-size:14px;font-weight:700;color:#505E75}.gd .kicker a{color:#1F5FD0;text-decoration:none}
.gd .gvid{margin:0 0 22px}.gd .gvid video{display:block;width:100%;height:auto;aspect-ratio:16/9;border-radius:16px;background:#0E1A2B}
.gd .gvid figcaption{font-size:14.5px;color:#505E75;margin-top:8px}.gd .gvid details{margin-top:4px}.gd .gvid summary{cursor:pointer;color:#1F5FD0;font-weight:700;min-height:28px}
.gd .gvid details p{font-size:15.5px;color:#0E1A2B;background:#fff;border:1px solid #E3E8EF;border-radius:12px;padding:10px 14px}
.blog .tabs{display:flex;gap:8px;overflow-x:auto;padding:4px 2px 10px;margin:0 0 8px;scrollbar-width:thin}@media (min-width:700px){.blog .tabs{flex-wrap:wrap;overflow:visible}}
.blog .tabs button{flex:none;min-height:44px;padding:8px 16px;border-radius:999px;border:1px solid #C9D3E2;background:#fff;color:#0E1A2B;font:600 15px Public Sans,system-ui,sans-serif;cursor:pointer}
.blog .tabs button[aria-pressed=true]{background:#1F5FD0;border-color:#1F5FD0;color:#fff}.blog .tabs button:focus-visible{outline:3px solid #8FB4FF;outline-offset:2px}
.blog .posts{display:grid;gap:16px;grid-template-columns:repeat(auto-fill,minmax(min(300px,100%),1fr))}
.blog .post{display:flex;flex-direction:column;background:#fff;border:1px solid #E3E8EF;border-radius:18px;overflow:hidden;text-decoration:none;color:#0E1A2B}
.blog .post[hidden]{display:none}.blog .post:hover{border-color:#1F5FD0}.blog .post:focus-visible{outline:3px solid #8FB4FF;outline-offset:2px}
.blog .pthumb{position:relative;display:block;aspect-ratio:16/9;background:#E3ECFA}.blog .pthumb img{display:block;width:100%;height:100%;object-fit:cover}
.blog .pplay{position:absolute;right:12px;bottom:12px;width:44px;height:44px;border-radius:50%;background:#1F5FD0;display:flex;align-items:center;justify-content:center}.blog .pplay svg{width:22px;height:22px;fill:#fff}
.blog .pband{display:flex;align-items:flex-end;aspect-ratio:16/9;padding:14px 16px;font-weight:800;font-size:20px;color:#0E1A2B;background:#E8EFFB}
.blog .pb-medicines{background:#E6F2EC}.blog .pb-babies-and-kids{background:#FDF0E1}.blog .pb-food-and-pets{background:#EEF7DF}.blog .pb-cars{background:#E8EFFB}.blog .pb-home-and-seasons{background:#FDECEC}.blog .pb-scams-and-safety{background:#EFEAFB}
.pb-illnesses{background:#E4F2F6}
.blog .pbody{display:flex;flex-direction:column;gap:6px;padding:14px 16px 16px}.blog .pcat{font-size:13.5px;font-weight:700;color:#505E75}.blog .pbody b{font-size:18px;line-height:1.3}
.blog .pdesc{font-size:15px;color:#3E4B60}.blog .pmeta{font-size:13.5px;color:#505E75;margin-top:2px}
.gd .sr,.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
@media (max-width:560px){.gd h1{font-size:26px}.gd h2{font-size:20px}}
</style>"""

EMERGENCY = ('<p class="fine">This guide is general information, not medical advice. In an emergency, call 911. '
             'For a possible poisoning, call Poison Control at 1-800-222-1222. Sanivius checks the official sources listed above; '
             'always follow the instructions in the official notice and from your doctor, pharmacist or veterinarian.</p>')

G = []  # every guide, in hub order within its category


def guide(**kw):
    G.append(kw)


# ---------------------------------------------------------------- Babies and kids
guide(
    slug="check-car-seat-recall", cat="Babies and kids",
    title="How to check if your car seat is recalled",
    seo="How to check if your car seat is recalled",
    desc="Find your car seat’s model number and date, look it up on NHTSA in two minutes, and know what to do if it’s recalled. Plain steps for parents and grandparents.",
    card="Find the label, look it up on NHTSA in two minutes, and what to do if it’s recalled.",
    quick="""<p>Find the label on your car seat, then look it up at <a href="https://www.nhtsa.gov/recalls">NHTSA.gov/recalls</a> (choose Car seats) or call NHTSA’s Vehicle Safety Hotline at <b>888-327-4236</b>. You need four things from the label:</p>
<ol><li>Manufacturer (brand)</li><li>Model name</li><li>Model number</li><li>Date of manufacture</li></ol>
<p>If it’s recalled, the maker must fix the problem for free, usually with a repair kit or replacement.</p>""",
    sections=[
        ("Find the label on your car seat", """<p>Every car seat has a white sticker with the details you need. Look on the sides, back or bottom of the seat, and on the base of an infant seat. Some details are also printed on the plastic shell.</p>
<div class="tip"><b>Tip:</b> take a photo of the label and keep it on your phone. You’ll need it for recall checks, registration and if you ever sell or pass on the seat.</div>
<p>The model number matters most. Many seats share a brand and a similar name, and recalls often cover only certain model numbers made between certain dates.</p>"""),
        ("Look it up in two minutes", """<ol>
<li>Go to <a href="https://www.nhtsa.gov/recalls">NHTSA.gov/recalls</a> and choose <b>Car seats</b>.</li>
<li>Pick the manufacturer, then the model name and model number from the lists.</li>
<li>Check whether any recall covers your model, and compare the date range with the date of manufacture on your label.</li>
<li>If you can’t find your model, check the manufacturer’s website or call the number on the label.</li></ol>
<p>Prefer the phone? NHTSA’s hotline at 888-327-4236 can check for you.</p>"""),
        ("What the result means", """<table><tr><th>What you see</th><th>What it means</th></tr>
<tr><td>No recalls for your model</td><td>No safety recall has been issued for that model number. Register the seat so the maker can reach you if one is issued later.</td></tr>
<tr><td>A recall for your model, but your date is outside the range</td><td>Your seat isn’t covered. Keep the label photo in case the recall is expanded.</td></tr>
<tr><td>A recall covers your model and date</td><td>Your seat is affected. Read what the recall says to do, and contact the maker for the free remedy.</td></tr></table>"""),
        ("If your car seat is recalled", """<ol>
<li><b>Read the recall notice.</b> It says what’s wrong and whether you can keep using the seat while you wait for the fix.</li>
<li><b>Contact the manufacturer</b> through its website or the phone number on the label. Ask for the remedy, which is free.</li>
<li><b>Install the fix as soon as it arrives</b>, following the maker’s instructions.</li></ol>
<div class="warn">Don’t switch to a seat belt alone while you wait, unless the notice tells you to stop using the seat. NHTSA has long advised that using a recalled seat is almost always safer than a child riding in a seat belt alone, as long as the notice says it can still be used. Many problems are minor, but every recall should be fixed.</div>"""),
        ("Register your car seat so you hear about recalls first", """<p>Registration lets the manufacturer contact you directly if a recall is issued. It takes about two minutes:</p>
<ul><li>Mail the registration card that came with the seat (postage is usually prepaid), or</li><li>Register on the manufacturer’s website with the model number and date of manufacture from the label.</li></ul>
<p>Registering doesn’t sign you up for marketing. It only gives the maker a way to reach you about safety.</p>"""),
        ("Using a secondhand car seat", """<p>Before using a seat from a friend, relative or resale shop, check four things:</p>
<ul><li><b>Recalls:</b> look up the model number as above.</li><li><b>Expiration:</b> most seats have an expiration date on the label or in the manual. Don’t use an expired seat.</li>
<li><b>Crash history:</b> ask whether it has been in a crash, and follow the maker’s guidance on replacing seats after a crash.</li>
<li><b>Parts and labels:</b> make sure the label, manual and all parts are there, with no cracks or frayed straps.</li></ul>"""),
    ],
    faqs=[
        ("Is a recalled car seat still safe to use?", "Often yes, while you wait for the fix, but only if the recall notice says the seat can still be used. Read the notice. If it says to stop using the seat, follow that instruction and contact the maker right away."),
        ("Do I have to pay to fix a recalled car seat?", "No. When a car seat is recalled for a safety defect, the manufacturer must fix it for free, usually by sending a repair kit, replacing the seat or giving a refund."),
        ("How do I know if I registered my car seat?", "If you’re not sure, register again on the manufacturer’s website. It does no harm and takes about two minutes."),
        ("Can I sell or give away a recalled car seat?", "Don’t pass on a recalled seat until it has been fixed. Tell the new owner about the recall and give them the label details so they can check and register it."),
    ],
    sources=[("NHTSA: Recalls lookup for vehicles, car seats and equipment", "https://www.nhtsa.gov/recalls"),
             ("Safe Kids Worldwide: Register your car seat and check for recalls", "https://www.safekids.org/node/30774"),
             ("Indiana University School of Medicine: Car seat recalls", "https://preventinjury.medicine.iu.edu/child-passenger-safety/selecting-the-best-car-seat/recalls")],
    cta=("Let Sanivius watch your car seat", "Add your car seat to My household and Sanivius checks NHTSA for new recalls twice a day. You get an alert if one matches.", "./#setup", "Add your car seat"),
    related=["safe-sleep-baby-product-recalls", "check-car-recall-by-vin", "check-food-recall"],
)

guide(
    slug="safe-sleep-baby-product-recalls", cat="Babies and kids",
    title="Safe sleep for babies: cribs, bassinets and baby product recalls",
    seo="Safe baby sleep: crib and bassinet recalls",
    desc="What a safe baby sleep space looks like, which products are banned, and how to check cribs, bassinets and secondhand baby gear for recalls.",
    card="What’s safe, what’s banned, and how to check cribs and secondhand baby gear for recalls.",
    quick="""<p>Put your baby to sleep <b>on their back, on a firm, flat surface</b> in a crib, bassinet, play yard or bedside sleeper that meets federal safety standards, with <b>only a fitted sheet</b>. The US Consumer Product Safety Commission (CPSC) sums it up as “bare is best.”</p>
<ul><li>Inclined sleepers and padded crib bumpers are banned.</li><li>Check every sleep product, new or secondhand, for recalls at <a href="https://www.cpsc.gov/Recalls">CPSC.gov/Recalls</a> and <a href="https://www.saferproducts.gov">SaferProducts.gov</a>.</li><li>Register baby products so the maker can contact you about a recall.</li></ul>""",
    sections=[
        ("What a safe sleep space looks like", """<ul><li><b>A product made for sleep:</b> a crib, bassinet, play yard or bedside sleeper that meets federal requirements.</li>
<li><b>Bare is best:</b> nothing but a fitted sheet. No pillows, blankets, quilts, stuffed toys or bumpers.</li>
<li><b>Back to sleep:</b> always place your baby on their back.</li>
<li><b>Flat, not tilted:</b> if your baby falls asleep in a swing, bouncer, lounger or car seat, move them to a crib, bassinet or play yard.</li></ul>
<p>CPSC also advises against weighted blankets and weighted swaddles for babies.</p>"""),
        ("Products that are banned", """<p>Under the federal Safe Sleep for Babies Act, <b>inclined sleepers for infants</b> and <b>padded crib bumpers</b> have been banned hazardous products since November 12, 2022, no matter when they were made. If you have one, stop using it. Don’t sell it or give it away.</p>
<div class="warn">Some banned products are still sold online by sellers who ignore the law. A product being for sale doesn’t mean it’s legal or safe.</div>"""),
        ("How to check baby gear for recalls", """<ol><li>Find the brand, model name or number, and the date of manufacture. These are usually on a label on the product or in the manual.</li>
<li>Search <a href="https://www.cpsc.gov/Recalls">CPSC.gov/Recalls</a> by brand or product type, such as “bassinet” or “play yard.”</li>
<li>Also search <a href="https://www.saferproducts.gov">SaferProducts.gov</a>, CPSC’s public database of recalls and safety reports.</li>
<li>Compare the model numbers and dates in the recall with your label.</li></ol>
<div class="tip"><b>Secondhand gear:</b> always check hand-me-downs and resale items before use. It’s illegal to sell recalled products, but they still turn up at yard sales and online.</div>"""),
        ("If a baby product is recalled", """<ol><li><b>Stop using it right away</b> unless the notice says otherwise.</li>
<li><b>Follow the recall instructions</b> for a refund, replacement or repair kit. The company named in the notice handles the remedy.</li>
<li><b>Don’t pass it on.</b> Don’t sell, donate or give away a recalled product.</li></ol>"""),
        ("Register your baby products", """<p>Cribs, bassinets, play yards, high chairs, strollers and other baby gear usually come with a registration card. Mail it or register on the maker’s website so they can reach you directly about a recall. You can also sign up for recall emails at <a href="https://www.cpsc.gov/Recalls">CPSC.gov</a>.</p>"""),
    ],
    faqs=[
        ("Is a used crib safe?", "It can be, if it meets current federal crib standards, has all its parts and no recalls. Cribs made before the current standard took effect in June 2011 may not meet it, so check the label date and look the model up on CPSC before using it."),
        ("Are crib bumpers allowed?", "No. Padded crib bumpers are banned under the Safe Sleep for Babies Act because they can block a baby’s breathing."),
        ("Can my baby sleep in a swing or bouncer?", "No. Babies who fall asleep in a swing, bouncer, lounger or car seat should be moved to a firm, flat crib, bassinet or play yard."),
        ("How do I get recall alerts for baby products?", "Register each product with the maker, sign up for CPSC recall emails, or add the product to Sanivius, which checks CPSC recalls for you."),
    ],
    sources=[("CPSC: Safe Sleep dos and don’ts", "https://cpsc.gov/SafeSleep"),
             ("CPSC: Rules banning inclined sleepers and crib bumpers (2023)", "https://cpsc.gov/Newsroom/News-Releases/2023/CPSC-Approves-Rules-Implementing-Bans-on-Inclined-Sleepers-for-Infants-and-Crib-Bumpers"),
             ("CPSC: Safe Sleep for Babies Act guidance", "https://www.cpsc.gov/Business--Manufacturing/Business-Education/Business-Guidance/Safe-Sleep-for-Babies-Act-Business-Guidance"),
             ("CPSC: Check your baby’s sleep space (Baby Safety Month)", "https://www.cpsc.gov/Newsroom/News-Releases/2023/CPSC-Urges-Parents-and-Caregivers-to-Check-Babys-Sleep-Space-During-Baby-Safety-Month-Shares-Dos-and-Donts-for-Infant-Sleep-Safety")],
    cta=("Get alerts for your baby gear", "Add your crib, bassinet, stroller or car seat to My household. Sanivius checks CPSC and NHTSA recalls twice a day and tells you if one matches.", "./#setup", "Add your baby gear"),
    related=["check-car-seat-recall", "check-food-recall", "scams-targeting-older-adults"],
)

# ---------------------------------------------------------------- Medicines
guide(
    slug="manage-parent-medicines-long-distance", cat="Medicines",
    title="How to manage a parent’s medicines when you live in another state",
    seo="Managing a parent’s medicines from afar",
    desc="A plan for long-distance caregivers: one complete medicine list, permission to talk with the pharmacy, reminders, refills and the warning signs to act on.",
    card="One medicine list, permission to talk with the pharmacy, reminders, refills and warning signs.",
    quick="""<ol><li><b>Build one complete list</b> of every prescription, over-the-counter medicine, vitamin and supplement.</li>
<li><b>Get written permission</b> to talk with your parent’s doctors and pharmacy, and ask about portal access.</li>
<li><b>Use one pharmacy</b> and ask the pharmacist to review the whole list.</li>
<li><b>Set up reminders and refills</b> that you can see from a distance.</li>
<li><b>Name a local helper</b> for pill organizers, pickups and check-ins.</li>
<li><b>Watch for recalls and shortages</b> of the medicines on the list.</li></ol>""",
    sections=[
        ("Start with one complete medicine list", """<p>Most medicine problems start with an incomplete list. On your next visit or video call, gather every bottle and box in the house, including those in the bathroom, kitchen, purse and car.</p>
<p>For each one, write down:</p>
<ul><li>The name and strength, exactly as on the label</li><li>How much and when it’s taken, and what it’s for</li><li>Who prescribed it, and the pharmacy</li><li>The expiration date</li></ul>
<div class="tip"><b>Don’t forget over-the-counter products.</b> Sleep aids, pain relievers and supplements can interact with prescriptions or double up on the same ingredient. For example, some nighttime pain relievers contain the same ingredient as a regular pain reliever.</div>"""),
        ("Get permission to talk with doctors and the pharmacy", """<p>Ask your parent to give written permission for their doctors and pharmacy to speak with you. Offices have their own forms. Also ask about <b>proxy access</b> to their online patient portal, which lets you see medicine lists, refills and messages.</p>
<p>It helps to have this in place before an emergency, when there’s no time to sort it out.</p>"""),
        ("Use one pharmacy and ask for a review", """<p>Filling everything at one pharmacy lets the pharmacist spot duplicates and interactions across all prescriptions. Then ask for a full review, sometimes called a “brown bag” review, where your parent brings every medicine in for the pharmacist to check.</p>
<p>Ask the pharmacy about:</p>
<ul><li><b>Refill synchronization</b>, so all refills are due on the same day each month</li><li><b>90-day supplies or mail order</b> for long-term medicines, if the plan allows</li><li><b>Easy-open caps and large-print labels</b></li></ul>"""),
        ("Set up reminders and organizers", """<ul><li><b>A weekly pill organizer</b>, filled by your parent, a local helper or a home nurse</li>
<li><b>Reminders on a phone or app</b> that your parent can mark as taken, and that family can see</li>
<li><b>A refill plan:</b> know when each medicine runs out, so nobody discovers an empty bottle on a Friday night</li></ul>
<p>Never change doses or stop a medicine without talking to the doctor or pharmacist, even if it seems to be causing a problem.</p>"""),
        ("Build a long-distance team", """<p>Long-distance caregiving works best as teamwork. Decide who does what:</p>
<ul><li>A <b>local helper</b> (sibling, neighbor, friend or paid aide) for pill organizers, pharmacy pickups and quick visits</li>
<li>A <b>main contact</b> for doctors and the pharmacy, usually the person with permission</li>
<li>A shared place for the medicine list, so everyone works from the same version</li></ul>"""),
        ("Warning signs to act on", """<p>Call the doctor or pharmacist if you notice:</p>
<ul><li>New confusion, dizziness, falls or unusual sleepiness</li><li>Pills left over or running out early, or bottles from different pharmacies</li><li>Duplicate medicines, or a new medicine nobody told you about</li><li>Skipped doses because of cost, side effects or trouble opening bottles</li></ul>
<div class="warn">If your parent has trouble breathing, chest pain, signs of a stroke or a possible overdose, call 911. For a possible poisoning, call Poison Control at 1-800-222-1222.</div>"""),
        ("Stay ahead of recalls and shortages", """<p>Medicines can be recalled or go into shortage. Keep the list handy so you can check quickly, and use a tool that watches for you. When a medicine is recalled, it usually affects specific lot numbers, so compare the lot on the bottle with the notice before acting, and talk to the pharmacist before stopping anything.</p>"""),
    ],
    faqs=[
        ("Can my parent’s pharmacy talk to me?", "Privacy rules often allow pharmacists and doctors to talk with family members who are involved in a person’s care, but practices vary. Written permission from your parent avoids problems and delays."),
        ("What should a medicine list include?", "Every prescription, over-the-counter medicine, vitamin and supplement, with the strength, how and when it’s taken, what it’s for, who prescribed it and the pharmacy. Add allergies and the doctors’ phone numbers."),
        ("What if my parent doesn’t want help?", "Start small and respect their choices. Offer help with one thing, like refills or a printed list for appointments, and involve their doctor, who can explain why a review matters."),
        ("How do I know if my parent’s medicine is recalled?", "Check FDA recall notices, ask the pharmacy, or add the medicines to Sanivius, which checks FDA recalls and shortages twice a day. Medicine names stay on your phone."),
    ],
    sources=[("MedlinePlus Magazine (NIH): Strategies for long-distance caregiving", "https://magazine.medlineplus.gov/article/helping-from-miles-away-strategies-for-long-distance-caregiving"),
             ("Mayo Clinic: Tips for long-distance caregivers", "https://mayoclinic.org/connected-care/tips-for-long-distance-caregivers/cpt-20543403?p=1"),
             ("Mayo Clinic Health System: Managing medications for aging parents", "https://www.mayoclinichealthsystem.org/hometown-health/featured-topic/5-tips-for-managing-medications-for-aging-parents-during-a-pandemic"),
             ("Health in Aging (American Geriatrics Society): Long-distance caregiving tip sheet", "https://www.healthinaging.org/tools-and-tips/tip-sheet-long-distance-caregiving"),
             ("AARP: A survival guide to medication management", "https://www.aarp.org/caregiving/health/info-2020/medication-management.html")],
    cta=("Keep Mom’s medicines on track from anywhere", "Add each medicine with its reminder times. Sanivius reminds them, watches for recalls and shortages, and lets you share the list with family. Medicine names stay on the phone.", "./#setup", "Set up a household"),
    related=["medicine-shortage-what-to-do", "heat-wave-older-adults", "scams-targeting-older-adults"],
)

guide(
    slug="medicine-shortage-what-to-do", cat="Medicines",
    title="What to do when your medicine is in short supply",
    seo="Medicine shortage? What to do next",
    desc="Can’t get your prescription? How to tell a local gap from a national shortage, check FDA’s list, find stock, ask about alternatives and avoid risky sellers.",
    card="Find stock, check FDA’s shortage list, ask about alternatives and avoid risky online sellers.",
    quick="""<ol><li><b>Ask your pharmacy to check other locations</b>, or call a few other pharmacies. It may be a local supply problem.</li>
<li><b>Check FDA’s Drug Shortages Database</b> by the generic name or active ingredient.</li>
<li><b>Ask your pharmacist or doctor about options</b>, like a different strength, form or similar medicine.</li>
<li><b>Don’t stop, split or stretch doses</b> without asking your doctor.</li>
<li><b>Avoid unverified online sellers</b>, which may sell fake medicines.</li></ol>""",
    sections=[
        ("Local supply problem or national shortage?", """<p>FDA says that when you can’t find a medicine, it may be a <b>temporary, local supply issue</b> rather than a national shortage. Your pharmacy may simply be waiting on its next delivery.</p>
<ul><li>Ask the pharmacist when they expect more, and whether another branch has it.</li><li>Call a few other pharmacies, including grocery-store and independent ones.</li><li>Ask whether they can fill part of the prescription now and the rest later.</li></ul>"""),
        ("Check FDA’s shortage list", """<p>Search the <a href="https://www.fda.gov/drugshortages">FDA Drug Shortages Database</a> by the <b>generic name or active ingredient</b>, not the brand. For example, search “semaglutide” rather than a brand name. The listing shows the status and, often, which makers have supply.</p>
<p>If your medicine isn’t listed but you can’t find it anywhere, you can report it to FDA through its public shortage portal or by email at drugshortages@fda.hhs.gov. Early reports help FDA act sooner.</p>"""),
        ("Questions to ask your pharmacist and doctor", """<ul><li>Is there a different strength, package size or form (tablet, liquid, patch) I can use instead?</li>
<li>Is there a similar medicine that would work for me, and will my insurance cover it?</li>
<li>Is this shortage expected to be short or long? That changes the best option.</li>
<li>Can the prescription be transferred to a pharmacy that has it in stock?</li></ul>
<p>When a medicine is on FDA’s shortage list, a licensed compounding pharmacy may be able to make a version of it under certain federal rules. Ask your doctor whether that’s appropriate for you.</p>"""),
        ("Stay safe while you wait", """<div class="warn"><b>Don’t stop, split or stretch your doses</b> to make a supply last, unless your doctor tells you to. For some medicines, stopping suddenly is dangerous.</div>
<p>Be very careful with websites and ads offering hard-to-find medicines, especially at unusual prices. During shortages, fake and unsafe medicines are more common. Use only licensed pharmacies that require a prescription.</p>"""),
        ("Plan ahead for the next refill", """<ul><li>Request refills as early as your plan allows, rather than on the last day.</li><li>Keep a note of the generic name, strength and any alternatives your doctor approved.</li><li>Watch for shortage news about your medicines, so you hear early.</li></ul>"""),
    ],
    faqs=[
        ("Why are there drug shortages?", "Shortages can come from manufacturing or quality problems, delays, a maker stopping production, or a sudden jump in demand. Some medicines are made by only a few companies, so one problem can affect supply nationwide."),
        ("Can FDA make a company produce more?", "No. FDA can’t require a company to make a drug or make more of it. It works with makers to speed up production, finds other suppliers and can extend expiration dates when data supports it."),
        ("Is it safe to switch to another brand or generic?", "Often, but ask your pharmacist or doctor first. They can confirm the dose and form are right for you and check for interactions."),
        ("How do I know when my medicine is back?", "Ask your pharmacy to call you, check FDA’s database, or add the medicine to Sanivius, which checks FDA’s shortage list for your medicines."),
    ],
    sources=[("FDA: Frequently asked questions about drug shortages", "https://www.fda.gov/Drugs/DrugSafety/DrugShortages/ucm050796.htm"),
             ("FDA: Drug Shortages (database and reporting)", "https://www.fda.gov/drugshortages"),
             ("FDA: 7 things to know about drug shortage management", "https://www.fda.gov/drugs/news-events-human-drugs/7-things-know-about-drug-shortage-management"),
             ("FDA: Compounding when drugs are on FDA’s drug shortages list", "https://www.fda.gov/drugs/human-drug-compounding/compounding-when-drugs-are-fdas-drug-shortages-list"),
             ("FDA: What FDA cannot require of drug makers (infographic)", "https://www.fda.gov/Drugs/DrugSafety/DrugShortages/ucm441585.htm")],
    cta=("Hear about shortages before your refill", "Add your family’s medicines to My household. Sanivius checks FDA’s shortage list and recalls twice a day, and warns you early so you can plan the next refill.", "./#setup", "Add your medicines"),
    related=["manage-parent-medicines-long-distance", "check-food-recall", "scams-targeting-older-adults"],
)

# ---------------------------------------------------------------- Food and pets
guide(
    slug="check-food-recall", cat="Food and pets",
    title="How to find out if food in your kitchen is recalled",
    seo="How to check if your food is recalled",
    desc="Match the brand, size, UPC and lot or best-by date with FDA and USDA notices, then don’t eat it, return or toss it, clean up, and know when to call a doctor.",
    card="Match the codes on the package, then what to do: return or toss it, clean up, and watch for symptoms.",
    quick="""<p>Check <a href="https://www.foodsafety.gov/recalls">FoodSafety.gov/recalls</a>, which lists recalls from both FDA and USDA. Compare <b>every</b> detail with your package: brand, product name, size, UPC code, and the lot or best-by date.</p>
<p>If it matches: <b>don’t eat it or open it</b>, return it to the store for a refund or throw it away in a sealed bag, then wash anything it touched with hot, soapy water. If someone ate it and feels sick, call a doctor and mention the recall.</p>""",
    sections=[
        ("Who announces food recalls", """<ul><li><b>USDA’s Food Safety and Inspection Service (FSIS)</b> handles meat, poultry and some egg products.</li>
<li><b>FDA</b> handles most other foods, including produce, dairy, packaged foods, seafood, baby formula and supplements.</li></ul>
<p>You don’t need to know which agency is in charge. FoodSafety.gov shows recalls from both.</p>"""),
        ("Match the details on your package", """<p>Recalls are usually narrow. A recall of one product doesn’t mean every product from that brand is affected. Compare these details with the notice:</p>
<table><tr><th>Detail</th><th>Where to find it</th></tr>
<tr><td>Brand and product name</td><td>Front of the package</td></tr>
<tr><td>Size or weight</td><td>Front or bottom of the package</td></tr>
<tr><td>UPC code</td><td>The numbers under the barcode</td></tr>
<tr><td>Lot, batch or production code</td><td>Printed or stamped near the date, often on the top, bottom or side</td></tr>
<tr><td>Best-by, use-by or sell-by date</td><td>Usually next to the lot code</td></tr></table>
<p>If any detail doesn’t match the notice, your product isn’t part of that recall.</p>"""),
        ("If your food is recalled", """<ol><li><b>Don’t eat it, and don’t open it</b> to check. Germs that cause food poisoning usually can’t be seen, smelled or tasted.</li>
<li><b>Don’t feed it to pets.</b> Pets can get sick too.</li>
<li><b>Return it or throw it away.</b> Many stores give a full refund. If you throw it out, wrap it securely or seal it in a bag first.</li>
<li><b>Follow the notice.</b> It says exactly what to do with that product.</li></ol>"""),
        ("Clean up after a recalled food", """<p>If the food was in your fridge or you prepared it, wash shelves, drawers, cutting boards, dishes and utensils it touched with hot, soapy water, then rinse. Wash your hands for 20 seconds with soap and warm water after handling it.</p>"""),
        ("If someone already ate it", """<p>Don’t panic, and check the notice: it says what the risk is. Watch for symptoms such as fever, diarrhea, vomiting and stomach cramps. Call a doctor if symptoms appear, and tell them about the recall. Get care quickly for babies, older adults, pregnant people and anyone with a weakened immune system.</p>"""),
        ("Allergen recalls", """<p>Some recalls are for an <b>undeclared allergen</b>, such as milk, eggs, peanuts or wheat that isn’t on the label. These foods are dangerous for people with that allergy. If no one in your household has that allergy, the food is generally safe for them, but check the notice.</p>"""),
    ],
    faqs=[
        ("Does a recall mean everything from that brand is unsafe?", "No. Recalls are usually limited to specific products, sizes, lots and dates. Check every detail on your package against the notice."),
        ("Can I get my money back for recalled food?", "Usually. Many stores give a full refund for recalled products. The notice may also explain how to get a refund from the company."),
        ("What do Class I, II and III recalls mean?", "FDA ranks recalls by risk. Class I is the most serious: the product could cause serious health problems or death. Class II could cause temporary or reversible health problems. Class III is unlikely to cause health problems but breaks a rule, such as a labeling error."),
        ("How can I hear about food recalls automatically?", "Sign up for recall emails from FDA and USDA, or add the foods and allergies you care about to Sanivius, which checks FDA and USDA recalls for you."),
    ],
    sources=[("FoodSafety.gov: Recalls and outbreaks", "https://www.foodsafety.gov/recalls"),
             ("FoodSafety.gov: What do you do if you have a recalled product?", "https://www.foodsafety.gov/blog/dorecalledproduct.html"),
             ("FDA: Food recalls, what you need to know", "https://www.fda.gov/food/buy-store-serve-safe-food/food-recalls-what-you-need-know"),
             ("Washington State Department of Health: About food recalls", "https://doh.wa.gov/YouandYourFamily/FoodSafety/Recalls/AboutFoodRecalls")],
    cta=("Scan it instead of squinting at codes", "Scan a barcode with Sanivius and it checks FDA and USDA recalls for that exact product. Add your family’s allergies to get alerts for undeclared allergens.", "./#quick", "Check a product"),
    related=["check-pet-food-recall", "check-car-seat-recall", "medicine-shortage-what-to-do"],
)

guide(
    slug="check-pet-food-recall", cat="Food and pets",
    title="How to check if your pet’s food is recalled",
    seo="How to check if your pet food is recalled",
    desc="Match your pet food’s brand, UPC, lot and best-by date with FDA’s recall list, then stop feeding it, call your vet, get a refund and report illness to FDA.",
    card="Check FDA’s list, match the lot number, then stop feeding it, call your vet and report illness.",
    quick="""<p>Compare the <b>brand, product name, UPC, lot number and best-by date</b> on your pet’s food or treats with FDA’s <a href="https://www.fda.gov/animal-veterinary/safety-health/recalls-withdrawals">Animal and Veterinary Recalls</a> list. If it matches:</p>
<ol><li>Stop feeding it right away.</li><li>Keep the package, or a photo of the label and codes.</li><li>Call your veterinarian, especially if your pet seems unwell.</li><li>Return it for a refund or throw it away securely.</li><li>Report any illness to FDA through its <a href="https://www.fda.gov/petfoodcomplaints">pet food complaint page</a>.</li></ol>""",
    sections=[
        ("Find the codes on your pet food", """<p>Pet food recalls usually cover specific lots, not every bag of a brand. Look for:</p>
<ul><li><b>Lot number</b>, usually printed near the best-by date: on the back or bottom of a bag, or the bottom of a can</li><li><b>Best-by date</b></li><li><b>UPC</b>, the numbers under the barcode</li><li><b>Exact product name and size</b>, such as the flavor and bag weight</li></ul>
<div class="tip"><b>Tip:</b> if you pour dry food into a storage bin, keep the original bag or take a photo of the codes first. FDA notes that many owners transfer food to other containers, which makes recalls hard to check.</div>"""),
        ("Where to check", """<ul><li><a href="https://www.fda.gov/animal-veterinary/safety-health/recalls-withdrawals">FDA Animal and Veterinary Recalls and Withdrawals</a>, the official federal list of pet food and treat recalls</li>
<li><a href="https://www.fda.gov/animal-veterinary/news-events/outbreaks-and-advisories">FDA Outbreaks and Advisories</a>, for active investigations and cautions</li><li>The pet food company’s website or customer service line</li></ul>"""),
        ("If your pet’s food is recalled", """<ol><li><b>Stop feeding it</b>, including treats from the same recall.</li>
<li><b>Call your veterinarian</b> and say why the food was recalled, even if your pet seems fine. Your vet can tell you what to watch for.</li>
<li><b>Wash bowls, scoops and storage bins</b> with hot, soapy water, and wash your hands. Some recalls, such as for Salmonella, can also make people sick.</li>
<li><b>Get a refund</b> from the store or company, or throw the food away securely so wildlife and other pets can’t get to it.</li></ol>"""),
        ("Signs your pet may be sick", """<p>Signs depend on the reason for the recall. Call your vet if your pet:</p>
<ul><li>Suddenly refuses to eat the food</li><li>Has vomiting or diarrhea</li><li>Seems unusually tired, weak or uncomfortable after eating, especially after starting a new bag</li></ul>
<p>If you think your pet ate something toxic, call your vet or the ASPCA Animal Poison Control Center at (888) 426-4435 (a fee may apply).</p>"""),
        ("Report a problem to FDA", """<p>If your pet got sick and you suspect the food, report it to FDA through the Safety Reporting Portal, linked from FDA’s <a href="https://www.fda.gov/petfoodcomplaints">pet food complaint page</a>. Anyone can report, and treats and chews count too. Keep the package and any vet records, which help FDA investigate.</p>"""),
    ],
    faqs=[
        ("Are all bags of a recalled pet food affected?", "Usually not. Most recalls cover specific lot numbers and dates. Match the codes on your package with the recall notice."),
        ("Do treats and chews get recalled too?", "Yes. FDA treats anything a pet eats that isn’t a drug as pet food, including treats, chews and supplements."),
        ("Should I switch brands after a recall?", "Look at why the food was recalled and how the company handled it. Your veterinarian can help you choose a food that fits your pet."),
        ("How can I get pet food recall alerts?", "Check FDA’s recall list, sign up for alerts from the brand, or add your pet’s food to Sanivius, which checks FDA recalls for you."),
    ],
    sources=[("FDA: Animal and Veterinary Recalls and Withdrawals", "https://www.fda.gov/animal-veterinary/safety-health/recalls-withdrawals"),
             ("FDA: How to report a pet food complaint", "https://www.fda.gov/petfoodcomplaints"),
             ("FDA: Pet Food Safety Reporting Portal FAQ", "https://www.fda.gov/animal-veterinary/report-problem/pet-food-safety-reporting-portal-frequently-asked-questions"),
             ("ASPCA: Should I worry if my pet’s food is recalled?", "https://www.aspca.org/news/should-i-worry-if-my-pets-food-recalled")],
    cta=("Let Sanivius watch your pet’s food", "Add your pet and their food brand to My household. Sanivius checks FDA pet food recalls twice a day and alerts you if one matches.", "./#setup", "Add your pet"),
    related=["check-food-recall", "check-car-seat-recall", "scams-targeting-older-adults"],
)

# ---------------------------------------------------------------- Cars
guide(
    slug="check-car-recall-by-vin", cat="Cars",
    title="How to check if your car has an open safety recall",
    seo="How to check your car for recalls by VIN",
    desc="Find your 17-character VIN, check NHTSA for unrepaired recalls in a minute, understand the result and get the free repair, plus ‘do not drive’ warnings.",
    card="Find your VIN, check NHTSA in a minute, and get the free repair.",
    quick="""<p>Enter your 17-character <b>VIN</b> or license plate at <a href="https://www.nhtsa.gov/recalls">NHTSA.gov/recalls</a>. The VIN is on the lower left of your windshield, visible from outside. If you see “<b>0 unrepaired recalls associated with this VIN</b>,” there’s nothing to fix. If a recall shows up, call a dealer for your brand to book the repair, which is free.</p>""",
    sections=[
        ("Find your VIN", """<p>Your vehicle identification number (VIN) is a 17-character code unique to your car. Look:</p>
<ul><li>On the dashboard, lower left of the windshield, visible from outside</li><li>On the driver’s door jamb sticker</li><li>On your registration card or insurance card</li></ul>"""),
        ("Check for recalls in a minute", """<ol><li>Go to <a href="https://www.nhtsa.gov/recalls">NHTSA.gov/recalls</a>.</li><li>Enter your VIN or license plate and state.</li><li>Read the result. It lists any recall that hasn’t been repaired on your car.</li></ol>
<p>Searching by VIN is the most accurate way to check. Two cars of the same make, model and year can be covered by different recalls, depending on where and when they were built.</p>"""),
        ("What the result means", """<table><tr><th>What you see</th><th>What it means</th></tr>
<tr><td>0 unrepaired recalls associated with this VIN</td><td>No open recall on your car. Either none were issued, or they’ve been fixed.</td></tr>
<tr><td>One or more recalls listed as unrepaired</td><td>Your car needs a free repair. The listing explains the problem and the fix.</td></tr>
<tr><td>Recall issued, remedy not yet available</td><td>The fix isn’t ready yet. Follow any safety advice in the notice, and the maker will contact you when it is.</td></tr></table>"""),
        ("Get the free repair", """<ol><li>Call any authorized dealer for your brand and give them your VIN and the recall number.</li><li>Ask how long the repair takes and whether parts are in stock.</li><li>Keep the paperwork showing the recall was completed.</li></ol>
<div class="warn"><b>“Do not drive” and “park outside” warnings:</b> some recalls tell owners not to drive the car or to park it away from buildings until it’s fixed, for example because of airbag or fire risks. Follow those instructions, and ask the dealer or maker about towing or other help.</div>"""),
        ("Buying or selling a used car", """<p>Always check the VIN before buying a used car. Open recalls can be fixed for free after you buy it, but you’ll want to know first. If you’re selling, check and fix open recalls so the next owner is safe.</p>"""),
        ("Don’t forget tires and car seats", """<p>Recalls also cover tires, car seats and other vehicle equipment. You can check those on the same NHTSA site. NHTSA suggests registering your vehicle, tires and car seats and checking for recalls twice a year.</p>"""),
    ],
    faqs=[
        ("Do I have to pay for a recall repair?", "No. Safety recall repairs are done for free at authorized dealers for your vehicle’s brand."),
        ("Can I drive my car if it has an open recall?", "It depends on the recall. Many are safe to drive until the repair, but some tell you not to drive the car. Read the notice for your recall and follow it."),
        ("Why didn’t I get a recall letter?", "Letters go to the registered owner on file and can be missed after a move or a used-car purchase. That’s why it’s worth checking your VIN yourself."),
        ("How often should I check for recalls?", "At least twice a year, and before buying a used car. Or add your car to Sanivius, which checks NHTSA for you."),
    ],
    sources=[("NHTSA: Check for recalls by VIN or license plate", "https://www.nhtsa.gov/recalls"),
             ("NHTSA: Recalls look-up by VIN", "https://vinrcl.safercar.gov"),
             ("New Jersey MVC: Check if your vehicle has a recall", "https://www.nj.gov/mvc/vehicles/recall.htm"),
             ("Florida HSMV: Vehicle safety recalls", "https://www.flhsmv.gov/recalls")],
    cta=("Never miss a car recall again", "Add your car to My household. Sanivius checks NHTSA recalls twice a day and alerts you if a new one covers your make, model and year.", "./#setup", "Add your car"),
    related=["check-car-seat-recall", "scams-targeting-older-adults", "heat-wave-older-adults"],
)

# ---------------------------------------------------------------- Home and seasons
guide(
    slug="flu-covid-rsv-activity-near-me", cat="Home and seasons",
    title="How to tell if flu, COVID or RSV is rising where you live",
    seo="Flu, COVID and RSV near me: how to check",
    desc="Where to see flu, COVID-19 and RSV activity for your state, what the levels mean, and how to use them to protect babies, older adults and higher-risk family.",
    card="Where to see activity for your state, what the levels mean, and how to protect higher-risk family.",
    quick="""<p>Check CDC’s <a href="https://www.cdc.gov/respiratory-viruses/data/index.html">Respiratory Illnesses Data Channel</a>, which shows activity levels for flu, COVID-19 and RSV in every state, from very low to very high. It’s updated <b>weekly, on Fridays</b>. Your state health department’s dashboard often adds county detail, and wastewater data can show a rise earlier.</p>
<p>When levels are high where your family lives, take extra care around babies, older adults and anyone with a chronic condition.</p>""",
    sections=[
        ("Where to look", """<ul><li><b>CDC Respiratory Illnesses Data Channel:</b> state activity levels for respiratory illness overall, and for flu, COVID-19 and RSV.</li>
<li><b>Your state health department:</b> most have a respiratory virus dashboard, often with regional or county data.</li>
<li><b>Wastewater data:</b> virus levels in sewage can rise before people go to the doctor, giving an early signal.</li></ul>"""),
        ("What the activity levels mean", """<p>CDC measures overall respiratory illness activity by how many emergency room visits are for illnesses like flu, COVID-19 and RSV, compared with quiet weeks. The levels run from <b>very low</b> to <b>very high</b>.</p>
<p>CDC also tracks the share of lab tests that come back positive for each virus. Rising positivity, rising ER visits and rising wastewater levels together are a strong sign that illness is spreading in your area.</p>"""),
        ("Who is at higher risk", """<ul><li>Adults 65 and older</li><li>Babies and young children, especially for RSV</li><li>Pregnant people</li><li>People with chronic conditions like heart or lung disease, diabetes or a weakened immune system</li></ul>"""),
        ("How families can use the data", """<p>When levels are high or rising where you or your family live:</p>
<ul><li>Make sure everyone is up to date on recommended vaccines. Ask your doctor or pharmacist which ones fit each person.</li>
<li>Keep tests at home, and test before visiting a baby, an older relative or someone at higher risk.</li>
<li>Stay home when sick, wash hands often, and consider a mask in crowded indoor places.</li>
<li>If someone at higher risk gets sick, call their doctor early. Some treatments work best when started soon after symptoms begin.</li></ul>
<div class="warn">Call 911 for trouble breathing, bluish lips or face, chest pain, confusion or signs of dehydration in a baby, such as no wet diapers.</div>"""),
        ("When family lives in different states", """<p>Activity can differ a lot from state to state. If you care for a parent in another state, check their state’s level, not just yours, before a visit or during the winter season.</p>"""),
    ],
    faqs=[
        ("How often is CDC’s data updated?", "CDC’s Respiratory Illnesses Data Channel is updated weekly, on Fridays."),
        ("Why are levels different in each state?", "Viruses spread at different times and speeds in different places, depending on weather, travel, school calendars and how many people are protected."),
        ("Is wastewater data reliable?", "It’s a useful early signal because it doesn’t depend on people getting tested, but it works best alongside ER visits and test results."),
        ("Can I see a forecast for my state?", "Sanivius shows a 2-week outlook for each state, built from CDC wastewater, ER and hospital data, and a view for each place your family lives."),
    ],
    sources=[("CDC: Respiratory Illnesses Data Channel", "https://www.cdc.gov/respiratory-viruses/data/index.html"),
             ("CDC: Respiratory illness activity levels", "https://www.cdc.gov/respiratory-viruses/data/activity-levels.html"),
             ("CDC: Data channel release notes and FAQs", "https://www.cdc.gov/respiratory-viruses/data/faqs.html"),
             ("CDC: Monitoring respiratory illnesses informs decision making", "https://www.cdc.gov/ncird/whats-new/monitoring-respiratory-illnesses-informs-decision-making.html")],
    cta=("See the outlook where your family lives", "Sanivius shows whether flu, COVID-19 and RSV are likely to rise over the next two weeks in each state your family lives in, from CDC data.", "./", "See your state’s outlook"),
    related=["heat-wave-older-adults", "manage-parent-medicines-long-distance", "check-food-recall"],
)

guide(
    slug="heat-wave-older-adults", cat="Home and seasons",
    title="Heat waves and older adults: warning signs and how to stay safe",
    seo="Heat waves and older adults: warning signs",
    desc="Why heat is more dangerous after 65, how to plan for a heat wave, the signs of heat exhaustion and heat stroke, and exactly what to do. A caregiver checklist.",
    card="Why heat hits harder after 65, a check-in plan, and the signs of heat exhaustion and heat stroke.",
    quick="""<p>People 65 and older are more likely to get sick from heat. During a heat wave, <b>check on older relatives at least twice a day</b>, keep them in air conditioning, and make sure they drink fluids.</p>
<p><b>Heat stroke is an emergency: call 911</b> if someone has a body temperature of 103°F or higher; hot, red, dry or damp skin; a fast, strong pulse; headache, dizziness, nausea, confusion or passing out. Move them somewhere cooler and cool them with wet cloths while you wait. Don’t give them anything to drink.</p>""",
    sections=[
        ("Why heat is more dangerous for older adults", """<ul><li>Older bodies don’t adjust as well to sudden changes in temperature.</li>
<li>Older adults are more likely to have chronic conditions that change how the body handles heat.</li>
<li>Some common medicines make it harder to stay cool or hydrated.</li></ul>
<p>Ask their doctor or pharmacist whether any of their medicines raise heat risk, and how much they should drink, especially if a doctor limits their fluids.</p>"""),
        ("Plan before the heat wave", """<ul><li>Make sure air conditioning works. If they don’t have it, find the nearest cooling center or air-conditioned public place, and plan how they’ll get there.</li>
<li>A fan alone may not keep someone safe during extreme heat.</li>
<li>Set up a daily check-in schedule with family, neighbors or a local helper.</li>
<li>Keep water handy, and plan light, cool meals.</li></ul>"""),
        ("Warning signs and what to do", """<table><tr><th>Heat stroke: call 911</th><th>Heat exhaustion: act quickly</th></tr>
<tr><td><ul><li>Body temperature of 103°F or higher</li><li>Hot, red, dry or damp skin</li><li>Fast, strong pulse</li><li>Headache, dizziness, nausea</li><li>Confusion</li><li>Passing out</li></ul></td>
<td><ul><li>Heavy sweating</li><li>Cold, pale, clammy skin</li><li>Fast, weak pulse</li><li>Nausea or vomiting</li><li>Muscle cramps</li><li>Tiredness, weakness, dizziness, headache</li><li>Fainting</li></ul></td></tr>
<tr><td><b>Do:</b> call 911, move them somewhere cooler, lower their temperature with cool cloths or a cool bath. <b>Don’t</b> give them anything to drink.</td>
<td><b>Do:</b> move to a cool place, loosen clothes, apply cool wet cloths, sip water. <b>Get medical help</b> if they’re vomiting, symptoms get worse, or symptoms last more than an hour.</td></tr></table>"""),
        ("A daily check-in during a heat wave", """<p>When you call or visit, ask or look for:</p>
<ul><li>Is the home cool? Is the air conditioning on?</li><li>Have they been drinking fluids, and are they eating?</li><li>Any dizziness, headache, nausea, confusion or unusual tiredness?</li><li>Are they wearing light, loose clothing and staying out of the midday sun?</li></ul>
<p>If they don’t answer, have a plan for someone nearby to check in person.</p>"""),
    ],
    faqs=[
        ("How often should I check on an older relative in a heat wave?", "At least twice a day, by phone or in person, and more often if they live alone, have health conditions or don’t have air conditioning."),
        ("What’s the difference between heat exhaustion and heat stroke?", "Heat exhaustion comes first, with heavy sweating, cold clammy skin and a fast, weak pulse. Heat stroke is a medical emergency, with a body temperature of 103°F or higher, hot skin, a fast, strong pulse and often confusion. Call 911 for heat stroke."),
        ("Should they drink more water if their doctor limits fluids?", "Ask their doctor. Some people with heart or kidney conditions have fluid limits, and the doctor can say how to adjust them during hot weather."),
        ("Where can they go to stay cool?", "Air-conditioned places like cooling centers, libraries, community centers and malls. Your local government or 211 can tell you about cooling centers nearby."),
    ],
    sources=[("CDC: Heat and older adults (65+)", "https://cdc.gov/heat-health/heat-and-older-adults-aged-65.html"),
             ("CDC: Heat-related illnesses, what to look for (PDF)", "https://cdc.gov/natural-disasters/media/pdfs/2026/09/Heat_Related_Illness-NEWLOGO.pdf"),
             ("CDC: Heat exhaustion first aid (PDF)", "https://stacks.cdc.gov/view/cdc/70119/cdc_70119_DS1.pdf"),
             ("Health in Aging: Hot weather safety tips for older adults", "https://www.healthinaging.org/tools-and-tips/hot-weather-safety-tips-older-adults"),
             ("Maine CDC: Older adults and heat illness", "https://www.maine.gov/dhhs/mecdc/environmental-health/heat/olderadults.html")],
    cta=("Get heat alerts where your parents live", "Sanivius shows heat warnings and other alerts for each place your family lives, so you know when to check in.", "./", "Set up family places"),
    related=["flu-covid-rsv-activity-near-me", "manage-parent-medicines-long-distance", "scams-targeting-older-adults"],
)

# ---------------------------------------------------------------- Scams
guide(
    slug="scams-targeting-older-adults", cat="Scams and safety",
    title="Scams that target older adults: Medicare calls, fake recalls and more",
    seo="Medicare scams and fake recalls: stay safe",
    desc="Spot Medicare impostor calls, fake recall notices and ‘false alarm’ scams, help protect older relatives, and know what to do right away if money was shared.",
    card="Spot Medicare impostors, fake recall notices and ‘false alarm’ calls, and what to do if it happened.",
    quick="""<ul><li><b>Medicare won’t call you out of the blue</b> asking for your Medicare number, Social Security number or money. Hang up and call <b>1-800-MEDICARE (1-800-633-4227)</b>.</li>
<li><b>Real recalls never charge you.</b> Verify a recall notice yourself at <a href="https://www.cpsc.gov/Recalls">CPSC.gov/Recalls</a>, <a href="https://www.nhtsa.gov/recalls">NHTSA.gov/recalls</a> or FoodSafety.gov, not through a link or number in the message.</li>
<li><b>Never pay</b> with gift cards, wire transfers, cryptocurrency or cash to a courier.</li>
<li><b>Report scams</b> at <a href="https://reportfraud.ftc.gov">ReportFraud.ftc.gov</a>.</li></ul>""",
    sections=[
        ("Why older adults are targeted", """<p>Older adults are often targeted because scammers expect savings, a home and trust in official-sounding callers. A US Senate Aging Committee report says Americans over 60 lost <b>$4.8 billion</b> to scams in 2024. The FTC reports that reports from older adults who lost $10,000 or more to scams that start with a fake alarm, like a bogus security warning, grew more than fourfold from 2020 to 2024.</p>"""),
        ("Medicare and insurance impostors", """<p>Callers may claim to be from Medicare, offering a new card, a refund or extra benefits, then ask for your Medicare or Social Security number or bank details. Caller ID can be faked to show “Medicare.”</p>
<p>Medicare doesn’t call uninvited to ask for personal information or money. If you get such a call, hang up and call 1-800-MEDICARE yourself. Report the call there and at ReportFraud.ftc.gov.</p>"""),
        ("Fake recall notices", """<p>Scammers send fake recall alerts that look like they’re from a well-known store or brand, offering a refund or replacement if you click a link or pay a “shipping fee.” They’re after money or personal details.</p>
<ul><li>Real recall remedies are free.</li><li>Look up the product yourself on CPSC.gov/Recalls, NHTSA.gov/recalls or FoodSafety.gov, or contact the store using its official website.</li><li>Don’t click links or call numbers in an unexpected recall message.</li></ul>"""),
        ("“False alarm” scams", """<p>These start with an alarming story: your bank account is compromised, your computer is hacked, or your identity was used in a crime. The caller, text or pop-up urges you to act right away, move money to a “safe” account, or let them into your computer.</p>
<p>Real banks and government agencies don’t ask you to move money to protect it, and real tech companies don’t put phone numbers in pop-up warnings.</p>"""),
        ("Warning signs of any scam", """<ul><li>Pressure to act <b>right now</b></li><li>Being told to keep it secret, even from family or the bank</li><li>Requests for payment by gift card, wire, cryptocurrency or cash pickup</li><li>Unexpected calls, texts or emails asking you to confirm personal details</li></ul>"""),
        ("How families can help", """<ul><li>Talk about scams openly and without blame. Share examples like these.</li><li>Agree on a family rule: hang up, then call back on a number you look up yourself.</li><li>Turn on call blocking and spam filters on phones and email.</li><li>Ask the bank about adding a trusted contact, and about alerts for large withdrawals.</li></ul>"""),
        ("If money or information was shared", """<ol><li><b>Call the bank or card company right away</b> using the number on the card. Ask them to stop or reverse payments.</li>
<li><b>Report it</b> at ReportFraud.ftc.gov. For Medicare fraud, also call 1-800-MEDICARE.</li>
<li><b>If a Social Security number was shared,</b> visit IdentityTheft.gov for a recovery plan.</li>
<li><b>Get support.</b> AARP’s Fraud Watch Network helpline (877-908-3360) offers free help to anyone.</li></ol>"""),
    ],
    faqs=[
        ("Does Medicare ever call people?", "Medicare may call if you contacted them first or are already working on something with them. It won’t call out of the blue asking for your Medicare number, Social Security number or money."),
        ("How can I tell if a recall notice is real?", "Look up the product yourself on CPSC.gov/Recalls, NHTSA.gov/recalls or FoodSafety.gov, or contact the store through its official website. Real recalls never charge a fee."),
        ("Where do I report a scam?", "At ReportFraud.ftc.gov. For Medicare scams, also call 1-800-MEDICARE (1-800-633-4227)."),
        ("Can a scammer fake caller ID?", "Yes. Caller ID can be made to show a government agency or company name, so don’t trust it alone."),
    ],
    sources=[("FTC: How to avoid Medicare impostor scams", "https://consumer.ftc.gov/node/298374"),
             ("FCC: Older Americans and Medicare scams", "https://www.fcc.gov/older-americans-and-medicare-scams"),
             ("FTC: False alarm, real scam (Data Spotlight, August 2025)", "https://ftc.gov/news-events/data-visualizations/data-spotlight/2025/08/false-alarm-real-scam-how-scammers-are-stealing-older-adults-life-savings"),
             ("AARP: Fake recall notices", "https://www.aarp.org/money/scams-fraud/fake-recall-notices/"),
             ("US Senate Special Committee on Aging: Fraud and scams facing seniors", "https://www.aging.senate.gov/imo/media/doc/age_of_fraud_scams_facing_our_nations_seniors.pdf")],
    cta=("Check a recall without the risk", "Sanivius links every recall straight to its official source, so you can check a notice without clicking a link in a text or email.", "./#quick", "Check a recall"),
    related=["manage-parent-medicines-long-distance", "check-car-recall-by-vin", "heat-wave-older-adults"],
)

BY = {g["slug"]: g for g in G}
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import guides_more_a, guides_more_b  # noqa: E402
guides_more_a.add(guide)
guides_more_b.add(guide)
BY = {g["slug"]: g for g in G}
CATS = ["Medicines", "Babies and kids", "Food and pets", "Cars", "Home and seasons", "Illnesses", "Scams and safety"]


def _words(g):
    import re
    txt = g["quick"] + "".join(b for _, b in g["sections"]) + "".join(q + a for q, a in g["faqs"])
    return len(re.sub(r"<[^>]+>", " ", txt).split())


def _anchor(h):
    import re
    return re.sub(r"[^a-z0-9]+", "-", h.lower()).strip("-")[:60]


PUBLISHED = "2026-12-26"
VIDEO_DATE = "2026-12-27"
VID_DIR = os.path.join(ROOT_DIR, "scripts", "guide_videos")


def video_of(g):
    """Video facts for a guide (written by the video builder), or None."""
    f = os.path.join(VID_DIR, f"guide_videos_{g['slug']}.json")
    if not os.path.exists(f) or not os.path.exists(os.path.join(ROOT_DIR, "site", "guides", g["slug"], "video.mp4")):
        return None
    return json.load(open(f))


def modified(g):
    return VIDEO_DATE if video_of(g) else g.get("published", PUBLISHED)


def _nice(d):
    from datetime import date
    y, m, dd = map(int, d.split("-"))
    return date(y, m, dd).strftime("%B %-d, %Y")


def _secs(v):
    n = int(round(v["duration"]))
    return f"{n} sec" if n < 60 else f"{n // 60} min {n % 60:02d} sec"


def guide_page(g):
    root = "../../"
    url = f"{SITE_URL}guides/{g['slug']}/"
    mins = max(3, round(_words(g) / 220))
    v = video_of(g)
    mod = modified(g)
    toc = "".join(f'<li><a href="#{_anchor(h)}">{e(h)}</a></li>' for h, _ in g["sections"]) + '<li><a href="#questions">Common questions</a></li>'
    secs = "".join(f'<h2 id="{_anchor(h)}">{e(h)}</h2>{b}' for h, b in g["sections"])
    faq = "".join(f"<h3>{e(q)}</h3><p>{e(a)}</p>" for q, a in g["faqs"])
    srcs = "".join(f'<li><a href="{e(u)}" rel="noopener">{e(n)}</a></li>' for n, u in g["sources"])
    rel = "".join(f'<a href="../{r}/">{e(BY[r]["title"])}<small>{e(BY[r]["card"])}</small></a>' for r in g["related"] if r in BY)
    ct, cp, ch, cb = g["cta"]
    vid = ""
    if v:
        vid = f"""<figure class="gvid"><video controls preload="none" playsinline poster="thumb.jpg" width="1280" height="720" aria-describedby="vcap"><source src="video.mp4" type="video/mp4"><track kind="captions" srclang="en" label="English" src="video.vtt">Your browser can’t play this video. <a href="video.mp4">Download it</a>.</video>
<figcaption id="vcap">Watch: {e(g['title'])} ({_secs(v)}, with captions). <details><summary>Read the transcript</summary><p>{e(v['transcript'])}</p></details></figcaption></figure>"""
    kind = "Video guide" if v else "Guide"
    body = STYLE + f"""<article class="gd">
<p class="kicker"><a href="../#{_anchor(g['cat'])}">{e(g['cat'])}</a> · {kind}</p>
<h1>{e(g['title'])}</h1>
<p class="byline">By the Sanivius team · Updated <time datetime="{mod}">{_nice(mod)}</time> · {mins} min read{' · ' + _secs(v) + ' video' if v else ''} · Checked against official sources</p>
{vid}
<section class="quick" aria-labelledby="quick-h"><h2 id="quick-h">The short answer</h2>{g['quick']}</section>
<nav class="toc" aria-labelledby="toc-h"><h2 id="toc-h">On this page</h2><ol>{toc}</ol></nav>
{secs}
<aside class="cta" aria-labelledby="cta-h"><h2 id="cta-h">{e(ct)}</h2><p>{e(cp)}</p><a class="btn" href="{root}{ch}">{e(cb)}</a></aside>
<section class="faq" aria-labelledby="questions"><h2 id="questions">Common questions</h2>{faq}</section>
<section aria-labelledby="src-h"><h2 id="src-h">Official sources</h2><ul class="srcs">{srcs}</ul></section>
{mail_box(root, g['cat'])}
<section aria-labelledby="rel-h"><h2 id="rel-h">Related guides</h2><div class="rel">{rel}</div><p><a href="../">All guides and videos</a></p></section>
{EMERGENCY}
</article>"""
    import re
    plain = lambda s: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s)).strip()
    graph = [
        {"@type": "Article", "headline": g["title"], "description": g["desc"], "url": url, "mainEntityOfPage": url,
         "datePublished": g.get("published", PUBLISHED), "dateModified": mod, "inLanguage": "en-US", "articleSection": g["cat"],
         "author": {"@type": "Organization", "name": "Sanivius", "url": SITE_URL},
         "publisher": {"@type": "Organization", "name": "Sanivius", "url": SITE_URL, "logo": {"@type": "ImageObject", "url": SITE_URL + "icons/icon-512.png"}},
         "image": (url + "thumb.jpg") if v else SITE_URL + "icons/og.png", "isBasedOn": [u for _, u in g["sources"]],
         "citation": [{"@type": "CreativeWork", "name": n, "url": u} for n, u in g["sources"]]},
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": plain(a)}} for q, a in g["faqs"]]},
    ]
    if v:
        graph.append({"@type": "VideoObject", "name": g["title"], "description": g["desc"], "thumbnailUrl": [url + "thumb.jpg"],
                      "uploadDate": VIDEO_DATE + "T08:00:00-05:00", "duration": f"PT{int(round(v['duration']))}S", "contentUrl": url + "video.mp4",
                      "inLanguage": "en-US", "transcript": v["transcript"], "publisher": {"@type": "Organization", "name": "Sanivius", "url": SITE_URL,
                      "logo": {"@type": "ImageObject", "url": SITE_URL + "icons/icon-512.png"}}})
    ld = {"@context": "https://schema.org", "@graph": graph}
    return _page(f"guides/{g['slug']}/", g["seo"], g["desc"], body, [("Sanivius", ""), ("Blog", "guides/"), (g["title"], None)], ld, root)


HUB_JS = """<script>
(function () {
  var tabs = Array.prototype.slice.call(document.querySelectorAll('[data-tab]')), cards = Array.prototype.slice.call(document.querySelectorAll('.post'));
  var count = document.getElementById('postcount');
  function show(k) {
    if (!tabs.some(function (t) { return t.dataset.tab === k; })) k = 'all';
    tabs.forEach(function (t) { t.setAttribute('aria-pressed', t.dataset.tab === k ? 'true' : 'false'); });
    var n = 0;
    cards.forEach(function (c) { var on = k === 'all' || (k === 'videos' ? c.dataset.type === 'video' : c.dataset.cat === k); c.hidden = !on; if (on) n++; });
    if (count) count.textContent = n + (n === 1 ? ' post' : ' posts');
  }
  tabs.forEach(function (t) { t.addEventListener('click', function () { show(t.dataset.tab); try { history.replaceState(null, '', t.dataset.tab === 'all' ? location.pathname : '#' + t.dataset.tab); } catch (x) {} }); });
  show((location.hash || '#all').slice(1));
})();
</script>"""


def hub_page():
    root = "../"
    posts = sorted(G, key=lambda g: (modified(g), 1 if video_of(g) else 0), reverse=True)
    cats = [c for c in CATS if any(g["cat"] == c for g in G)]
    tabs = '<button type="button" data-tab="all" aria-pressed="true">All</button><button type="button" data-tab="videos" aria-pressed="false">Videos</button>' + \
        "".join(f'<button type="button" data-tab="{_anchor(c)}" aria-pressed="false">{e(c)}</button>' for c in cats)
    cards = []
    for g in posts:
        v = video_of(g)
        meta = (f"Video · {_secs(v)}" if v else f"Guide · {max(3, round(_words(g) / 220))} min read") + f" · {_nice(modified(g))}"
        art = (f'<span class="pthumb"><img src="{g["slug"]}/thumb.jpg" alt="" width="640" height="360" loading="lazy"><span class="pplay" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M9 7v10l8-5z"/></svg></span></span>' if v
               else f'<span class="pband pb-{_anchor(g["cat"])}" aria-hidden="true">{e(g["cat"])}</span>')
        cards.append(f'<a class="post" href="{g["slug"]}/" data-cat="{_anchor(g["cat"])}" data-type="{"video" if v else "guide"}">{art}<span class="pbody"><span class="pcat">{e(g["cat"])}</span><b>{e(g["title"])}</b><span class="pdesc">{e(g["card"])}</span><span class="pmeta">{meta}</span></span></a>')
    nv = sum(1 for g in G if video_of(g))
    body = STYLE + f"""<div class="gd blog"><h1>Health and safety guides and videos</h1>
<p class="byline">Plain-language guides and short videos for families and caregivers, checked against FDA, CDC, USDA, CPSC, NHTSA, EPA and FTC guidance.</p>
<div class="tabs" role="group" aria-label="Filter posts by topic">{tabs}</div>
<p class="sr" id="postcount" aria-live="polite">{len(G)} posts</p>
<div class="posts">{''.join(cards)}</div>
<aside class="cta" aria-labelledby="cta-h"><h2 id="cta-h">Let Sanivius watch for you</h2><p>Add the people you look after and what they use. Sanivius watches recalls, shortages and health alerts where your family lives, and warns you early when something matters.</p><a class="btn" href="{root}#setup">Add your household</a></aside>
{mail_box(root)}
{EMERGENCY}</div>{HUB_JS}"""
    items = []
    for i, g in enumerate(posts):
        items.append({"@type": "ListItem", "position": i + 1, "url": f"{SITE_URL}guides/{g['slug']}/", "name": g["title"]})
    ld = {"@context": "https://schema.org", "@type": "Blog", "name": "Sanivius blog: health and safety guides and videos", "url": SITE_URL + "guides/",
          "publisher": {"@type": "Organization", "name": "Sanivius", "url": SITE_URL},
          "blogPost": [{"@type": "BlogPosting", "headline": g["title"], "url": f"{SITE_URL}guides/{g['slug']}/", "datePublished": g.get("published", PUBLISHED), "dateModified": modified(g)} for g in posts],
          "mainEntity": {"@type": "ItemList", "itemListElement": items}}
    return _page("guides/", "Health and safety guides and videos", "Short guides and videos for caregivers: recalls for car seats, cars, food and pet food, medicine shortages, a parent’s medicines, heat and scams.",
                 body, [("Sanivius", ""), ("Blog", None)], ld, root)


def video_sitemap():
    rows = []
    for g in G:
        v = video_of(g)
        if not v:
            continue
        u = f"{SITE_URL}guides/{g['slug']}/"
        rows.append(f"""<url><loc>{u}</loc><video:video><video:thumbnail_loc>{u}thumb.jpg</video:thumbnail_loc><video:title>{e(g['title'])}</video:title>
<video:description>{e(g['desc'])}</video:description><video:content_loc>{u}video.mp4</video:content_loc><video:duration>{int(round(v['duration']))}</video:duration>
<video:publication_date>{VIDEO_DATE}T08:00:00-05:00</video:publication_date><video:family_friendly>yes</video:family_friendly></video:video></url>""")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:video="http://www.google.com/schemas/sitemap-video/1.1">\n'
            + "\n".join(rows) + "\n</urlset>\n")


def urls():
    return [SITE_URL + "guides/"] + [f"{SITE_URL}guides/{g['slug']}/" for g in G]


def main():
    out = os.path.join(ROOT_DIR, "site", "guides")
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, "index.html"), "w", encoding="utf-8").write(hub_page())
    for g in G:
        d = os.path.join(out, g["slug"])
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(guide_page(g))
        assert len(g["seo"]) + len(" – Sanivius") <= 60, ("title too long", g["slug"], len(g["seo"]))
        assert 120 <= len(g["desc"]) <= 160, ("description length", g["slug"], len(g["desc"]))
    json.dump({"reviewed": max(modified(g) for g in G), "urls": urls()}, open(os.path.join(out, "urls.json"), "w"))
    open(os.path.join(out, "video-sitemap.xml"), "w", encoding="utf-8").write(video_sitemap())
    print(f"{len(G)} guides + hub written to {out}")


if __name__ == "__main__":
    main()
