"""
The night of 14-15 April 1912, as data the app can step through.

Times are ship's time. Lifeboat launch times and head-counts are the usual
historical estimates (sources disagree by a few minutes and a few people).
"""

from __future__ import annotations

import random

# Lifeboats: (name, side, launch minute after midnight, people aboard at launch (est.), capacity)
LIFEBOATS = [
    ("No. 5", "starboard", 43, 36, 65),
    ("No. 7", "starboard", 45, 28, 65),
    ("No. 6", "port", 55, 24, 65),
    ("No. 3", "starboard", 60, 32, 65),
    ("No. 1", "starboard", 70, 12, 40),
    ("No. 8", "port", 70, 27, 65),
    ("No. 9", "starboard", 80, 40, 65),
    ("No. 16", "port", 85, 53, 65),
    ("No. 14", "port", 90, 40, 65),
    ("No. 12", "port", 95, 29, 65),
    ("No. 11", "starboard", 97, 70, 65),
    ("No. 13", "starboard", 103, 55, 65),
    ("No. 2", "port", 105, 18, 40),
    ("No. 15", "starboard", 105, 70, 65),
    ("No. 4", "port", 110, 34, 65),
    ("No. 10", "port", 110, 57, 65),
    ("Collapsible C", "starboard", 120, 43, 47),
    ("Collapsible D", "port", 125, 20, 47),
]
TOTAL_SEATS = 1178
PEOPLE_ABOARD = 2224
SURVIVORS = 710

PORTS = {
    "S": {"name": "Southampton", "country": "England", "date": "10 April 1912",
          "blurb": "The voyage starts here at noon. Most passengers, and nearly all the crew, board at Southampton."},
    "C": {"name": "Cherbourg", "country": "France", "date": "10 April 1912",
          "blurb": "That evening the ship anchors off Cherbourg. Small tenders bring passengers out, many of them wealthy travellers from across Europe."},
    "Q": {"name": "Queenstown", "country": "Ireland", "date": "11 April 1912",
          "blurb": "The last stop, now called Cobh. Most who board here are Irish emigrants travelling third class to start a new life in America."},
}

CLASSES = {
    1: {"name": "First Class", "decks": "A-E", "where": "staterooms high up and amidships",
        "boat_deck": "a short climb", "perks": "Grand staircase, à la carte restaurant, Turkish bath, squash court."},
    2: {"name": "Second Class", "decks": "D-F", "where": "cabins toward the stern",
        "boat_deck": "several decks up", "perks": "Comfortable cabins, a library and a dining saloon as good as first class on other ships."},
    3: {"name": "Third Class", "decks": "D-G", "where": "berths low in the ship, at the bow and the stern",
        "boat_deck": "a long, confusing route", "perks": "Clean, simple cabins, a general room and a smoking room. Better than steerage on most ships of the day."},
}


def boats_launched(minute: int) -> list[tuple]:
    return [b for b in LIFEBOATS if b[2] <= minute]


def is_child(p: dict) -> bool:
    return p["age"] <= 14


def location(p: dict) -> str:
    """A rough, historically sensible spot on the ship for this passenger."""
    if p["pclass"] == 1:
        return "first"
    if p["pclass"] == 2:
        return "second"
    # Single men in third class were berthed in the bow; families and single women at the stern.
    if p["sex"] == "male" and not is_child(p) and p["sibsp"] + p["parch"] == 0:
        return "third_bow"
    return "third_stern"


def _family_phrase(p: dict) -> str:
    bits = []
    if p.get("spouse"):
        bits.append("your husband" if p["sex"] == "female" else "your wife")
    if p.get("children"):
        bits.append("your child" if p["children"] == 1 else f"your {p['children']} children")
    if p.get("parents"):
        bits.append("your parent" if p["parents"] == 1 else "your parents")
    if p.get("siblings"):
        bits.append("your brother or sister" if p["siblings"] == 1 else f"your {p['siblings']} siblings")
    if not bits:
        return ""
    if len(bits) == 1:
        return bits[0]
    return ", ".join(bits[:-1]) + " and " + bits[-1]


