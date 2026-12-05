"""Major public safety incidents: mass shootings, shootings and gun violence, attacks, and police or security
operations that disrupt a place (active-shooter responses, lockdowns, shelter-in-place orders, standoffs,
evacuations, troop or National Guard deployments, large raids).

They matter to health directly (injuries, deaths, trauma) and indirectly: hospitals go on lockdown or divert
ambulances, roads close, and people cannot reach care.
"""
import re

INCIDENT_TOPICS = [
    ("Mass shootings", re.compile(r"\b(mass shootings?|active shooter|shooting spree|shooting rampage|"
                                  r"(?:multiple|several|three|four|five|six|seven|eight|nine|ten|dozen|dozens of|[3-9]|[1-9]\d) (?:\w+ )?(?:people|persons|victims|students|children|adults) "
                                  r"(?:were )?(?:shot|killed|dead|wounded|injured)|"
                                  r"shooting (?:leaves|kills|injures|wounds) (?:three|four|five|six|seven|eight|nine|ten|[3-9]|[1-9]\d))\b", re.I)),
    ("Attacks", re.compile(r"\b(terror(?:ist)? attack|bombing|explosive device|pipe bomb|stabbing spree|mass stabbing|vehicle ramming|car ramming|"
                           r"(?:car|truck|vehicle) (?:plows?|drove|rams?) into (?:a )?crowd|arson attack)\b", re.I)),
    ("Shootings and gun violence", re.compile(r"\b(shootings?|shot (?:dead|and killed|multiple times)|gunfire|gunman|gunmen|gun violence|shots fired|"
                                              r"drive-by|opened fire|fatally shot|school shooting|police shooting|officer-involved shooting)\b", re.I)),
    ("Police and security operations", re.compile(r"\b(lockdowns?|locked down|shelter[- ]in[- ]place|standoff|barricaded|swat|manhunt|bomb threat|"
                                                  r"evacuated after (?:a )?threat|police activity|heavy police presence|"
                                                  r"national guard (?:deploy\w*|troops|arriv\w*|patrol\w*)|troops deployed|military deployment|curfew|"
                                                  r"immigration raids?|ice raids?|federal agents (?:raid\w*|deploy\w*|surge)|road closed (?:due to|for) (?:police|investigation))\b", re.I)),
]
NOT_INCIDENT_RE = re.compile(r"\b(sentenc\w+|pleads?|pleaded|convicted|acquitted|trial|verdict|jury|charged in (?:a |the )?\d{4}|years? (?:ago|after|since)|"
                             r"anniversary|memorial|remember\w*|documentary|movie|film|series|podcast|opinion|op-ed|editorial|column|"
                             r"photo ?shoot|shooting \d+(?:\.\d+)?%|threes|three-pointers?|free throws?|shooting (?:guard|percentage|star|stars|range|schedule|location|wraps|begins)|film shooting|"
                             r"basketball|nba|wnba|ncaa|3-point|three-point|hockey|soccer|golf|shot (?:clock|put|glass)|flu shots?|vaccine shots?|"
                             r"booster shots?|lockdown (?:defense|defence|corner|drills?)|drill|exercise|study|research|report finds|statistics|"
                             r"bill|legislation|lawmakers|policy|ban on|gun laws?|hearing|lawsuit|sues|settlement|fundrais\w*|vigil|"
                             r"justices?|judges?|negligence|claims|appeals? court|supreme court|ruling|rules|liab\w+|damages|"
                             r"plot|co-conspirator|commentary|on this day|foil\w*|thwart\w*|denies|dismiss\w*|resume\w*|bond|accused|wwii|world war|campaign|"
                             r"commemorat\w*|bystander|shooting threat|threat at|raid of|course|training|classes?|seminar|workshop|hosting|hosts|"
                             r"preparedness|strategies|teach\w*|self-defen[cs]e|chatbot|claude|chatgpt|"
                             r"charges? dropped|survivors?|no victims|no threat|threat(?:en\w*)? (?:of|to commit) (?:a )?mass|"
                             r"condemns|reflects|honou?r\w*|a year on|warns|fears|history|19\d{2}|20[01]\d|202[0-4]|"
                             r"war|airstrikes?|drones?|missiles?|boats?|embassy|ukraine|russia\w*|gaza|israel\w*|iran\w*|tehran|houthis?)\b", re.I)
HIGH_RE = re.compile(r"\b(mass shooting|active shooter|shelter[- ]in[- ]place|lockdown|locked down|"
                     r"evacuat\w+|terror|bomb\w*|multiple (?:people|victims)|(?:three|four|five|six|seven|eight|nine|ten|\d{2}) (?:people )?(?:shot|killed|wounded|injured))\b", re.I)
ENDED_RE = re.compile(r"\b(lifted|ends?|ended|all clear|cleared|surrender\w*|arrested|in custody|identif\w+|charged)\b", re.I)
ONGOING_RE = re.compile(r"\b(active shooter|shelter[- ]in[- ]place|lockdown|locked down|standoff|barricaded|manhunt|on the loose|at large|"
                        r"avoid the area|ongoing|developing|police activity|road closed)\b", re.I)

IMPACT = {
    "Mass shootings": "Causes deaths, injuries and lasting trauma; nearby hospitals may lock down or divert ambulances. Call 911 for emergencies; for crisis support call or text 988.",
    "Shootings and gun violence": "Causes injuries, deaths and trauma; gun violence affects mental health across the community.",
    "Attacks": "Causes injuries and deaths; area hospitals may be overwhelmed and roads closed.",
    "Police and security operations": "Lockdowns, closures and deployments can block access to hospitals, clinics and pharmacies and delay ambulances.",
}


def incident_news(text):
    """(topic, status, risk) for a headline about a major public safety incident, or ('', '', '')."""
    if NOT_INCIDENT_RE.search(text):
        return "", "", ""
    for name, rx in INCIDENT_TOPICS:
        if rx.search(text):
            if name == "Attacks" and (re.search(r"\bthreat", text, re.I) or not re.search(
                    r"\b(kill\w*|dead|deaths?|died|injur\w+|wounded|martyred|explosion|blast|evacuat\w+|casualt\w+)\b", text, re.I)):
                continue  # attacks only when people were hurt or a place was evacuated; threats are police operations
            high = name in ("Mass shootings", "Attacks") or bool(HIGH_RE.search(text))
            if re.search(r"\b(charged|arrested|indicted|arraign\w*|in custody|plead\w*|court|identified)\b", text, re.I) and name != "Police and security operations":
                return name, "Reported", "Low"  # a follow-up to an earlier incident, not a new one
            if name == "Police and security operations" and re.search(r"\b(lifted|all clear|cleared|ended)\b", text, re.I):
                high = False  # the lockdown or threat is over
            return name, ("Ongoing" if ONGOING_RE.search(text) and not ENDED_RE.search(text) else "Reported"), ("High" if high else "Low")
    return "", "", ""
