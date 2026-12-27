"""Guides batch 2, part B (published December 27, 2026): food and pets, cars, home and seasons, illnesses, scams.
Every number and rule here is taken from the official source listed with the guide."""


def add(guide):
    # ------------------------------------------------------------ Food and pets
    guide(
        published="2026-12-27", slug="how-long-leftovers-last", cat="Food and pets",
        title="How long are leftovers good in the fridge?",
        seo="How long are leftovers good in the fridge?",
        desc="USDA rules for leftovers: refrigerate within 2 hours, eat within 3 to 4 days, freeze for 3 to 4 months, and reheat to 165°F. Plus when to throw food out.",
        card="Refrigerate within 2 hours, eat within 3 to 4 days, and reheat to 165°F.",
        quick="""<ul><li><b>Refrigerate within 2 hours</b> of cooking, or within 1 hour if it’s above 90°F.</li>
<li><b>Eat or freeze within 3 to 4 days.</b></li>
<li><b>Frozen leftovers</b> stay safe indefinitely but taste best within 3 to 4 months.</li>
<li><b>Reheat to 165°F</b>, or until hot and steaming.</li></ul>
<p>When in doubt, throw it out. Germs that cause food poisoning usually don’t change how food looks, smells or tastes.</p>""",
        sections=[
            ("The 2-hour rule", """<p>Germs grow fastest between 40°F and 140°F, the “danger zone.” The USDA says to refrigerate leftovers within 2 hours of cooking or of taking food out of a warming appliance, and to throw away perishable food left out longer than 2 hours (1 hour if the temperature is above 90°F, like at a summer picnic or in a hot car).</p>"""),
            ("How long common leftovers last", """<table><tr><th>Leftover</th><th>Refrigerator (40°F or below)</th></tr>
<tr><td>Cooked chicken, turkey, beef, pork or ham</td><td>3 to 4 days</td></tr>
<tr><td>Soups, stews and casseroles</td><td>3 to 4 days</td></tr>
<tr><td>Pizza, pasta, rice and cooked vegetables</td><td>3 to 4 days</td></tr>
<tr><td>Restaurant and takeout leftovers</td><td>3 to 4 days</td></tr></table>
<p>If you won’t eat leftovers within 4 days, freeze them right away. The USDA says frozen leftovers stay safe indefinitely at 0°F but are best within 3 to 4 months.</p>"""),
            ("Cool and store leftovers the right way", """<ul><li>Divide large amounts into small, shallow containers so they cool quickly.</li>
<li>It’s fine to put warm food straight in the refrigerator.</li>
<li>Cover leftovers or wrap them in airtight packaging.</li>
<li>Label containers with the date, so everyone knows when day 4 is.</li></ul>"""),
            ("Reheat and thaw safely", """<ul><li>Reheat leftovers to <b>165°F</b>, measured with a food thermometer. Bring soups, sauces and gravies to a rolling boil.</li>
<li>Stir and rotate food in the microwave so it heats evenly.</li>
<li>Thaw frozen leftovers in the refrigerator, in cold water, or in the microwave, never on the counter.</li>
<li>Leftovers thawed in the refrigerator can be refrozen.</li></ul>
<div class="tip"><b>Caregiver tip:</b> if you cook for an older parent, label each container with the date and a “use by” day. Older adults are more likely to get seriously ill from food poisoning.</div>"""),
        ],
        faqs=[
            ("Are leftovers good after 5 days?", "The USDA recommends eating or freezing leftovers within 3 to 4 days. After that, the risk of food poisoning goes up, even if the food looks and smells fine."),
            ("Can I eat food left out overnight?", "No. Throw away perishable food left at room temperature for more than 2 hours, or more than 1 hour above 90°F."),
            ("Can I put hot food in the fridge?", "Yes. Refrigerate it within 2 hours. Dividing it into shallow containers helps it cool faster."),
            ("How many times can I reheat leftovers?", "For safety, reheat only what you’ll eat, to 165°F each time. Repeated reheating lowers quality, and leftovers still need to be eaten within 3 to 4 days."),
        ],
        sources=[("USDA FSIS: Leftovers and food safety", "https://www.fsis.usda.gov/es/node/3288"),
                 ("Mayo Clinic: How long can you safely keep leftovers?", "https://www.mayoclinic.org/healthy-lifestyle/nutrition-and-healthy-eating/expert-answers/food-safety/faq-20058500"),
                 ("FoodSafety.gov: Safe minimum internal temperatures", "https://www.foodsafety.gov/food-safety-charts/safe-minimum-internal-temperatures")],
        cta=("Get food recall alerts", "Sanivius tracks USDA and FDA food recalls and outbreaks, and tells you about the ones that reach your family’s states.", "./#setup", "Set up alerts"),
        related=["safe-cooking-temperatures", "food-poisoning-symptoms", "power-outage-food-and-medicine"],
    )

    guide(
        published="2026-12-27", slug="foods-toxic-to-dogs", cat="Food and pets",
        title="Foods that are toxic to dogs, and what to do if your dog eats one",
        seo="Foods toxic to dogs, and what to do",
        desc="Chocolate, xylitol, grapes and raisins, onions, garlic, macadamia nuts and more: the people foods that can poison dogs and cats, and who to call right away.",
        card="Chocolate, xylitol, grapes, onions and more, and who to call if your pet eats one.",
        quick="""<p>Never give dogs these foods:</p>
<ul><li><b>Chocolate</b> (dark and baking chocolate are the most dangerous)</li><li><b>Xylitol</b>, a sweetener in sugar-free gum, candy and some peanut butters</li>
<li><b>Grapes and raisins</b>, which can cause kidney failure</li><li><b>Onions, garlic and chives</b></li>
<li><b>Macadamia nuts</b>, <b>alcohol</b>, <b>raw yeast dough</b> and <b>caffeine</b></li></ul>
<p>If your pet eats something toxic, call your veterinarian or the <b>ASPCA Animal Poison Control Center at (888) 426-4435</b> right away.</p>""",
        sections=[
            ("The most dangerous foods", """<table><tr><th>Food</th><th>Why it’s dangerous</th></tr>
<tr><td>Chocolate, coffee and caffeine</td><td>Contain methylxanthines. The darker the chocolate, the higher the risk; baking chocolate and cocoa powder are the worst.</td></tr>
<tr><td>Xylitol</td><td>Found in sugar-free gum, candy, baked goods and some nut butters. Very toxic to dogs.</td></tr>
<tr><td>Grapes and raisins</td><td>Can cause kidney failure, even in small amounts in some dogs.</td></tr>
<tr><td>Onions, garlic and chives</td><td>Can damage red blood cells, in any form: raw, cooked or powdered.</td></tr>
<tr><td>Macadamia nuts</td><td>Can cause weakness, vomiting and tremors.</td></tr>
<tr><td>Alcohol and raw yeast dough</td><td>Can cause vomiting, poor coordination and worse. Dough can also expand in the stomach.</td></tr></table>
<p>ASPCA Poison Control says foods are the second most common reason for its calls, led by grapes, raisins, xylitol gums, onions and garlic, with chocolate close behind.</p>"""),
            ("If your pet eats something toxic", """<ol><li><b>Stay calm and move your pet away</b> from the food.</li>
<li><b>Note what and how much</b> they ate, and when. Keep the package.</li>
<li><b>Call right away:</b> your veterinarian, the ASPCA Animal Poison Control Center at (888) 426-4435, or the Pet Poison Helpline at (855) 764-7661. Both are available 24 hours; a consultation fee may apply.</li>
<li><b>Don’t make your pet vomit</b> unless a veterinarian tells you to.</li></ol>
<div class="warn">Don’t wait for symptoms. With some poisons, like xylitol and grapes, early treatment matters most.</div>"""),
            ("Safer treats to share, sparingly", """<p>ASPCA lists some foods that are generally fine in small, plain portions, cut into pieces and without seeds, cores or peels: apples, bananas, blueberries, strawberries, carrots, broccoli, plain popcorn, and xylitol-free peanut butter. Ask your vet about your pet’s diet.</p>"""),
            ("Medicines are the top pet poison", """<p>Human medicines, both over-the-counter and prescription, are among the most common things pets are poisoned by. Keep pill organizers, purses and nightstands out of reach, and never give a pet human medicine without your veterinarian’s advice.</p>"""),
        ],
        faqs=[
            ("What should I do if my dog ate chocolate?", "Call your veterinarian or ASPCA Animal Poison Control at (888) 426-4435 right away. Tell them your dog’s weight, the type of chocolate and how much was eaten."),
            ("Can dogs eat grapes or raisins?", "No. Grapes and raisins can cause kidney failure in dogs. Call your vet or Poison Control if your dog eats any."),
            ("Is peanut butter safe for dogs?", "Plain peanut butter without xylitol is generally fine in small amounts. Check the label: some peanut and nut butters contain xylitol, which is very toxic to dogs."),
            ("Are these foods dangerous for cats too?", "Many are, including chocolate, onions, garlic, grapes and alcohol. Keep them away from all pets."),
        ],
        sources=[("ASPCA: People foods to avoid feeding your pets", "https://aspca.org/pet-care/animal-poison-control/people-foods-avoid-feeding-your-pets"),
                 ("ASPCA: The top 10 pet toxins of 2025", "https://www.aspca.org/node/70174"),
                 ("ASPCApro: People foods pets should never eat", "https://www.aspcapro.org/resource/people-foods-pets-should-never-eat"),
                 ("AAHA: Household pet toxins", "https://www.aaha.org/resources/household-pet-toxins/")],
        cta=("Get pet food recall alerts", "Add your pet’s food brands to My household. Sanivius checks FDA pet food recalls twice a day and alerts you if one matches.", "./#setup", "Add pet food"),
        related=["check-pet-food-recall", "babyproofing-checklist", "check-food-recall"],
    )

    # ------------------------------------------------------------ Cars
    guide(
        published="2026-12-27", slug="airbag-recall-do-not-drive", cat="Cars",
        title="Air bag recalls and “Do Not Drive” warnings: what to do",
        seo="Air bag recalls and Do Not Drive warnings",
        desc="Check your car for an open Takata air bag recall in two minutes, what a Do Not Drive warning means, free repairs and towing, and the risk of fake replacements.",
        card="Check your VIN, what Do Not Drive means, free repairs, and fake replacement air bags.",
        quick="""<p>Enter your 17-character VIN at <a href="https://www.nhtsa.gov/recalls">NHTSA.gov/recalls</a>. If your car has an open air bag recall, <b>call a dealer to schedule the free repair</b>.</p>
<ul><li>If it’s under a <b>“Do Not Drive” warning</b>, don’t drive it. Many automakers offer free towing, mobile repair and sometimes a loaner.</li>
<li>More than 67 million Takata air bags have been recalled in the US. Defective inflators can explode in a crash and send metal fragments into the car.</li>
<li>Bought a used car that was in a crash? Have the air bags inspected; illegal replacement air bags have killed drivers.</li></ul>""",
        sections=[
            ("Why air bag recalls are urgent", """<p>The Takata air bag recalls are the largest and most complex vehicle recalls in US history. Over time, heat and humidity can make the defective inflators rupture when the air bag deploys, sending sharp metal fragments toward the driver and passengers. NHTSA has confirmed deaths and hundreds of injuries in the US from these air bags.</p>"""),
            ("Check your car in two minutes", """<ol><li>Find your VIN on the driver’s side of the dashboard (look through the windshield), on the driver’s door frame, or on your registration or insurance card.</li>
<li>Enter it at <a href="https://www.nhtsa.gov/recalls">NHTSA.gov/recalls</a>.</li>
<li>If a recall shows as <b>incomplete</b>, call a dealer for that brand. The repair is free.</li></ol>
<p>Step-by-step help: <a href="../check-car-recall-by-vin/">how to check your car for recalls by VIN</a>.</p>"""),
            ("What a “Do Not Drive” warning means", """<p>For the oldest and most dangerous inflators, NHTSA and automakers have told owners not to drive the vehicle at all until it’s repaired. Do Not Drive warnings cover certain vehicles from Acura, BMW, Chrysler, Dodge, Ford, Honda, Infiniti, Mazda, Nissan, Pontiac and Toyota.</p>
<div class="warn">If your vehicle is under a Do Not Drive warning, park it and call the dealer or automaker. Ask for free towing or mobile repair. Don’t let family members drive it in the meantime.</div>"""),
            ("Used cars and fake replacement air bags", """<p>NHTSA has also warned about illegal replacement air bag inflators, many from a Chinese maker marked “DTN,” installed after a crash or theft. They have killed drivers in otherwise survivable crashes. In 2026 NHTSA banned their sale and import.</p>
<ul><li>These aftermarket parts <b>aren’t tied to your VIN</b>, so a recall search won’t find them.</li>
<li>If your car has had an air bag deploy before, has a salvage or rebuilt title, or you don’t know its history, <b>have a qualified shop inspect the air bags</b>.</li>
<li>Buy replacement air bags only through a dealer or reputable repair shop using genuine parts.</li></ul>"""),
            ("Check a parent’s car too", """<p>Older vehicles are more likely to have the most dangerous inflators, and older relatives may not see recall letters. Check the VIN of every car in the family, including cars passed down to teens.</p>"""),
        ],
        faqs=[
            ("How do I know if my car has a Takata air bag recall?", "Enter your VIN at NHTSA.gov/recalls. It shows any open recall, including air bag recalls, for your exact vehicle."),
            ("Is the air bag repair free?", "Yes. Recall repairs are free at the automaker’s dealers, and many automakers offer free towing or mobile repair for Do Not Drive vehicles."),
            ("Can I drive my car until the air bag is replaced?", "Not if it’s under a Do Not Drive warning. For other open air bag recalls, schedule the free repair as soon as possible."),
            ("Does a clean VIN check mean my used car’s air bags are safe?", "Not always. Illegal replacement air bags installed after a crash aren’t linked to the VIN. If the car’s history is unknown or it was in a crash, have the air bags inspected."),
        ],
        sources=[("NHTSA: Takata recall spotlight", "https://www.nhtsa.gov/equipment/takata-recall-spotlight"),
                 ("NHTSA: Critical Do Not Drive warning for certain vehicles", "https://www.nhtsa.gov/takata-recall-spotlight/do-not-drive-warning"),
                 ("NHTSA: FCA Do Not Drive warning for unrepaired Takata recalls", "https://nhtsa.gov/press-releases/do-not-drive-warning-unrepaired-takata-chrysler-dodge-jeep"),
                 ("NHTSA: Deadly air bag replacements", "https://www.nhtsa.gov/air-bags/deadly-air-bag-replacements"),
                 ("NHTSA: Ban on sale and import of defective air bag inflators", "https://nhtsa.gov/press-releases/banning-sale-import-deadly-air-bag-inflators")],
        cta=("Let Sanivius watch your family’s cars", "Add each car’s make, model and year to My household. Sanivius checks NHTSA for new recalls twice a day.", "./#setup", "Add your cars"),
        related=["check-car-recall-by-vin", "check-car-seat-recall", "scams-targeting-older-adults"],
    )

    # ------------------------------------------------------------ Home and seasons
    guide(
        published="2026-12-27", slug="carbon-monoxide-poisoning", cat="Home and seasons",
        title="Carbon monoxide poisoning: symptoms, detectors and prevention",
        seo="Carbon monoxide poisoning: signs and prevention",
        desc="The symptoms of carbon monoxide poisoning, where to put CO detectors, generator and heater safety, and what to do if the alarm goes off. From CDC guidance.",
        card="Symptoms, where to put detectors, generator and heater safety, and what to do if the alarm sounds.",
        quick="""<p>Carbon monoxide (CO) is a gas you can’t see or smell. Its symptoms feel <b>like the flu</b>: headache, dizziness, weakness, upset stomach, vomiting, chest pain and confusion.</p>
<ul><li>Put <b>battery-operated or battery backup CO detectors</b> near every sleeping area.</li>
<li>Never run a <b>generator</b> inside your home or garage. Keep it outside, more than 20 feet from windows, doors and vents.</li>
<li>Never heat your home with a gas oven.</li></ul>
<div class="warn">If the CO alarm sounds or someone has symptoms, get everyone outside to fresh air right away and call 911.</div>""",
        sections=[
            ("Why CO is so dangerous", """<p>CDC says more than 400 Americans die each year from unintentional CO poisoning not linked to fires, and more than 100,000 visit an emergency department. Anyone can be poisoned, but infants, older adults and people with heart disease, anemia or breathing problems are more likely to get sick. People who are asleep or have been drinking can die before they notice symptoms.</p>"""),
            ("Where CO comes from", """<p>CO is produced whenever fuel is burned: furnaces, gas water heaters, gas stoves and ovens, fireplaces, wood stoves, portable generators, grills, lanterns and car engines. It can build up indoors and in garages, even with a door or window open.</p>"""),
            ("CO detectors", """<ul><li>Install battery-operated or battery backup CO detectors <b>near every sleeping area</b>.</li>
<li>Check the batteries when you change your clocks each spring and fall.</li>
<li>Replace detectors as the manufacturer says; they wear out.</li>
<li>Consider one with a digital readout, which shows lower CO levels too.</li></ul>
<div class="tip"><b>Caregiver tip:</b> check that your parents have working CO detectors, especially if they use gas heat or a fireplace. It’s a five-minute job on your next visit.</div>"""),
            ("Prevention checklist", """<ul><li>Have your heating system, water heater and any gas, oil or coal appliances serviced every year.</li>
<li>Have your chimney checked or cleaned every year.</li>
<li><b>Generators:</b> only outside, more than 20 feet from windows, doors and vents. Never in a home, basement or garage.</li>
<li>Never use a gas oven or stove to heat your home.</li>
<li>Never burn charcoal or use a camp stove indoors.</li>
<li>Never leave a car running in a garage, even with the door open.</li></ul>"""),
            ("If the alarm goes off", """<ol><li>Get everyone, including pets, outside to fresh air immediately.</li>
<li>Call 911 from outside.</li>
<li>Don’t go back in until emergency responders say it’s safe.</li>
<li>Have the source found and fixed before using the appliance again.</li></ol>"""),
        ],
        faqs=[
            ("What are the first signs of carbon monoxide poisoning?", "Headache, dizziness, weakness, upset stomach, vomiting, chest pain and confusion. They’re often mistaken for the flu, especially if several people in the home feel sick at once."),
            ("Where should I put a carbon monoxide detector?", "CDC recommends battery-operated or battery backup detectors near every sleeping area in your home."),
            ("How far should a generator be from the house?", "CDC says more than 20 feet from windows, doors and vents, and never inside a home or garage, even with doors and windows open."),
            ("Can you smell carbon monoxide?", "No. CO is odorless and colorless, which is why detectors are essential."),
        ],
        sources=[("CDC: Carbon monoxide poisoning basics", "https://www.cdc.gov/carbon-monoxide/about/index.html"),
                 ("CDC: Carbon monoxide poisoning, at a glance", "https://www.cdc.gov/carbon-monoxide/index.html"),
                 ("CDC: Carbon monoxide poisoning prevention", "https://www.cdc.gov/nceh/features/copoisoning")],
        cta=("Get warnings before winter storms hit", "Sanivius sends early warnings for winter storms, extreme cold and outages where your family lives, so you can check in before the power goes out.", "./#setup", "Add family places"),
        related=["power-outage-food-and-medicine", "heat-wave-older-adults", "fall-prevention-older-adults"],
    )

    guide(
        published="2026-12-27", slug="fall-prevention-older-adults", cat="Home and seasons",
        title="How to prevent falls in older adults: a caregiver’s checklist",
        seo="How to prevent falls in older adults",
        desc="More than 1 in 4 older adults fall each year. CDC’s proven steps to prevent falls: medicine reviews, exercise, eye checks and a room-by-room home safety list.",
        card="Medicine reviews, exercise, eye checks and a room-by-room home safety list from CDC.",
        quick="""<p>Each year, <b>more than 1 in 4 adults 65 and older falls</b>, and falling once doubles the chance of falling again. CDC’s proven ways to lower the risk:</p>
<ol><li><b>Talk to the doctor</b> about fall risk, and ask the doctor or pharmacist to review medicines that cause dizziness or sleepiness.</li>
<li><b>Exercise</b> to build leg strength and balance, like tai chi.</li>
<li><b>Get eyes checked</b> every year and update glasses.</li>
<li><b>Make the home safer:</b> remove trip hazards, add grab bars, railings and brighter lights.</li></ol>""",
        sections=[
            ("Why falls matter so much", """<p>Falls are the leading cause of injury for adults 65 and older, and the leading cause of injury death in that age group. Each year there are about 3 million emergency department visits for older adult falls. Falls are the most common cause of traumatic brain injuries and cause most hip fractures. Less than half of older adults who fall tell their doctor.</p>"""),
            ("Talk to the doctor, and review medicines", """<ul><li>Ask the doctor to check fall risk at the next visit. CDC’s program for this is called STEADI.</li>
<li>Bring every medicine and supplement for a review. Some, like sleep aids, some blood pressure and anxiety medicines, and some pain medicines, can cause dizziness or drowsiness.</li>
<li>Mention dizziness when standing up, which can be caused by a drop in blood pressure.</li>
<li>Ask about vitamin D and bone health.</li></ul>"""),
            ("Strength, balance and vision", """<ul><li>Exercises that improve strength and balance, such as tai chi, lower fall risk. Many community centers and senior programs offer classes.</li>
<li>CDC’s chair rise exercise strengthens the legs and can be done at home.</li>
<li>Have eyes checked at least once a year and update glasses. Take care with bifocals on stairs.</li>
<li>Wear sturdy, supportive shoes with nonslip soles, at home too.</li></ul>"""),
            ("Room-by-room home safety", """<table><tr><th>Where</th><th>What to do</th></tr>
<tr><td>Floors</td><td>Remove throw rugs, clutter and cords from walkways.</td></tr>
<tr><td>Stairs</td><td>Railings on both sides, good lighting at the top and bottom, and nothing left on steps.</td></tr>
<tr><td>Bathroom</td><td>Grab bars inside and outside the tub or shower and next to the toilet; nonslip mats.</td></tr>
<tr><td>Bedroom</td><td>A lamp within reach of the bed and night lights on the path to the bathroom.</td></tr>
<tr><td>Kitchen</td><td>Keep everyday items on lower shelves to avoid step stools.</td></tr></table>"""),
            ("After a fall", """<div class="warn">An older person who falls and hits their head should see a doctor right away to make sure they don’t have a brain injury, especially if they take a blood thinner.</div>
<p>Even without an injury, tell the doctor about any fall. A fall can be an early sign of a health problem or a medicine side effect. A medical alert device can help if a parent lives alone.</p>"""),
        ],
        faqs=[
            ("How common are falls in older adults?", "Very. CDC says more than 1 in 4 adults 65 and older falls each year, which is over 14 million people."),
            ("What is the most effective way to prevent falls?", "A combination: a fall risk check and medicine review with the doctor, strength and balance exercise, yearly eye exams, and making the home safer."),
            ("Which medicines increase fall risk?", "Medicines that cause dizziness or sleepiness, such as some sleep aids, anxiety medicines, pain medicines and blood pressure medicines. Ask the pharmacist to review the full list."),
            ("Should my parent see a doctor after a fall?", "Yes if they hit their head, especially on a blood thinner, or if they’re hurt. Even after a minor fall, tell the doctor, because it raises the chance of another."),
        ],
        sources=[("CDC: Older adult falls, facts", "https://www.cdc.gov/falls/data-research/facts-stats"),
                 ("CDC: Older adult falls data", "https://www.cdc.gov/falls/data-research/index.html"),
                 ("CDC: Older adult fall prevention, key points", "https://www.cdc.gov/falls/about/"),
                 ("CDC: Older adult falls fact sheet (PDF)", "https://stacks.cdc.gov/view/cdc/106356/cdc_106356_DS1.pdf")],
        cta=("Keep Mom’s medicines and doctors in one place", "My household keeps your parent’s medicines, doses and times in one list you can share with siblings and take to the medicine review.", "./#setup", "Start a list"),
        related=["manage-parent-medicines-long-distance", "check-drug-interactions", "heat-wave-older-adults"],
    )

    guide(
        published="2026-12-27", slug="power-outage-food-and-medicine", cat="Home and seasons",
        title="Power outage: what food to keep, what to toss, and how to store insulin",
        seo="Power outage: food to keep, toss, and insulin",
        desc="How long food stays safe in the fridge and freezer without power, when to throw it out, and FDA guidance on insulin and other medicines during an outage.",
        card="How long the fridge and freezer stay safe, what to throw out, and insulin storage.",
        quick="""<p>Keep the refrigerator and freezer doors <b>closed</b>. If they stay closed, food stays safe for up to:</p>
<ul><li><b>4 hours</b> in the refrigerator</li><li><b>48 hours</b> in a full freezer</li><li><b>24 hours</b> in a half-full freezer</li></ul>
<p>Throw out perishable food like meat, poultry, fish, eggs, milk and leftovers that has been above 40°F for 2 hours or more. For insulin, FDA says most products can be kept unrefrigerated between 59°F and 86°F for up to 28 days.</p>""",
        sections=[
            ("Before the power goes out", """<ul><li>Keep appliance thermometers in the refrigerator (40°F or below) and freezer (0°F or below).</li>
<li>Freeze containers of water and gel packs to help keep food cold.</li>
<li>Have a cooler ready, and know where to buy dry ice or block ice.</li>
<li>Keep a few days of shelf-stable food and water on hand.</li>
<li>Ask the pharmacist which of your family’s medicines need refrigeration, and how long they can be kept at room temperature.</li></ul>"""),
            ("During the outage", """<ul><li>Keep doors closed as much as possible.</li>
<li>If the power will be out more than 4 hours, move refrigerated food to a cooler with ice.</li>
<li>Don’t use snow or the outdoors as a refrigerator; sun and changing temperatures can warm food.</li>
<li>Never use a generator, grill or camp stove indoors. See <a href="../carbon-monoxide-poisoning/">carbon monoxide safety</a>.</li></ul>"""),
            ("After the power comes back", """<table><tr><th>Food</th><th>What to do</th></tr>
<tr><td>Refrigerated perishables (meat, poultry, seafood, eggs, milk, leftovers) above 40°F for 2+ hours</td><td>Throw out</td></tr>
<tr><td>Frozen food that still has ice crystals or is at 40°F or below</td><td>Safe to refreeze or cook</td></tr>
<tr><td>Any food with an unusual color, smell or texture</td><td>Throw out</td></tr></table>
<div class="warn">Never taste food to decide if it’s safe. When in doubt, throw it out.</div>"""),
            ("Insulin and other medicines", """<ul><li>FDA’s emergency guidance says insulin in vials or cartridges, opened or unopened, can generally be left unrefrigerated between <b>59°F and 86°F for up to 28 days</b> and still work. Some products differ, so check the label or ask the pharmacist.</li>
<li>Keep insulin as cool as you can, but <b>don’t freeze it</b>. Insulin that has frozen should not be used.</li>
<li>Keep it out of direct heat and sunlight, and watch blood sugar closely.</li>
<li>For other refrigerated medicines, like some liquid antibiotics, eye drops and injectables, call the pharmacist about whether they’re still good.</li></ul>
<p>If a medicine may have been damaged, ask the pharmacist about a replacement.</p>"""),
        ],
        faqs=[
            ("How long is food good in the fridge without power?", "Up to 4 hours if the door stays closed. After that, throw out perishable food that has been above 40°F for 2 hours or more."),
            ("How long does a freezer stay cold without power?", "About 48 hours if full and 24 hours if half full, as long as the door stays closed."),
            ("Can I refreeze food that thawed in an outage?", "Yes, if it still has ice crystals or is at 40°F or below."),
            ("Is insulin still good after a power outage?", "FDA says most insulin can be kept between 59°F and 86°F for up to 28 days and still work, but don’t use insulin that froze or got very hot. Check the label and ask your pharmacist."),
        ],
        sources=[("CDC: Keep food safe after a disaster or emergency", "https://www.cdc.gov/food-safety/foods/keep-food-safe-after-emergency.html"),
                 ("FoodSafety.gov: Three ways to keep food safe when you lose power", "https://www.foodsafety.gov/blog/three-ways-keep-food-safe-when-you-lose-power"),
                 ("FDA: Insulin storage and switching between products in an emergency", "https://www.fda.gov/drugs/emergency-preparedness-drugs/information-regarding-insulin-storage-and-switching-between-products-emergency"),
                 ("CDC: Managing insulin in an emergency", "https://www.cdc.gov/diabetes/articles/managing-insulin-in-emergency.html")],
        cta=("Know before the storm", "Sanivius sends early warnings for storms, extreme cold and heat where your family lives, so you can prepare medicines and food in time.", "./#setup", "Add family places"),
        related=["carbon-monoxide-poisoning", "heat-wave-older-adults", "how-long-leftovers-last"],
    )

    guide(
        published="2026-12-27", slug="air-quality-index-wildfire-smoke", cat="Home and seasons",
        title="Air quality index (AQI): what the colors mean and how to protect your family",
        seo="Air quality index: what the colors mean",
        desc="What each AQI color means, who is most sensitive to smoke and air pollution, and practical steps for bad air days: staying indoors, air cleaners and N95s.",
        card="What each AQI color means, who’s most at risk, and what to do on bad air days.",
        quick="""<table><tr><th>AQI</th><th>Color</th><th>What it means</th></tr>
<tr><td>0–50</td><td>Green</td><td>Good</td></tr><tr><td>51–100</td><td>Yellow</td><td>Moderate</td></tr>
<tr><td>101–150</td><td>Orange</td><td>Unhealthy for sensitive groups</td></tr><tr><td>151–200</td><td>Red</td><td>Unhealthy for everyone</td></tr>
<tr><td>201–300</td><td>Purple</td><td>Very unhealthy</td></tr><tr><td>301+</td><td>Maroon</td><td>Hazardous</td></tr></table>
<p>Check your area at <a href="https://www.airnow.gov">AirNow.gov</a>. At orange, older adults, children and people with heart or lung disease should cut back on time and exertion outdoors.</p>""",
        sections=[
            ("What the AQI measures", """<p>The Air Quality Index, run by the EPA and reported on AirNow, puts ozone, particle pollution and other common pollutants on one scale. Values at or below 100 are generally satisfactory. Above 100, air is unhealthy, first for sensitive groups and then for everyone as the number rises. On smoky days, the number is usually driven by fine particles (PM2.5) from wildfire smoke.</p>"""),
            ("Who is most sensitive", """<ul><li>Older adults</li><li>Children and teens</li><li>People with asthma, COPD or other lung disease</li><li>People with heart disease</li><li>Pregnant people</li><li>Outdoor workers</li></ul>
<div class="tip"><b>Caregiver tip:</b> if a parent has heart or lung disease, an orange day is when to call and check that they’re staying inside with windows closed.</div>"""),
            ("What to do on bad air days", """<table><tr><th>Level</th><th>What to do</th></tr>
<tr><td>Orange (101–150)</td><td>Sensitive groups: shorten outdoor activity and take more breaks. Watch for coughing or shortness of breath.</td></tr>
<tr><td>Red (151–200)</td><td>Sensitive groups: avoid long or heavy outdoor exertion. Everyone else: cut back.</td></tr>
<tr><td>Purple (201–300)</td><td>Sensitive groups: avoid all outdoor exertion. Everyone else: limit it.</td></tr>
<tr><td>Maroon (301+)</td><td>Health warning of emergency conditions. Everyone should avoid physical activity outdoors.</td></tr></table>"""),
            ("Cleaner air indoors", """<ul><li>Keep windows and doors closed. If you have central air, use a high-efficiency filter and set it to recirculate.</li>
<li>Use a portable air cleaner with a HEPA filter in the room where you spend the most time.</li>
<li>Don’t add to indoor pollution: avoid frying, burning candles or vacuuming without a HEPA filter.</li>
<li>If you must be outside in heavy smoke, a well-fitted N95 respirator gives much better protection than a cloth or surgical mask.</li></ul>
<div class="warn">Get medical help for chest pain, severe shortness of breath or an asthma attack that doesn’t improve with medicine. Call 911 in an emergency.</div>"""),
        ],
        faqs=[
            ("What AQI is unhealthy?", "Above 100. From 101 to 150 (orange), air is unhealthy for sensitive groups. Above 150 (red and higher), it’s unhealthy for everyone."),
            ("Is it safe to go outside with an AQI of 150?", "For most healthy people, short outdoor time is OK. Older adults, children and people with heart or lung disease should cut back on outdoor activity at that level."),
            ("Do masks help with wildfire smoke?", "A well-fitted N95 respirator helps. Cloth and surgical masks don’t filter the fine particles in smoke well."),
            ("Where can I check the air quality near me?", "AirNow.gov shows current AQI and forecasts by ZIP code, plus a fire and smoke map."),
        ],
        sources=[("AirNow: Air quality index basics", "https://www.airnow.gov/aqi/aqi-basics/?action=aqibasics.aqi"),
                 ("EPA: Wildfire smoke and the Air Quality Index", "https://www.epa.gov/node/297112"),
                 ("EPA AirNow: AQI table and actions", "https://www3.epa.gov/airnow/mobile/AQItable.htm"),
                 ("American Lung Association: Air Quality Index", "https://lung.org/clean-air/outdoors/air-quality-index")],
        cta=("Get air and weather warnings for family places", "Sanivius sends early warnings for smoke, heat and storms where your family lives, with what to do.", "./#setup", "Add family places"),
        related=["heat-wave-older-adults", "carbon-monoxide-poisoning", "flu-covid-rsv-activity-near-me"],
    )

    # ------------------------------------------------------------ Illnesses
    guide(
        published="2026-12-27", slug="norovirus-stomach-bug", cat="Illnesses",
        title="Norovirus (stomach bug): symptoms, how it spreads, and how to stop it",
        seo="Norovirus: symptoms, spread and cleanup",
        desc="Norovirus symptoms, how long it’s contagious, why hand sanitizer isn’t enough, the bleach mix CDC recommends for cleanup, and when to worry about dehydration.",
        card="Symptoms, how long it’s contagious, why sanitizer isn’t enough, and the right bleach mix.",
        quick="""<p>Norovirus causes sudden <b>vomiting and diarrhea</b>, often with nausea and stomach pain. It spreads very easily. To stop it:</p>
<ul><li><b>Wash hands with soap and water.</b> Hand sanitizer doesn’t work well against norovirus.</li>
<li><b>Clean with bleach:</b> CDC recommends 5 to 25 tablespoons of household bleach per gallon of water for surfaces.</li>
<li><b>Stay home</b> and don’t prepare food or care for others for at least <b>2 days (48 hours)</b> after symptoms stop.</li></ul>
<p>The biggest danger is dehydration, especially for young children and older adults.</p>""",
        sections=[
            ("Symptoms and how long it lasts", """<p>The most common symptoms are vomiting, diarrhea, nausea and stomach pain. Some people also have fever, headache and body aches. Symptoms usually start 12 to 48 hours after exposure, and most people feel better in 1 to 3 days.</p>"""),
            ("How it spreads, and for how long", """<p>Norovirus spreads through tiny particles of vomit or stool: by touching contaminated surfaces, sharing food or utensils, eating contaminated food, or caring for someone who is sick. It spreads quickly in nursing homes, daycares, schools and cruise ships.</p>
<p>You’re contagious from the moment you feel sick and for the first few days after you recover. The virus can stay in stool for 2 weeks or more, and it can survive on surfaces for days and resist many disinfectants.</p>"""),
            ("How to clean up after someone is sick", """<ol><li>Wear disposable gloves. Wipe up vomit or stool with paper towels and throw them away in a plastic bag.</li>
<li>Disinfect the area and nearby surfaces with a bleach solution of <b>5 to 25 tablespoons of household bleach (5.25%) per gallon of water</b>, or an EPA-registered disinfectant that works against norovirus.</li>
<li>Wash soiled clothes and linens right away on the longest cycle, and machine dry them.</li>
<li>Take off gloves and wash your hands well with soap and water.</li></ol>"""),
            ("Caring for someone who is sick", """<ul><li>Give small, frequent sips of water or an oral rehydration solution.</li>
<li>Watch for dehydration: less urination, dry mouth and throat, and dizziness when standing. Young children may cry with few or no tears and be unusually sleepy or fussy.</li>
<li>Call the doctor for signs of dehydration, bloody diarrhea, or symptoms that don’t improve after a few days.</li></ul>
<div class="warn">Older adults, young children and people with other health problems can become dehydrated quickly. Get medical care if they can’t keep fluids down.</div>"""),
            ("Visiting a parent in a care home", """<p>Don’t visit someone in a nursing home or hospital while you’re sick, or for at least 2 days after your symptoms stop. Ask the facility if it has an outbreak before you go.</p>"""),
        ],
        faqs=[
            ("How long is norovirus contagious?", "From the moment you feel sick until at least a few days after you recover. The virus can stay in stool for 2 weeks or more, so keep washing hands well."),
            ("Does hand sanitizer kill norovirus?", "Not well. CDC says to wash hands with soap and water. Sanitizer can be used in addition, but not instead."),
            ("What kills norovirus on surfaces?", "A bleach solution of 5 to 25 tablespoons of household bleach per gallon of water, or an EPA-registered disinfectant labeled for norovirus."),
            ("When can I go back to work after norovirus?", "CDC says wait at least 2 days (48 hours) after symptoms stop before preparing food or caring for others. This matters most in restaurants, schools, daycares and care homes."),
        ],
        sources=[("CDC: How to prevent norovirus", "https://www.cdc.gov/norovirus/prevention/"),
                 ("CDC: Norovirus key facts (PDF)", "https://www.cdc.gov/norovirus/downloads/keyfacts.pdf"),
                 ("CDC: Norovirus prevention in long-term care (PDF)", "https://stacks.cdc.gov/view/cdc/52817/cdc_52817_DS1.pdf"),
                 ("Washington State Department of Health: Norovirus", "https://doh.wa.gov/om/node/6014")],
        cta=("See what’s spreading where your family lives", "Sanivius tracks outbreaks and CDC wastewater signals by state, and warns you early when illness is rising where your parents live.", "./#setup", "Add family places"),
        related=["food-poisoning-symptoms", "flu-covid-rsv-activity-near-me", "measles-symptoms"],
    )

    guide(
        published="2026-12-27", slug="measles-symptoms", cat="Illnesses",
        title="Measles: symptoms, the MMR vaccine, and what to do if you’re exposed",
        seo="Measles symptoms, vaccine and exposure",
        desc="Measles symptoms and how the rash spreads, how well the MMR vaccine protects, who needs a dose, and what to do if you or your child was exposed to measles.",
        card="Symptoms and rash, how well MMR protects, who needs a dose, and what to do if exposed.",
        quick="""<p>Measles usually starts with a <b>high fever, cough, runny nose and red, watery eyes</b>. Three to five days later, a rash breaks out on the face at the hairline and spreads down the body.</p>
<ul><li>Two doses of MMR vaccine are about <b>97% effective</b>; one dose is about 93%.</li>
<li>US measles cases in 2026 are more than double the 2025 total.</li>
<li>If you think you or your child has measles or was exposed, <b>call your doctor before going in</b>, so the office can keep others from being exposed.</li></ul>""",
        sections=[
            ("Symptoms, day by day", """<p>Symptoms appear 7 to 14 days after contact with the virus:</p>
<ol><li><b>First:</b> high fever (it can spike above 104°F), cough, runny nose, and red, watery eyes.</li>
<li><b>Two or three days later:</b> tiny white spots may appear inside the mouth.</li>
<li><b>Three to five days after symptoms begin:</b> a rash of flat red spots starts on the face at the hairline and spreads to the neck, trunk, arms, legs and feet.</li></ol>"""),
            ("Why measles is serious", """<p>Measles is one of the most contagious diseases. A person can catch it just by being in a room where someone with measles has been, up to two hours after they left. It can cause pneumonia, the most common cause of measles deaths in young children, and brain swelling. Children under 5, adults over 20, pregnant people and people with weakened immune systems are at higher risk of complications.</p>"""),
            ("The MMR vaccine", """<table><tr><th>Who</th><th>Recommended</th></tr>
<tr><td>Children</td><td>2 doses: at 12–15 months and 4–6 years</td></tr>
<tr><td>Adults without evidence of immunity</td><td>At least 1 documented dose; some higher-risk adults need 2</td></tr>
<tr><td>International travelers</td><td>Fully vaccinated before travel; infants 6–11 months get an early dose</td></tr></table>
<p>CDC considers people born before 1957 protected. People who got 2 doses as children are considered protected for life and don’t need a booster.</p>"""),
            ("If you were exposed", """<ol><li><b>Check vaccination records</b> for everyone exposed.</li>
<li><b>Call your doctor or health department right away.</b> CDC says getting MMR vaccine after exposure isn’t harmful, and it may give some protection if given soon after exposure. Some people, like infants and pregnant people, may be offered another treatment.</li>
<li><b>Watch for symptoms</b> for 3 weeks.</li>
<li><b>Call before visiting</b> a clinic or emergency room, so they can protect other patients.</li></ol>"""),
        ],
        faqs=[
            ("What are the first signs of measles?", "High fever, cough, runny nose and red, watery eyes. The rash comes 3 to 5 days after these first symptoms."),
            ("How effective is the measles vaccine?", "Two doses of MMR are about 97% effective at preventing measles; one dose is about 93%."),
            ("Do adults need a measles booster?", "Not if they had 2 documented doses as children; CDC considers them protected for life. Adults without evidence of immunity should get at least one dose."),
            ("What should I do if my child was exposed to measles?", "Call your doctor or local health department right away, check their vaccine records, and call ahead before visiting any clinic."),
        ],
        sources=[("CDC: About measles", "https://www.cdc.gov/measles/about/"),
                 ("CDC: Measles vaccination", "https://cdc.gov/measles/vaccines"),
                 ("CDC: Questions about measles", "https://www.cdc.gov/measles/about/questions-about-measles.html"),
                 ("CDC: Measles for healthcare providers", "https://www.cdc.gov/measles/hcp/index.html"),
                 ("AMA: What doctors wish patients knew about measles", "https://www.ama-assn.org/delivering-care/public-health/what-doctors-wish-patients-knew-about-measles")],
        cta=("Know when measles reaches your family’s state", "Sanivius tracks measles and other outbreaks by state and warns you early when they reach where your family lives.", "./#setup", "Add family places"),
        related=["flu-covid-rsv-activity-near-me", "norovirus-stomach-bug", "babyproofing-checklist"],
    )

    # ------------------------------------------------------------ Scams
    guide(
        published="2026-12-27", slug="grandparent-scam", cat="Scams and safety",
        title="Grandparent scams: how to spot a fake family emergency",
        seo="Grandparent scams: spot a fake emergency",
        desc="How grandparent and family emergency scams work, including cloned voices and fake videos, the warning signs, what to do on the call, and how to report one.",
        card="How the scam works, cloned voices, the warning signs, and what to do on the call.",
        quick="""<p>If someone calls saying a grandchild or family member is in trouble and needs money: <b>hang up and call the family member yourself</b>, on a number you know, or call another relative to check.</p>
<ul><li>Scammers can <b>clone a voice</b> and fake a video call.</li>
<li>Warning signs: <b>urgency, secrecy</b> (“don’t tell Mom”), and payment by <b>gift cards, wire transfer, crypto or cash</b>, sometimes picked up at your door.</li>
<li>Report it at <a href="https://reportfraud.ftc.gov">ReportFraud.ftc.gov</a>.</li></ul>""",
        sections=[
            ("How the scam works", """<p>A caller pretends to be a grandchild, or a lawyer or police officer calling for them. They say there’s been an accident, an arrest or a medical emergency, often while traveling, and they need money right now. The FTC warns that scammers may use digital tools to clone a loved one’s voice or create fake videos, and sometimes they get details from social media.</p>"""),
            ("The warning signs", """<ul><li><b>It’s urgent</b>, and you’re told you’re the only one who can help.</li>
<li><b>It’s secret:</b> they ask you not to tell other family members.</li>
<li><b>The payment is unusual:</b> gift cards, wire transfers, cryptocurrency, cash sent by mail, or a “courier” coming to your home.</li>
<li><b>The story is emotional</b> and leaves no time to think.</li></ul>
<div class="warn">No real lawyer, court or police department will ask you to pay bail or fines with gift cards or a courier at your door.</div>"""),
            ("What to do on the call", """<ol><li><b>Slow down.</b> Don’t send money or share account details.</li>
<li><b>Hang up</b> and call your grandchild on a number you already have, or call their parents or another relative.</li>
<li><b>Ask a question</b> only the real person would know, or use a family code word if you’ve set one up.</li>
<li><b>Talk to someone you trust</b> before doing anything, even if the caller asked you to keep it secret.</li></ol>"""),
            ("If money was already sent", """<ul><li>Contact your bank, the gift card company or the wire transfer service right away and ask them to stop or reverse the payment.</li>
<li>File a report with local police; it’s a crime.</li>
<li>Report it to the FTC at <a href="https://reportfraud.ftc.gov">ReportFraud.ftc.gov</a>.</li></ul>"""),
            ("Help a parent prepare", """<p>The FTC suggests a simple message for older relatives: “I’ll never call and ask you to send money for an emergency. If someone pressures you to secretly send money to get me out of trouble, that’s a scam.” Agreeing on a family code word ahead of time can also help.</p>
<p>More scams to know about: <a href="../scams-targeting-older-adults/">scams that target older adults</a>.</p>"""),
        ],
        faqs=[
            ("What is a grandparent scam?", "A scam where someone pretends to be a grandchild or other family member in trouble, or a lawyer or officer calling for them, and pressures you to send money quickly and secretly."),
            ("Can scammers really copy a grandchild’s voice?", "Yes. The FTC warns that scammers can use digital tools to clone voices and even fake video calls. Always hang up and call the person directly."),
            ("What should I do if I sent money to a scammer?", "Call your bank or the payment company right away, file a police report, and report it to the FTC at ReportFraud.ftc.gov."),
            ("Does a family code word help?", "It can. Choose a word only family members know, and ask for it if anyone calls asking for emergency money."),
        ],
        sources=[("FTC: Family emergency scams", "https://consumer.ftc.gov/articles/0204-family-emergency-scams"),
                 ("FTC: “Grandpa, I need your help”: how to spot grandkid scams", "https://www.consumer.ftc.gov/consumer-alerts/2026/11/grandpa-i-need-your-help-how-spot-and-avoid-grandkid-scams"),
                 ("FTC: Grandkid scams, Pass It On", "https://www.consumer.ftc.gov/features/pass-it-on/impersonator-scams/grandkid-scams"),
                 ("FTC: How to help an older adult avoid scams", "https://consumer.ftc.gov/consumer-alerts/2023/02/have-i-told-you-lately-i-love-you-and-how-avoid-scams")],
        cta=("Hear about new scams in your parents’ state", "Sanivius tracks health, insurance and recall scams reported by official sources and the news, and tells you about the ones where your family lives.", "./#setup", "Add family places"),
        related=["scams-targeting-older-adults", "manage-parent-medicines-long-distance", "airbag-recall-do-not-drive"],
    )