# Each moment: label, minute (after midnight), headline, what happened, ship drawing settings.
MOMENTS = [
    dict(key="berg", label="11:40 PM", minute=-20, title="Iceberg, right ahead",
         event="The lookouts in the crow's nest spot an iceberg dead ahead. The ship swings to port, "
               "but not far enough: the ice scrapes along the starboard side, below the waterline.",
         ship=dict(angle=0, sink=0, iceberg=True)),
    dict(key="andrews", label="12:00 AM", minute=0, title="The damage is fatal",
         event="Thomas Andrews, the ship's designer, inspects the damage with Captain Smith. "
               "Too many watertight compartments are open to the sea. Titanic will sink, probably "
               "within about an hour and a half.",
         ship=dict(angle=0.6, sink=2)),
    dict(key="muster", label="12:15 AM", minute=15, title="Uncover the boats",
         event="Captain Smith orders the lifeboats uncovered and the passengers woken. There are 20 boats "
               "with seats for 1,178 people, about half of the 2,200 or so on board. The wireless "
               "operators send the distress call. The Carpathia, about 58 miles away, turns toward Titanic, "
               "but she is nearly four hours away.",
         ship=dict(angle=1.0, sink=3)),
    dict(key="first_boat", label="12:45 AM", minute=45, title="The first boats go down",
         event="Lifeboats 5 and 7 are lowered from the starboard side with most seats empty. No. 7 holds "
               "28 people in a boat built for 65. Distress rockets go up. Many passengers would rather stay "
               "on a huge, brightly lit ship than get into a small boat on a black sea.",
         ship=dict(angle=2.0, sink=7, rocket=True)),
    dict(key="tilt", label="1:20 AM", minute=80, title="You can feel the slope",
         event="The bow is well down now and the tilt of the deck is obvious. Passengers who turned down a "
               "seat an hour ago are crowding toward the boats, and boats are leaving fuller.",
         ship=dict(angle=3.6, sink=12, rocket=True)),
    dict(key="crowds", label="1:45 AM", minute=105, title="Every seat counts",
         event="Boats 11 and 15 leave with about 70 people each. On the port side, Second Officer Lightoller "
               "lets almost no men board. On the starboard side, First Officer Murdoch lets men in when no "
               "women are waiting. For many men, which side of the ship they were on decided everything.",
         ship=dict(angle=5.5, sink=18)),
    dict(key="last_boat", label="2:05 AM", minute=125, title="The last lifeboat",
         event="Collapsible D, the last boat lowered, leaves with about 20 people aboard. More than 1,500 people "
               "are still on the ship. Two collapsible boats remain, lashed to the roof of the officers' "
               "quarters. The band is still playing.",
         ship=dict(angle=8.5, sink=26)),
    dict(key="plunge", label="2:18 AM", minute=138, title="The lights go out",
         event="The bow plunges under and the stern rises out of the water. The lights flicker and go out. "
               "The hull breaks apart between the third and fourth funnels.",
         ship=dict(angle=20, sink=40, lights=False, pivot=480)),
    dict(key="gone", label="2:20 AM", minute=140, title="Titanic is gone",
         event="The stern slips under. Hundreds of people are in the water, which is about −2 °C (28 °F). "
               "Very few of the lifeboats go back to look for survivors.",
         ship=dict(sunk=True)),
    dict(key="rescue", label="4:10 AM", minute=250, title="Carpathia",
         event="The Carpathia picks up the first lifeboat, No. 2. By about 8:30 AM every boat has been reached. "
               "About 710 people survived.",
         ship=dict(sunk=True, carpathia=True, dawn=True)),
]
MOMENT_LABELS = [m["label"] for m in MOMENTS]


