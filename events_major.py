"""Major events that disrupt a place: marathons, big games, concerts and festivals, parades, rallies, VIP visits.

Crowds and road closures matter to health: ambulances are slowed, ERs get busier, and heat, cold, crowd
crushes, injuries and the spread of flu or COVID all rise. Headlines are kept only when they name an event
of this kind together with a disruption (closures, traffic, crowds, security) or a crowd incident.
"""
import re

EVENT_TOPICS = [
    ("Crowd incidents", re.compile(r"\b(stampede|crowd (?:crush|surge)|crush of (?:people|fans)|trampl\w+)\b", re.I)),
    ("Marathons and races", re.compile(r"\b(marathon|half[- ]marathon|running festival|road race|turkey trot|triathlon|ironman|fun run|5k|10k|grand prix|bike race|cycling race)\b", re.I)),
    ("Parades and holidays", re.compile(r"\b(parades?|fireworks|new year'?s eve|ball drop|tree lighting|christmas market|holiday (?:crowds|market|lights)|"
                                        r"mardi gras|carnival|st\.? patrick'?s|fourth of july|july 4th?|thanksgiving day)\b", re.I)),
    ("Concerts and festivals", re.compile(r"\b(concerts?|music festival|festival|fest|tour stop|halftime show|sold[- ]out show|stadium show)\b", re.I)),
    ("Sports events", re.compile(r"\b(super bowl|world series|world cup|olympics?|final four|playoffs?|championship (?:game|parade)|bowl game|stanley cup|nba finals|"
                                 r"game day|gameday|tailgat\w+|stadium|arena|home game|rivalry game|tournament)\b", re.I)),
    ("Rallies and marches", re.compile(r"\b(rally|rallies|march(?:es)? (?:on|through|to|in)|mass gathering|vigil|pilgrimage)\b", re.I)),
    ("Visits and summits", re.compile(r"\b(presidential visit|president'?s visit|motorcade|state visit|summit|pope'?s visit|papal visit|g20|g7|"
                                      r"un general assembly|national special security event)\b", re.I)),
]
DISRUPT_RE = re.compile(r"\b(road closures?|street closures?|closures?|closed roads?|roads? (?:will be |are )?closed|streets? (?:will be |are )?closed|"
                        r"traffic|detours?|gridlock|(?:large|huge|heavy|big|record|massive) crowds|crowds? (?:are |is )?expected|crowd control|expected to draw|attendees|spectators|security (?:zone|perimeter|plan|measures)|"
                        r"no[- ]fly zone|parking (?:restrictions|bans?)|transit (?:changes|delays)|road restrictions|evacuat\w+|"
                        r"hospitali[sz]ed|injur\w+|heat (?:illness|stroke|exhaustion)|medical tents?|ems|ambulances?)\b", re.I)
NOT_EVENT_RE = re.compile(r"\b(score[sd]?|beats?|defeats?|wins?|won|loses|lost to|recap|highlights|odds|betting|fantasy|lineup announced|"
                          r"tickets? (?:on sale|go on sale)|presale|review|stock|shares|market rally|rall(?:y|ies|ied) (?:to|past|from) |"
                          r"draft|injury report|trade|signs|contract|coach|anniversary|film festival lineup|years ago|obituary|"
                          r"poll|polls|stream|how to watch|tv channel|livestream|ranking|rankings|predictions?|mock|recipes?|"
                          r"critici[sz]\w*|petition|urges?|scrap|proposed|proposes|controversy|lineup|reveals|speaks out|says|complain\w*|"
                          r"raises|fundrais\w*|charity|headliners?|announced as|among a|"
                          r"draws? (?:\w+ )?crowds|delights? crowds|crowds (?:turn out|gather\w*|flock\w*)|page \d+)\b", re.I)
# "Stampede" is also a name (Calgary Stampede, Stampede Gap) and old stampedes return in court news.
NOT_INCIDENT_RE = re.compile(r"\b(gap|association|project|claims|copper|mining|tickets?|case|probe|chargesheet|court|hc|inquiry|family|families|"
                             r"appeals?|blames?|fires back|compensation|jurors?|awarded|verdict|lawsuit|sues|headliners?|title matches|dinner show|dolly parton|"
                             r"years? after|rodeo|calgary stampede|stampede (?:park|grounds|days|rodeo))\b", re.I)
HIGH_RE = re.compile(r"\b(stampede|crush|trampl\w+|kill(?:s|ed|ing)|dies|died|injures|dead|deaths?|hospitali[sz]ed|injur\w+|shooting|evacuat\w+|heat stroke|collapsed)\b", re.I)

IMPACT = {
    "Crowd incidents": "Crowd crushes cause injuries and deaths; local ERs may be overwhelmed.",
    "Marathons and races": "Road closures can slow ambulances and trips to care; runners face heat or cold illness.",
    "Parades and holidays": "Crowds and road closures can slow ambulances; expect busier ERs and more injuries.",
    "Concerts and festivals": "Large crowds raise the risk of heat illness, injuries and spread of flu or COVID; traffic can slow care.",
    "Sports events": "Stadium crowds and traffic can slow ambulances and add ER visits; crowds spread respiratory viruses.",
    "Rallies and marches": "Crowds and road closures can block access to hospitals, clinics and pharmacies.",
    "Visits and summits": "Security zones and road closures can delay ambulances and trips to care.",
}


def event_news(text):
    """(topic, status, risk) for a headline about a disruptive major event, or ('', '', '')."""
    if NOT_EVENT_RE.search(text):
        return "", "", ""
    for name, rx in EVENT_TOPICS:
        if rx.search(text):
            if re.search(r"stampede|crush|surge", text, re.I) and NOT_INCIDENT_RE.search(text):
                return "", "", ""  # a name ("Calgary Stampede") or court and family follow-ups to an old incident
            if name == "Crowd incidents" and not HIGH_RE.search(re.sub(r"stampede|crush|trampl\w+", "", text, flags=re.I)):
                continue
            if name != "Crowd incidents" and not DISRUPT_RE.search(text):
                continue
            high = bool(HIGH_RE.search(text)) or name == "Crowd incidents"
            return name, ("Incident reported" if high else "Disruption expected"), ("High" if high else "Low")
    return "", "", ""
