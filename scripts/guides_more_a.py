"""Guides batch 2, part A (published December 27, 2026): medicines, babies and kids, food.
Every number and rule here is taken from the official source listed with the guide."""


def add(guide):
    # ------------------------------------------------------------ Medicines
    guide(
        published="2026-12-27", slug="how-to-dispose-of-old-medicines", cat="Medicines",
        title="How to get rid of old and unused medicines safely",
        seo="How to dispose of old medicines safely",
        desc="The safe ways to get rid of expired or unused medicines: take-back sites, mail-back envelopes, the FDA flush list, and how to throw pills in the trash.",
        card="Take-back sites, mail-back envelopes, the FDA flush list, and the right way to use the trash.",
        quick="""<p>The best way to get rid of most unused or expired medicines is a <b>drug take-back site or a prepaid mail-back envelope</b>. If neither is available:</p>
<ol><li>Check the <a href="https://www.fda.gov/drugs/disposal-unused-medicines-what-you-should-know/drug-disposal-fdas-flush-list-certain-medicines">FDA flush list</a>. Only medicines on that list should be flushed.</li>
<li>For everything else, mix the medicine (don’t crush pills) with used coffee grounds, cat litter or dirt.</li>
<li>Seal it in a plastic bag and put it in the household trash.</li>
<li>Scratch out your personal information on the empty bottle, then throw it away.</li></ol>""",
        sections=[
            ("Why it matters", """<p>Leftover medicines can be taken by a child, a pet, a visitor or someone who searches the trash. What’s safe for one person can be harmful for someone else. Clearing out old medicines also lowers the chance that a parent takes an expired or stopped medicine by mistake.</p>
<div class="tip"><b>Caregiver tip:</b> when a doctor stops or changes a medicine, remove the old bottle from the pill area the same day so it can’t get mixed up with current medicines.</div>"""),
            ("Option 1: a take-back site or mail-back envelope", """<ul><li><b>Year-round drop boxes:</b> the DEA says more than 16,500 pharmacies, hospitals and businesses offer safe medicine disposal all year, and many police departments have permanent drop boxes. Find one at <a href="https://www.deatakeback.com">DEATakeBack.com</a>.</li>
<li><b>National Take Back Day:</b> twice a year, in April and October, the DEA and local police collect medicines at thousands of sites. It’s free and anonymous.</li>
<li><b>Mail-back envelopes:</b> many pharmacies sell or give out prepaid envelopes. Fill it, seal it and mail it.</li></ul>
<p>Take-back programs accept most prescription and over-the-counter medicines, including controlled substances like opioid pain pills.</p>"""),
            ("Option 2: the FDA flush list", """<p>A small number of medicines are so dangerous if someone else takes them, even once, that the FDA recommends flushing them when no take-back option is available. These are mostly opioids, such as fentanyl patches and certain pain pills.</p>
<div class="warn">Don’t flush a medicine unless it’s on the FDA flush list or its label tells you to.</div>"""),
            ("Option 3: the household trash, the right way", """<ol><li>Take the medicine out of its original container.</li>
<li>Mix it with something unappealing, like used coffee grounds, dirt or cat litter. <b>Don’t crush tablets or capsules.</b></li>
<li>Put the mixture in a sealed plastic bag or container.</li>
<li>Throw the bag in your household trash.</li>
<li>Scratch out or remove the name and prescription number on the empty bottle or package before throwing it away.</li></ol>
<p>This works for pills, liquids, drops, patches and creams that aren’t on the flush list.</p>"""),
            ("Inhalers, needles and other special items", """<ul><li><b>Inhalers</b> can be dangerous if punctured or burned. Read the label and ask your local trash or recycling service how to dispose of them.</li>
<li><b>Needles and other sharps</b> go in a sharps container, never loose in the trash or recycling.</li>
<li><b>Pet medicines</b> can go to the same take-back sites and follow the same trash steps.</li></ul>"""),
        ],
        faqs=[
            ("Can I throw old pills in the trash?", "Yes, if no take-back option is available and the medicine isn’t on the FDA flush list. Mix it with coffee grounds, cat litter or dirt, seal it in a bag, and scratch out the label on the empty bottle."),
            ("Can I flush medicine down the toilet?", "Only if it’s on the FDA flush list or the label says to. Most medicines should go to a take-back site or in the trash using the FDA steps."),
            ("Do pharmacies take back old medicine?", "Many do. Thousands of pharmacies have year-round drop boxes or give out mail-back envelopes. Search DEATakeBack.com or ask your pharmacist."),
            ("When is the next National Take Back Day?", "The DEA holds it twice a year, usually on a Saturday in late April and late October. Check DEA.gov or DEATakeBack.com for the date and nearby sites."),
        ],
        sources=[("FDA: Where and how to dispose of unused medicines", "https://www.fda.gov/consumers/consumer-updates/where-and-how-dispose-unused-medicines"),
                 ("FDA: Disposal of unused medicines, what you should know", "https://fda.gov/drugs/safe-disposal-medicines/disposal-unused-medicines-what-you-should-know"),
                 ("FDA: Dispose non-flush list medicine in trash", "https://www.fda.gov/drugs/disposal-unused-medicines-what-you-should-know/drug-disposal-dispose-non-flush-list-medicine-trash"),
                 ("DEA: National Prescription Drug Take Back Day", "https://www.dea.gov/press-releases/2026/04/22/dea-hosts-30th-national-prescription-drug-take-back-day-saturday-april")],
        cta=("Keep every medicine list current", "Add the medicines your family takes to My household. Sanivius reminds you of doses and expiration dates, and checks FDA recalls twice a day.", "./#setup", "Add medicines"),
        related=["is-expired-medicine-safe", "manage-parent-medicines-long-distance", "check-if-medicine-is-recalled"],
    )

    guide(
        published="2026-12-27", slug="is-expired-medicine-safe", cat="Medicines",
        title="Is it safe to take expired medicine?",
        seo="Is it safe to take expired medicine?",
        desc="What the FDA says about expired medicines, which ones break down fastest, how to store medicines so they last, and what to do with the old ones.",
        card="What the FDA says, which medicines break down fastest, and how to store medicines.",
        quick="""<p><b>The FDA advises against using expired medicine.</b> After the expiration date, there’s no guarantee a medicine is still safe and works as it should. It can lose strength or change chemically over time.</p>
<ul><li>Be most careful with <b>liquids, insulin and other medicines that must be refrigerated</b>. They tend to break down faster than pills.</li>
<li>Never use a medicine that looks, smells or feels different from normal, whatever the date.</li>
<li>Replace expired medicines and dispose of the old ones safely.</li></ul>""",
        sections=[
            ("What the expiration date means", """<p>Drug makers must test how long a medicine stays stable and set an expiration date based on that testing, under the storage conditions on the label. Up to that date, the medicine should keep its full strength and safety if stored correctly.</p>
<p>After the date, nobody has checked. Some medicines may still be fine for a while; others may lose strength or break down. Because you can’t tell which, the FDA’s advice is simple: if it’s expired, don’t use it.</p>"""),
            ("Why expired medicine can be risky", """<ul><li><b>It may not work.</b> A weaker antibiotic may not clear an infection. A weaker heart, seizure or blood pressure medicine may not control the condition.</li>
<li><b>It may have changed.</b> The chemical makeup of some medicines changes over time.</li>
<li><b>Liquids can grow germs.</b> Eye drops, ear drops and liquid antibiotics are especially risky after their date.</li></ul>
<div class="warn">For anything you rely on in an emergency, like an epinephrine auto-injector, a rescue inhaler or nitroglycerin, keep an unexpired supply and ask the pharmacist about a refill well before the date.</div>"""),
            ("Medicines to be extra careful with", """<table><tr><th>Type</th><th>Why</th></tr>
<tr><td>Insulin and other refrigerated medicines</td><td>Break down faster, especially if they got warm.</td></tr>
<tr><td>Liquid antibiotics, eye and ear drops</td><td>Can become contaminated with germs.</td></tr>
<tr><td>Emergency medicines</td><td>You need them to work fully the moment you use them.</td></tr>
<tr><td>Any medicine that changed</td><td>Crumbly, discolored, sticky or strange-smelling pills shouldn’t be used.</td></tr></table>"""),
            ("Store medicines so they last", """<ul><li>Keep medicines in a cool, dry place, away from heat and sunlight. A steamy bathroom cabinet isn’t ideal.</li>
<li>Don’t leave medicines in a hot car.</li>
<li>Keep them in the original container, with the label and expiration date.</li>
<li>Refrigerate only if the label says to.</li>
<li>Keep all medicines up and away, out of reach of children and pets.</li></ul>"""),
            ("What to do with expired medicine", """<p>Take it to a drug take-back site, use a mail-back envelope, or follow the FDA steps for the household trash. See <a href="../how-to-dispose-of-old-medicines/">how to dispose of old medicines safely</a>.</p>
<div class="tip"><b>Tip:</b> check your parents’ medicine cabinet twice a year, for example when the clocks change, and clear out anything expired or no longer prescribed.</div>"""),
        ],
        faqs=[
            ("Can I take medicine one day after it expires?", "The FDA advises against using any medicine past its expiration date, because there’s no guarantee it’s still safe and effective. Replace it if you can."),
            ("Is expired ibuprofen or Tylenol dangerous?", "The FDA’s advice is the same for all medicines: don’t use them after the expiration date. If you have no alternative, ask a pharmacist."),
            ("Does the government ever extend expiration dates?", "Only in limited cases. During some shortages, the FDA lets drug makers extend dates when they have data showing the medicine is still good. That applies to specific lots, not to medicines at home."),
            ("Can I use expired insulin?", "No. Insulin and other refrigerated medicines break down faster than pills. Ask your pharmacist or doctor for a new supply."),
        ],
        sources=[("FDA: Don’t be tempted to use expired medicines", "https://www.fda.gov/drugs/safe-disposal-medicines/dont-be-tempted-use-expired-medicines"),
                 ("FDA: Where and how to dispose of unused medicines", "https://www.fda.gov/consumers/consumer-updates/where-and-how-dispose-unused-medicines"),
                 ("Cleveland Clinic: Can you take expired medicine?", "https://health.clevelandclinic.org/can-you-take-expired-medicine")],
        cta=("Get a heads-up before medicines expire", "Add each medicine’s expiration date in My household. Sanivius reminds you before it runs out of date and checks for recalls twice a day.", "./#setup", "Add medicines"),
        related=["how-to-dispose-of-old-medicines", "medicine-shortage-what-to-do", "power-outage-food-and-medicine"],
    )

    guide(
        published="2026-12-27", slug="check-if-medicine-is-recalled", cat="Medicines",
        title="How to check if your medicine is recalled",
        seo="How to check if your medicine is recalled",
        desc="Find out if a medicine you or a parent takes is recalled, what Class I, II and III recalls mean, and why you shouldn’t just stop taking it.",
        card="Where to look, what Class I, II and III mean, and why you shouldn’t just stop taking it.",
        quick="""<p>Search the medicine’s name on the <a href="https://www.fda.gov/safety/recalls-market-withdrawals-safety-alerts">FDA recalls page</a>, then <b>call your pharmacy</b>. Pharmacy bottles usually don’t show the lot number, but the pharmacy can tell you whether your supply came from a recalled lot.</p>
<div class="warn">Don’t stop taking a prescription medicine on your own because of a recall. Stopping some medicines suddenly is dangerous. Ask your pharmacist or doctor first.</div>""",
        sections=[
            ("Where to check", """<ol><li><b>FDA recalls page:</b> search <a href="https://www.fda.gov/safety/recalls-market-withdrawals-safety-alerts">FDA recalls, market withdrawals and safety alerts</a> for the brand and generic name.</li>
<li><b>Your pharmacy:</b> give them the medicine name and ask if your fill is from a recalled lot. They can see the maker and lot number.</li>
<li><b>Over-the-counter medicines:</b> the lot number and expiration date are printed on the box or bottle. Compare them with the recall notice.</li></ol>"""),
            ("What Class I, II and III mean", """<table><tr><th>Class</th><th>What it means</th><th>What to do</th></tr>
<tr><td>Class I</td><td>The most serious. There’s a reasonable chance the product could cause serious health problems or death.</td><td>Follow the recall instructions right away and call your pharmacist or doctor.</td></tr>
<tr><td>Class II</td><td>May cause temporary health problems; serious harm is unlikely.</td><td>You can usually keep taking it unless the company or FDA says otherwise. Ask your pharmacist about a replacement.</td></tr>
<tr><td>Class III</td><td>Not likely to cause health problems, for example a labeling or packaging error.</td><td>Usually keep taking it unless told otherwise.</td></tr></table>
<p>Most drug recalls are Class II.</p>"""),
            ("If your medicine is recalled", """<ol><li><b>Read the recall notice</b> for what’s wrong and what to do.</li>
<li><b>Call your pharmacist.</b> They can often swap your supply for an unaffected lot or another maker’s version.</li>
<li><b>Call the doctor</b> if no replacement is available. They can suggest a similar medicine.</li>
<li><b>Return or dispose of it as instructed.</b> Some recalls ask you to return the product rather than throw it away.</li></ol>
<p>If you think a medicine made someone sick, report it to FDA MedWatch at 1-800-FDA-1088.</p>"""),
            ("Watch for fake recall messages", """<p>Scammers send texts and emails about fake recalls to get money or personal details. A real recall never asks you to pay, and you don’t need to click a link. Check the FDA site or call your pharmacy yourself.</p>"""),
        ],
        faqs=[
            ("Should I stop taking a recalled medicine?", "Not without talking to your pharmacist or doctor, unless the recall notice says to stop. For most Class II and III recalls, you can keep taking it until you get a replacement."),
            ("How do I find the lot number of my prescription?", "Pharmacy bottles often don’t show it. Call the pharmacy that filled it; they can look up the maker and lot."),
            ("Will I get a refund for a recalled medicine?", "Usually your pharmacy will replace it. Ask them, and check the recall notice for the company’s instructions."),
            ("How can I hear about medicine recalls quickly?", "Sign up for FDA recall emails, or add your family’s medicines to Sanivius, which checks FDA recalls twice a day and alerts you if one matches."),
        ],
        sources=[("FDA: Understanding drug recalls, what to know and what to do", "https://www.fda.gov/drugs/drug-recalls/understanding-drug-recalls-what-know-and-what-do"),
                 ("FDA: Recalls, market withdrawals and safety alerts", "https://www.fda.gov/safety/recalls-market-withdrawals-safety-alerts"),
                 ("FDA: Drug recall information for consumers", "https://www.fda.gov/drugs/drug-recalls/drug-recall-information-consumers-health-care-professionals-and-industry")],
        cta=("Let Sanivius watch your medicines", "Add the medicines you and your parents take. Sanivius checks FDA recalls twice a day and alerts you if one matches, with the official notice.", "./#setup", "Add medicines"),
        related=["medicine-shortage-what-to-do", "check-drug-interactions", "manage-parent-medicines-long-distance"],
    )

    guide(
        published="2026-12-27", slug="check-drug-interactions", cat="Medicines",
        title="How to check for drug interactions",
        seo="How to check for drug interactions",
        desc="How medicines can interact with other medicines, foods like grapefruit, alcohol, supplements and health conditions, and the questions to ask your pharmacist.",
        card="Medicines, foods, alcohol and supplements that don’t mix, and what to ask the pharmacist.",
        quick="""<p>The most reliable way to check for interactions is to <b>ask a pharmacist to review every medicine, vitamin and supplement</b> the person takes, ideally at one pharmacy that sees the full list. Also:</p>
<ul><li>Read the <b>Drug Facts</b> label on every over-the-counter medicine. It says what not to combine it with.</li>
<li>Ask whether <b>grapefruit, alcohol or certain foods</b> affect the medicine.</li>
<li>Bring an up-to-date list to every appointment.</li></ul>""",
        sections=[
            ("The kinds of interactions", """<ul><li><b>Drug with drug:</b> two medicines that strengthen, weaken or change each other. This includes prescription and over-the-counter medicines.</li>
<li><b>Drug with food or drink:</b> grapefruit juice, alcohol, and some foods can change how a medicine works.</li>
<li><b>Drug with supplement:</b> vitamins and herbal products can interact too.</li>
<li><b>Drug with a health condition:</b> some medicines aren’t safe with certain conditions, like high blood pressure or kidney disease.</li></ul>"""),
            ("Grapefruit and other common examples", """<p>With most medicines affected by grapefruit juice, the FDA explains, the juice lets more of the drug into the blood, which can cause more side effects. Not every medicine is affected, so ask about yours.</p>
<table><tr><th>Combination</th><th>Why it matters</th></tr>
<tr><td>Grapefruit with some cholesterol, blood pressure and heart medicines</td><td>Can raise the drug level in the blood.</td></tr>
<tr><td>Warfarin with leafy greens high in vitamin K</td><td>Big changes in how much you eat can change how well warfarin works.</td></tr>
<tr><td>Some antibiotics and thyroid medicines with dairy</td><td>Can reduce how much medicine is absorbed.</td></tr>
<tr><td>Alcohol with sleep aids, pain medicines or anxiety medicines</td><td>Can increase drowsiness and other dangers.</td></tr></table>"""),
            ("How to check, step by step", """<ol><li><b>Make one complete list:</b> every prescription, over-the-counter medicine, vitamin and supplement, with the dose.</li>
<li><b>Use one pharmacy</b> when you can, so its system can flag interactions.</li>
<li><b>Ask for a “brown bag” review:</b> bring all the bottles to the pharmacist or doctor and go through them together.</li>
<li><b>Ask before adding anything,</b> including cold medicines, sleep aids and supplements.</li>
<li><b>Read the Drug Facts label.</b> Look for “Ask a doctor or pharmacist before use if you are taking…”.</li></ol>
<div class="tip"><b>Medicare tip:</b> people with Medicare drug coverage who take several medicines may qualify for a free medication review through their plan. Ask the plan about Medication Therapy Management.</div>"""),
            ("Questions to ask the pharmacist", """<ul><li>Can I take this with my other medicines and supplements?</li>
<li>Are there foods or drinks, like grapefruit or alcohol, I should avoid?</li>
<li>Should it be taken with food or on an empty stomach?</li>
<li>What side effects mean I should call you or the doctor?</li></ul>
<p>Online interaction checkers can help you prepare questions, but they don’t replace a pharmacist who knows the whole list.</p>"""),
        ],
        faqs=[
            ("What is the best way to check drug interactions?", "Ask a pharmacist to review every medicine, vitamin and supplement together. Using one pharmacy also helps, because its system checks new prescriptions against the full list."),
            ("Can I take my medicine a few hours apart from grapefruit?", "Often no. For many affected medicines, spacing doesn’t prevent the interaction. Ask your pharmacist whether your medicine is affected and how much grapefruit, if any, is safe."),
            ("Do vitamins and supplements interact with medicines?", "Yes, some do. Tell the pharmacist and doctor about every supplement, even ones that seem harmless."),
            ("Are over-the-counter medicines safe to combine?", "Not always. Read each Drug Facts label, and watch for the same active ingredient in two products, such as acetaminophen in a cold medicine and a pain reliever."),
        ],
        sources=[("FDA: Grapefruit juice and some drugs don’t mix", "https://www.fda.gov/consumers/consumer-updates/grapefruit-juice-and-some-drugs-dont-mix"),
                 ("AARP: Food and drug interaction safety guide", "https://www.aarp.org/health/drugs-supplements/info-2022/food-medication-interaction.html"),
                 ("Mayo Clinic: Grapefruit and medication interactions", "https://www.mayoclinic.org/healthy-lifestyle/consumer-health/expert-answers/food-and-nutrition/faq-20057918")],
        cta=("Keep one medicine list for the whole family", "My household keeps every medicine, dose and time in one list you can share with siblings and show the pharmacist, and checks FDA recalls twice a day.", "./#setup", "Start your list"),
        related=["acetaminophen-safe-dose", "manage-parent-medicines-long-distance", "check-if-medicine-is-recalled"],
    )

    guide(
        published="2026-12-27", slug="acetaminophen-safe-dose", cat="Medicines",
        title="How much acetaminophen (Tylenol) is too much?",
        seo="How much acetaminophen (Tylenol) is too much?",
        desc="The FDA’s daily acetaminophen limit for adults, the hidden acetaminophen in cold medicines and prescriptions, warning signs of overdose and what to do.",
        card="The daily limit, the hidden acetaminophen in other medicines, and overdose warning signs.",
        quick="""<p>For adults and children 12 and older, the FDA says the total acetaminophen in 24 hours <b>should not be more than 4,000 mg</b>, from all medicines combined. Some product labels set a lower daily maximum; always follow the label.</p>
<ul><li>Acetaminophen is in <b>more than 600 medicines</b>, including cold and flu products and prescription pain pills.</li>
<li>Don’t take two medicines that both contain it unless a doctor tells you to.</li>
<li>Too much can cause <b>severe liver damage</b>. If you think someone took too much, call Poison Control at <b>1-800-222-1222</b> right away, even if they feel fine.</li></ul>""",
        sections=[
            ("Where acetaminophen hides", """<p>Acetaminophen (also called paracetamol outside the US, and sold as Tylenol and many store brands) relieves pain and reduces fever. It’s also an ingredient in:</p>
<ul><li>Cold, flu, cough and sinus medicines</li><li>Nighttime pain relievers and sleep aids</li>
<li>Prescription pain medicines that combine it with codeine, hydrocodone or oxycodone</li></ul>
<p>On prescription labels it may be shortened to <b>APAP</b>, Acetaminoph, Acetaminop, Acetamin or Acetam. On over-the-counter medicines, look under <b>Active ingredients</b> in the Drug Facts label.</p>"""),
            ("How to stay under the limit", """<ol><li><b>Read every label</b> for the dose, how many hours to wait, and the most you can take in a day.</li>
<li><b>Add up the milligrams</b> from every medicine taken that day.</li>
<li><b>Use one acetaminophen product at a time.</b></li>
<li><b>Never take more than the label says,</b> even if the pain or fever continues. Call the doctor instead.</li></ol>
<div class="warn">The liver warning on acetaminophen labels says severe liver damage may occur with more than the daily maximum, with other acetaminophen products, or with 3 or more alcoholic drinks every day while using it. Ask a doctor before use if you have liver disease.</div>"""),
            ("Children’s doses", """<p>Children’s doses depend on weight and age. Use only the dosing device that comes with the product, follow the chart on the label, and ask your pediatrician or pharmacist if you’re unsure. Don’t give adult products to children unless a doctor says to.</p>"""),
            ("Signs of too much acetaminophen", """<p>Symptoms of an overdose may include nausea, vomiting, stomach pain, confusion, and yellow skin or eyes. Some people have <b>no symptoms at first</b>, and signs can take days to appear, when liver damage may already be serious.</p>
<p>If you think someone took too much, call <b>Poison Control at 1-800-222-1222</b> or 911 right away. Don’t wait for symptoms.</p>"""),
        ],
        faqs=[
            ("What is the maximum acetaminophen per day?", "For adults and children 12 and older, the FDA says no more than 4,000 mg in 24 hours from all medicines combined. Some labels set a lower limit for that product; follow the label."),
            ("Can I take Tylenol and a cold medicine together?", "Only if the cold medicine doesn’t contain acetaminophen, or a doctor tells you to. Many cold and flu products already contain it."),
            ("What does APAP mean on my prescription?", "APAP is an abbreviation for acetaminophen. A prescription with APAP in the name counts toward the daily limit."),
            ("Is acetaminophen safe with alcohol?", "The label warns of liver damage risk with 3 or more alcoholic drinks every day while using it. Ask your doctor if you drink regularly."),
        ],
        sources=[("FDA: Acetaminophen, safe use of OTC pain relievers", "https://www.fda.gov/drugs/safe-use-over-counter-pain-relievers-and-fever-reducers/acetaminophen"),
                 ("FDA: Don’t double up on acetaminophen", "https://www.fda.gov/consumers/consumer-updates/dont-double-acetaminophen"),
                 ("FDA: Don’t overuse acetaminophen", "https://www.fda.gov/consumers/consumer-updates/dont-overuse-acetaminophen"),
                 ("FDA: Acetaminophen information by drug class", "https://www.fda.gov/drugs/information-drug-class/acetaminophen")],
        cta=("See every medicine in one place", "Add your family’s medicines to My household to spot two products with the same ingredient, get dose reminders, and hear about recalls.", "./#setup", "Add medicines"),
        related=["check-drug-interactions", "is-expired-medicine-safe", "check-if-medicine-is-recalled"],
    )

    # ------------------------------------------------------------ Babies and kids
    guide(
        published="2026-12-27", slug="when-to-turn-car-seat-forward-facing", cat="Babies and kids",
        title="When to turn a car seat forward-facing, and when to switch to a booster",
        seo="When to turn a car seat forward-facing",
        desc="NHTSA’s car seat stages by age and size: rear-facing, forward-facing, booster and seat belt, plus the seat belt fit test and where to get a free check.",
        card="Rear-facing, forward-facing, booster and seat belt, by age and size, plus the seat belt fit test.",
        quick="""<p>Keep your child <b>rear-facing as long as possible</b>, until they reach the top height or weight limit for rear-facing on their car seat. NHTSA says it’s the best way to keep them safe. Then:</p>
<ol><li><b>Forward-facing seat with a harness and tether</b> until they outgrow its limits.</li>
<li><b>Booster seat</b> until the seat belt fits properly.</li>
<li><b>Seat belt</b>, in the back seat through at least age 12.</li></ol>
<p>Children under 1 should always ride rear-facing.</p>""",
        sections=[
            ("The four stages at a glance", """<table><tr><th>Stage</th><th>Typical ages (NHTSA)</th><th>Move on when</th></tr>
<tr><td>Rear-facing car seat</td><td>Birth to 12 months always; 1 to 3 years as long as possible</td><td>Your child reaches the seat’s rear-facing height or weight limit</td></tr>
<tr><td>Forward-facing with harness</td><td>After outgrowing rear-facing, through ages 4 to 7</td><td>Your child reaches the seat’s forward-facing limit</td></tr>
<tr><td>Booster seat</td><td>After outgrowing the harness, often ages 8 to 12</td><td>The seat belt fits properly without it</td></tr>
<tr><td>Seat belt</td><td>Once it fits</td><td>Back seat through at least age 12</td></tr></table>
<p>The limits that matter are the ones on <b>your seat’s label and manual</b>, not just age. The American Academy of Pediatrics also recommends staying rear-facing to the seat’s maximum, which for most children is age 2 or older.</p>"""),
            ("Why rear-facing is safest", """<p>In a crash, a rear-facing seat cradles your child and moves with them, spreading the force across the back of the seat and protecting the head, neck and spine. Convertible and all-in-one seats usually have higher rear-facing limits than infant seats, so children can stay rear-facing longer.</p>
<p>Bent legs aren’t a reason to turn a child forward. Children are comfortable with their legs bent or crossed.</p>"""),
            ("Forward-facing: always use the tether", """<p>Once your child moves to a forward-facing seat, NHTSA recommends always using the top tether, whether the seat is installed with the vehicle seat belt or the lower anchors, if both the car seat and vehicle makers allow it. The tether limits how far the child’s head moves forward in a crash.</p>"""),
            ("The seat belt fit test", """<p>Your child is ready to leave the booster when the seat belt fits like this:</p>
<ul><li>The <b>lap belt</b> lies snugly across the upper thighs, not the stomach.</li>
<li>The <b>shoulder belt</b> lies snugly across the shoulder and chest, not across the neck or face.</li></ul>
<div class="warn">Never put a rear-facing car seat in front of an active air bag. The back seat is the safest place for all children under 13.</div>"""),
            ("Get it checked for free", """<p>Certified child passenger safety technicians check car seats for free at inspection stations around the country. Find one at <a href="https://www.nhtsa.gov/carseatinspection">NHTSA.gov/carseatinspection</a>. State laws also set minimum rules, which vary by state.</p>"""),
        ],
        faqs=[
            ("When can my baby face forward in the car?", "Not before age 1, and ideally not until they reach the top rear-facing height or weight limit of their car seat. For most children that’s age 2 or older."),
            ("Is it OK if my child’s legs touch the back seat?", "Yes. Bent legs aren’t a safety problem, and children are usually comfortable. Keep them rear-facing until they reach the seat’s limit."),
            ("When can my child stop using a booster seat?", "When the seat belt fits properly: the lap belt across the upper thighs and the shoulder belt across the chest and shoulder. NHTSA notes many children need a booster until 8 to 12 years old."),
            ("When can kids ride in the front seat?", "NHTSA recommends keeping children in the back seat through at least age 12."),
        ],
        sources=[("NHTSA: Car seats and booster seats", "https://www.nhtsa.gov/vehicle-safety/car-seats-and-booster-seats"),
                 ("NHTSA: Car seat recommendations for children (PDF)", "https://www.nhtsa.gov/sites/nhtsa.gov/files/nhtsacarseatrecommendations.pdf"),
                 ("NHTSA: Find a car seat inspection station", "https://www.nhtsa.gov/carseatinspection"),
                 ("Utah Department of Public Safety: Rear-facing", "https://clickit.utah.gov/rear-facing/")],
        cta=("Get car seat recall alerts", "Add your car seat to My household and Sanivius checks NHTSA for new car seat recalls twice a day.", "./#setup", "Add your car seat"),
        related=["check-car-seat-recall", "babyproofing-checklist", "safe-sleep-baby-product-recalls"],
    )

    guide(
        published="2026-12-27", slug="babyproofing-checklist", cat="Babies and kids",
        title="Babyproofing checklist: the hazards that matter most",
        seo="Babyproofing checklist: the hazards that matter",
        desc="A room-by-room babyproofing checklist from CPSC guidance: furniture tip-overs, button batteries, magnets, medicines, stairs, windows, cords and hot water.",
        card="Tip-overs, button batteries, magnets, medicines, stairs, windows, cords and hot water.",
        quick="""<p>Start with the hazards that cause the most serious injuries:</p>
<ol><li><b>Anchor</b> dressers, bookcases and TVs to the wall.</li>
<li><b>Lock up</b> medicines, cleaners and laundry pods, up high.</li>
<li><b>Keep button batteries and strong magnets</b> out of reach. If a child swallows one, go to the emergency room right away.</li>
<li><b>Install gates</b> at the top and bottom of stairs.</li>
<li><b>Use cordless window coverings</b> and window guards or stops.</li>
<li>Save <b>Poison Control, 1-800-222-1222</b>, in your phone.</li></ol>""",
        sections=[
            ("Furniture and TV tip-overs", """<p>Furniture, TVs and ranges can tip over and crush young children. CPSC advises anchoring them:</p>
<ul><li>Strap dressers, bookcases and tall furniture to the wall with anti-tip kits.</li>
<li>Mount flat-screen TVs on the wall, or anchor them and put them on low, sturdy furniture.</li>
<li>Don’t put toys or remotes on top of furniture where kids will climb for them.</li>
<li>Make sure your range has its anti-tip bracket installed.</li></ul>"""),
            ("Button batteries and magnets", """<p>Coin-size button batteries can cause severe burns inside the body within hours if swallowed. CPSC knows of dozens of deaths and tens of thousands of emergency room visits from swallowed or inserted button batteries. A federal law, Reese’s Law, now requires child-resistant battery compartments and packaging, but older products and remotes are still around.</p>
<ul><li>Check that battery compartments on remotes, key fobs, scales and toys are secured.</li>
<li>Store spare and used batteries out of sight and reach.</li>
<li>Keep high-powered magnet sets away from children; swallowing more than one can cause serious internal injuries.</li></ul>
<div class="warn">If you think a child swallowed a button battery or magnet, go to the emergency room immediately. Don’t wait for symptoms.</div>"""),
            ("Medicines, cleaners and laundry pods", """<ul><li>Keep medicines, vitamins and supplements up and away, in a locked cabinet if you can, including grandparents’ pill organizers and purses.</li>
<li>Store cleaners and laundry pods in their original containers, latched and out of reach.</li>
<li>Close child-resistant caps fully every time. Child-resistant doesn’t mean childproof.</li></ul>"""),
            ("Stairs, windows and cords", """<ul><li><b>Stairs:</b> use hardware-mounted safety gates at the top of stairs; pressure gates are for the bottom or between rooms.</li>
<li><b>Windows:</b> install window guards or stops. Screens won’t stop a fall. Keep at least one window in each room usable as a fire escape.</li>
<li><b>Cords:</b> use cordless window coverings. Loose cords can strangle a child.</li>
<li><b>Furniture placement:</b> keep cribs, beds and chairs away from windows.</li></ul>"""),
            ("Kitchen, bathroom and the rest of the house", """<ul><li>Set your water heater to 120°F to help prevent scald burns.</li>
<li>Use outlet covers and keep cords out of reach.</li>
<li>Never leave a young child alone in or near a bathtub, pool or bucket of water.</li>
<li>Install smoke and carbon monoxide alarms on every level and near bedrooms.</li>
<li>Check every baby product for recalls; see <a href="../safe-sleep-baby-product-recalls/">safe sleep and baby product recalls</a>.</li></ul>"""),
        ],
        faqs=[
            ("When should I start babyproofing?", "Before your baby starts rolling and crawling, usually by about 6 months. Do the big items first: anchoring furniture, locking up medicines and securing batteries."),
            ("What do I do if my child swallows a button battery?", "Go to the emergency room right away, even if your child seems fine. Button batteries can cause serious burns inside the body within hours."),
            ("Do I need to anchor furniture if my child doesn’t climb?", "Yes. Children can pull drawers out and climb without warning. Anchor dressers, bookcases and TVs before you need to."),
            ("Should grandparents babyproof too?", "Yes, especially medicines. Pill organizers, purses and nightstands are common sources of child poisonings when children visit."),
        ],
        sources=[("CPSC: Childproofing your home", "https://www.cpsc.gov/safety-education/safety-guides/kids-and-babies/Childproofing-Your-Home?language=en"),
                 ("CPSC: Button cell and coin battery FAQs", "https://www.cpsc.gov/FAQ/Button-Cell-and-Coin-Battery-FAQs"),
                 ("CPSC: Reese’s Law leads to a new federal safety standard", "https://www.cpsc.gov/Newsroom/News-Releases/2023/Making-Families-Safer-from-Button-Cell-or-Coin-Battery-Dangers-Reeses-Law-Leads-to-New-Federal-Mandatory-Safety-Standard")],
        cta=("Get recall alerts for baby gear", "Add your crib, stroller, high chair and other baby gear to My household. Sanivius checks CPSC recalls twice a day.", "./#setup", "Add baby gear"),
        related=["safe-sleep-baby-product-recalls", "when-to-turn-car-seat-forward-facing", "check-baby-formula-recall"],
    )

    guide(
        published="2026-12-27", slug="check-baby-formula-recall", cat="Babies and kids",
        title="How to check if your baby formula is recalled",
        seo="How to check if your baby formula is recalled",
        desc="Find the lot number on your baby formula, check it against FDA and company recall notices, what to do if it’s recalled, and the warning signs to watch for.",
        card="Find the lot number, check it against the recall, and what to do if it matches.",
        quick="""<p>Look on the <b>bottom of the can or package</b> for the lot number and use-by date. Then check them against the recall notice on the <a href="https://www.fda.gov/safety/recalls-market-withdrawals-safety-alerts">FDA recalls page</a> or the company’s recall website. If it matches:</p>
<ol><li><b>Stop using it right away.</b></li>
<li>Take a photo of the lot number and use-by date.</li>
<li>Follow the notice’s instructions for returning, keeping or discarding it.</li>
<li>Call your pediatrician about a replacement and any symptoms.</li></ol>""",
        sections=[
            ("Find the lot number", """<p>Formula recalls usually cover specific lots, made at a certain plant during a certain time, not every can of a brand. The lot number is a code of letters and numbers printed on the bottom of the container, near the use-by date. Many company recall pages let you enter the lot number to check it.</p>
<div class="tip"><b>Tip:</b> take a photo of the bottom of each new can. If a recall is announced later, you’ll have the lot number even after the can is gone.</div>"""),
            ("If your formula is recalled", """<ol><li><b>Stop feeding it</b> and switch to a formula that isn’t recalled. Ask your pediatrician if you’re unsure what to use, especially for specialty formulas.</li>
<li><b>Record the lot number and use-by date</b> with a photo.</li>
<li><b>Follow the recall notice.</b> Some ask you to return it for a refund; during some investigations, health officials ask families to keep it for a while or to photograph it before throwing it away.</li>
<li><b>Watch your baby closely</b> and call the doctor with any concerns.</li></ol>"""),
            ("Warning signs to watch for", """<p>Symptoms depend on the germ involved. Get medical care right away if your baby has:</p>
<ul><li>Fever, poor feeding, excessive crying or very low energy (signs CDC links to Cronobacter infection), or seizures</li>
<li>Constipation, poor feeding, a weak cry, loss of head control or a flat facial expression (signs of infant botulism)</li></ul>"""),
            ("Safe feeding during a recall or shortage", """<div class="warn">The FDA advises parents never to dilute infant formula and not to make or feed homemade formula. Avoid buying imported formula online, which may be counterfeit.</div>
<p>If you can’t find your usual formula, call your pediatrician. They can suggest a safe equivalent.</p>"""),
        ],
        faqs=[
            ("Where is the lot number on baby formula?", "On the bottom of the can or package, usually near the use-by date. It’s a code of letters and numbers."),
            ("Is my brand of formula safe if only some lots are recalled?", "Usually yes. Recalls typically cover specific lots. If your lot number isn’t listed, the recall doesn’t cover it."),
            ("Can I water down formula to make it last?", "No. The FDA warns never to dilute infant formula. Call your pediatrician if you’re running low."),
            ("Can I make homemade baby formula?", "No. The FDA advises against making or feeding homemade infant formula."),
        ],
        sources=[("FDA: Powdered infant formula recall, what to know", "https://www.fda.gov/consumers/powdered-infant-formula-recall-what-know"),
                 ("FDA: Investigation of Cronobacter infections, powdered infant formula", "https://www.fda.gov/food/outbreaks-foodborne-illness/fda-investigation-cronobacter-infections-powdered-infant-formula-february-2022"),
                 ("HealthyChildren.org (AAP): What to know about infant formula recalls", "https://healthychildren.org/English/tips-tools/ask-the-pediatrician/Pages/What-should-I-know-about-the-infant-formula-recall.aspx")],
        cta=("Know about formula recalls fast", "Sanivius checks FDA recalls twice a day. Use Quick check to look up a can, or get recall alerts in your daily email.", "./#quick", "Check a product"),
        related=["check-food-recall", "babyproofing-checklist", "safe-sleep-baby-product-recalls"],
    )

    # ------------------------------------------------------------ Food
    guide(
        published="2026-12-27", slug="food-poisoning-symptoms", cat="Food and pets",
        title="Food poisoning: symptoms, what to do, and when to see a doctor",
        seo="Food poisoning: symptoms and when to see a doctor",
        desc="The common symptoms of food poisoning, how to care for someone at home, the five signs that mean see a doctor, and who is at higher risk of serious illness.",
        card="Common symptoms, home care, the five signs to see a doctor, and who’s at higher risk.",
        quick="""<p>Common food poisoning symptoms are <b>diarrhea, stomach pain or cramps, nausea, vomiting and fever</b>. Most people get better on their own; the key is drinking plenty of fluids. CDC says to <b>see a doctor</b> for any of these:</p>
<ol><li>Bloody diarrhea</li><li>Fever higher than 102°F</li><li>Vomiting so often you can’t keep liquids down</li><li>Signs of dehydration</li><li>Diarrhea for more than 3 days</li></ol>""",
        sections=[
            ("Common symptoms and timing", """<p>Symptoms depend on the germ. They can start within 30 minutes to a few hours (for example, staph food poisoning) or days to weeks later (for example, Listeria). They can last a few hours or several days.</p>
<p>Because symptoms can appear long after the meal, the last thing you ate isn’t always the cause.</p>"""),
            ("Care at home", """<ul><li><b>Drink plenty of fluids</b> to prevent dehydration. Small, frequent sips help if you’re vomiting.</li>
<li>Rest, and ease back into bland foods when you can.</li>
<li>Older adults, young children and anyone at higher risk should ask a doctor about oral rehydration solutions.</li>
<li>Wash hands well and don’t prepare food for others while sick.</li></ul>"""),
            ("Signs of dehydration", """<p>Watch for little or no urination, a very dry mouth or throat, and feeling dizzy when standing up. In young children, watch for no wet diapers for several hours, crying without tears and unusual sleepiness. Anyone with signs of dehydration should see a doctor.</p>"""),
            ("Who is at higher risk", """<p>Some people are more likely to get very sick and should call a doctor sooner:</p>
<ul><li>Adults 65 and older</li><li>Children younger than 5</li><li>People with weakened immune systems</li><li>Pregnant people, who should see a doctor for fever and flu-like symptoms</li></ul>
<div class="warn">Get emergency care for trouble breathing or swallowing, blurred or double vision, or muscle weakness, which can be signs of botulism.</div>"""),
            ("Was it a recalled food?", """<p>If you think a food made you sick, keep the package, report it to your local health department, and check whether it has been recalled. See <a href="../check-food-recall/">how to check if a food is recalled</a>.</p>"""),
        ],
        faqs=[
            ("How long does food poisoning last?", "It depends on the germ. Many cases last from a few hours to a few days. See a doctor if diarrhea lasts more than 3 days."),
            ("When should I go to the doctor for food poisoning?", "For bloody diarrhea, fever over 102°F, vomiting so often you can’t keep liquids down, signs of dehydration, or diarrhea lasting more than 3 days."),
            ("How soon do food poisoning symptoms start?", "Anywhere from about 30 minutes to several weeks after eating, depending on the germ."),
            ("What should I drink with food poisoning?", "Plenty of fluids. Ask a doctor about oral rehydration solutions for young children, older adults and others at higher risk."),
        ],
        sources=[("CDC: Food poisoning symptoms", "https://www.cdc.gov/food-safety/signs-symptoms/index.html"),
                 ("CDC: Five signs of severe food poisoning", "https://stacks.cdc.gov/view/cdc/83516"),
                 ("NIDDK: Symptoms and causes of food poisoning", "https://www.niddk.nih.gov/health-information/digestive-diseases/food-poisoning/symptoms-causes"),
                 ("FoodSafety.gov: Key facts about food poisoning", "https://www.foodsafety.gov/blog/key-facts-about-food-poisoning")],
        cta=("Hear about food recalls in your state", "Sanivius tracks FDA and USDA food recalls and outbreaks, and tells you about the ones that reach your family’s states.", "./#setup", "Set up alerts"),
        related=["check-food-recall", "safe-cooking-temperatures", "how-long-leftovers-last"],
    )

    guide(
        published="2026-12-27", slug="safe-cooking-temperatures", cat="Food and pets",
        title="Safe cooking temperatures for chicken, beef, pork, fish and leftovers",
        seo="Safe cooking temperatures chart",
        desc="The USDA safe minimum internal temperatures for chicken, turkey, ground beef, steaks, pork, fish, eggs and leftovers, plus how to use a food thermometer.",
        card="The USDA temperatures for poultry, ground meat, steaks, pork, fish, eggs and leftovers.",
        quick="""<table><tr><th>Food</th><th>Safe minimum</th></tr>
<tr><td>Chicken and turkey (whole, parts, ground)</td><td><b>165°F</b></td></tr>
<tr><td>Ground beef, pork, veal, lamb</td><td><b>160°F</b></td></tr>
<tr><td>Beef, pork, veal, lamb steaks, chops and roasts</td><td><b>145°F</b>, then rest 3 minutes</td></tr>
<tr><td>Fish and shellfish</td><td><b>145°F</b></td></tr>
<tr><td>Egg dishes</td><td><b>160°F</b></td></tr>
<tr><td>Leftovers and casseroles</td><td><b>165°F</b></td></tr></table>
<p>Use a food thermometer. Color isn’t a reliable sign that meat is done.</p>""",
        sections=[
            ("Why a thermometer matters", """<p>You can’t tell by looking whether meat is safely cooked. Ground beef can turn brown before it’s hot enough, and cooked pork can still be a little pink when it’s safe. The only way to know is to measure the internal temperature with a food thermometer.</p>"""),
            ("How to use a food thermometer", """<ol><li>Insert it into the <b>thickest part</b> of the food, away from bone, fat or gristle.</li>
<li>For thin foods like burgers, insert it sideways into the middle.</li>
<li>Check in more than one spot for large items like roasts and whole birds.</li>
<li>Clean the thermometer with hot, soapy water after each use.</li></ol>"""),
            ("Rest time", """<p>Steaks, chops and roasts of beef, pork, veal and lamb should rest for <b>at least 3 minutes</b> after they reach 145°F. During rest time, the temperature stays steady or keeps rising, which helps kill germs.</p>"""),
            ("Seafood without a thermometer", """<ul><li><b>Fish:</b> 145°F, or until the flesh is opaque and separates easily with a fork.</li>
<li><b>Shrimp, lobster, crab and scallops:</b> cook until the flesh is pearly or white and opaque.</li>
<li><b>Clams, oysters and mussels:</b> cook until the shells open.</li></ul>"""),
            ("Keep food out of the danger zone", """<p>Germs grow fastest between 40°F and 140°F. Refrigerate leftovers within 2 hours (1 hour if it’s above 90°F outside), and reheat them to 165°F. Keep your fridge at 40°F or below and your freezer at 0°F or below.</p>
<div class="tip"><b>Caregiver tip:</b> older adults, young children, pregnant people and people with weakened immune systems are more likely to get seriously ill from food poisoning, so measuring matters most when you cook for them.</div>"""),
        ],
        faqs=[
            ("What temperature should chicken be cooked to?", "165°F, measured in the thickest part. That applies to whole birds, breasts, legs, thighs, wings and ground poultry."),
            ("What temperature is safe for ground beef?", "160°F. Ground meat needs a higher temperature than steaks because grinding spreads germs from the surface throughout the meat."),
            ("Is pork safe if it’s a little pink?", "Pork steaks, chops and roasts are safe at 145°F with a 3-minute rest, even if the meat is still slightly pink. Ground pork needs 160°F."),
            ("What temperature should leftovers be reheated to?", "165°F, or until hot and steaming. Bring soups, sauces and gravies to a rolling boil."),
        ],
        sources=[("FoodSafety.gov: Safe minimum internal temperature chart", "https://www.foodsafety.gov/food-safety-charts/safe-minimum-internal-temperatures"),
                 ("USDA FSIS: Safe minimum internal temperature chart", "https://www.fsis.usda.gov/es/node/3293"),
                 ("USDA FSIS: Leftovers and food safety", "https://www.fsis.usda.gov/es/node/3288")],
        cta=("Get food recall alerts", "Sanivius tracks USDA and FDA food recalls and outbreaks. Get the ones that matter for your family in the app or your daily email.", "./#setup", "Set up alerts"),
        related=["how-long-leftovers-last", "food-poisoning-symptoms", "check-food-recall"],
    )