def personal_line(key: str, p: dict) -> str:
    """What this moment looks like from where *you* are standing."""
    loc = location(p)
    fam = _family_phrase(p)
    woman_or_child = p["sex"] == "female" or is_child(p)

    if key == "berg":
        return {
            "first": "Up in first class it's a faint shudder and a long grinding noise. In the smoking room, card players barely look up.",
            "second": "In your second-class cabin toward the stern you feel a slight jar. A few minutes later you notice the engines have stopped.",
            "third_bow": "Your berth is low in the bow, close to where the ice hit. The jolt wakes you, and soon some men in the forward berths find water on the floor.",
            "third_stern": "Your berth is low at the stern, where third-class families and single women sleep. The jolt is milder back here, and at first few people are worried.",
        }[loc]
    if key == "andrews":
        return "Nobody has told the passengers anything yet. " + (
            "Stewards say there's nothing to worry about, and many first-class passengers believe them."
            if loc == "first" else
            "Some people wander out into the corridors to ask what happened. The crew says it's nothing serious."
        )
    if key == "muster":
        if loc == "first":
            return "Your steward knocks, helps you into a life jacket and points you toward the Boat Deck: " + CLASSES[1]["boat_deck"] + " from your stateroom."
        if loc == "second":
            return "A steward tells you to put on your life jacket and go up top. It's freezing on deck, and many people go back inside to wait."
        return ("Stewards gather third-class passengers in the corridors below. The way up to the Boat Deck is a maze of "
                "stairs and passages, and gates between the classes, put there to meet U.S. immigration rules, slow the route.")
    if key == "first_boat":
        if woman_or_child:
            line = "A crew member waves you forward: women and children first."
            if fam and (p.get("spouse") or p.get("siblings") or p.get("parents")):
                line += f" The hardest part is leaving {fam}; some women refused to go without their husbands."
            return line
        line = "Officers are calling for women and children. Grown men are expected to stand back."
        if fam:
            line += f" You try to get {fam} into a boat first."
        return line
    if key == "tilt":
        if loc.startswith("third"):
            return "More third-class passengers are finding their way up to the Boat Deck, but many of the boats have already gone."
        return "You're on the Boat Deck. The band is playing ragtime, and the slope under your feet keeps growing."
    if key == "crowds":
        if woman_or_child:
            return "If you're not in a boat yet, officers are still pushing women and children to the front of every crowd."
        return ("If you're on the starboard side, Murdoch might let you into a boat when there's a gap. "
                "On the port side, Lightoller will not.")
    if key == "last_boat":
        return "If you're not in a boat by now, your options are almost gone."
    if key == "plunge":
        return "Everyone still aboard is climbing toward the rising stern, or jumping."
    if key == "gone":
        return "In the boats, people listen to the cries in the dark and argue about whether to row back."
    if key == "rescue":
        return "Did you make it into a boat? Your fate is on the next screen."
    return ""


def live_the_night(p: dict, survived: bool, rng: random.Random) -> dict:
    """A short, plausible epilogue for one 'roll' of the night."""
    name = p.get("short_name") or "You"
    if survived:
        boats = LIFEBOATS
        woman_or_child = p["sex"] == "female" or is_child(p)
        if not woman_or_child:
            # Grown men mostly got away on Murdoch's starboard side; Lightoller turned them back on the port side.
            boats = [b for b in LIFEBOATS if b[1] == "starboard"]
        weights = [b[3] for b in boats]
        boat = rng.choices(boats, weights=weights, k=1)[0]
        h, m = divmod(boat[2], 60)
        when = f"{h or 12}:{m:02d} AM"
        return {
            "survived": True,
            "headline": f"{name} survived.",
            "body": (f"You climb into Lifeboat {boat[0]} on the {boat[1]} side as it's lowered at {when}, "
                     f"with about {boat[3]} others in a boat built for {boat[4]}. "
                     "Hours of cold and darkness later, the Carpathia's lights appear, and you're hauled aboard after dawn."),
        }
    endings = [
        "You were still aboard when the last lifeboat left at 2:05 AM.",
        "You reached the Boat Deck too late. The forward boats were already gone.",
        "You stayed with the people you were travelling with, to the end.",
        "You went into the water when the ship went down, about −2 °C.",
    ]
    return {
        "survived": False,
        "headline": f"{name} did not survive.",
        "body": rng.choice(endings) + " You were one of more than 1,500 people lost that night.",
    }
