"""
Would You Survive the Titanic?  An interactive Streamlit app.

Flow: board the ship (ticket -> about you -> companions) -> live the night of
14-15 April 1912 minute by minute -> find out your fate, then play with
"what if" scenarios, meet your real-passenger lookalikes and see how people
like you actually fared.

Run with:  streamlit run app.py
"""

from __future__ import annotations

import html
import json
import math
import random
import time
from pathlib import Path

import altair as alt
import joblib
import numpy as np
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

import graphics as g
import story

ROOT = Path(__file__).resolve().parent
LIVE_URL = "https://wouldyousurvivethetitanic-oluwatomiomotoso.streamlit.app/"

st.set_page_config(page_title="Would You Survive the Titanic?", page_icon="🚢", layout="wide")


# ----------------------------------------------------------------------------- data + model

@st.cache_resource
def load_model():
    return joblib.load(ROOT / "models" / "titanic_survival_model.pkl")


@st.cache_data
def load_card() -> dict:
    return json.loads((ROOT / "models" / "model_card.json").read_text())


def _pretty_name(raw: str) -> str:
    """'Cumings, Mrs. John Bradley (Florence Briggs Thayer)' -> 'Mrs. John Bradley Cumings (Florence Briggs Thayer)'"""
    if ", " not in raw:
        return raw
    last, rest = raw.split(", ", 1)
    if "(" in rest:
        before, paren = rest.split("(", 1)
        return f"{before.strip()} {last} ({paren}".replace('"', "")
    return f"{rest} {last}".replace('"', "")


@st.cache_data
def load_passengers() -> pd.DataFrame:
    df = pd.read_csv(ROOT / "Res" / "train.csv")
    df["Embarked"] = df["Embarked"].fillna("S")
    df["DisplayName"] = df["Name"].map(_pretty_name)
    return df


MODEL = load_model()
CARD = load_card()
PAX = load_passengers()
FARES = {int(k): v for k, v in CARD["fare_ranges"].items()}
BASE_RATE = CARD["base_survival_rate"]


def features(p: dict) -> dict:
    return {
        "Pclass": int(p["pclass"]),
        "Sex": p["sex"],
        "Age": float(p["age"]),
        "SibSp": int(min(8, int(p.get("spouse", False)) + p.get("siblings", 0))),
        "Parch": int(min(6, p.get("parents", 0) + p.get("children", 0))),
        "Fare": float(p["fare"]),
        "Embarked": p["embarked"],
    }


def predict(profiles: list[dict]) -> np.ndarray:
    frame = pd.DataFrame([features(p) for p in profiles])
    return MODEL.predict_proba(frame)[:, 1]


def odds(p: dict) -> float:
    return float(predict([p])[0])


# ----------------------------------------------------------------------------- state

DEFAULT = dict(name="", pclass=3, fare=FARES[3]["median"], embarked="S", sex="male", age=25,
               spouse=False, siblings=0, parents=0, children=0)

if "p" not in st.session_state:
    st.session_state.p = dict(DEFAULT)
if "stage" not in st.session_state:
    st.session_state.stage = "intro"


def P() -> dict:
    return st.session_state.p


def title_for(p: dict) -> str:
    if p["sex"] == "female":
        return "Mrs." if p.get("spouse") else "Miss"
    return "Master" if p["age"] < 13 else "Mr."


def with_names(p: dict) -> dict:
    q = dict(p)
    name = (p.get("name") or "").strip()
    q["display_name"] = f"{title_for(p)} {name}" if name else f"{title_for(p)} (your name here)"
    q["short_name"] = f"{title_for(p)} {name}" if name else ""
    q["sibsp"] = features(p)["SibSp"]
    q["parch"] = features(p)["Parch"]
    return q


def bound(field: str, prefix: str = "w_", source: dict | None = None) -> str:
    """Key for a widget that edits P()[field]; re-seeds it when the widget comes back on screen."""
    key = prefix + field
    if key not in st.session_state:
        st.session_state[key] = (source or P())[field]
    return key


def sync(*fields: str) -> None:
    for f in fields:
        if "w_" + f in st.session_state:
            P()[f] = st.session_state["w_" + f]


def go(stage: str) -> None:
    st.session_state.stage = stage
    st.session_state.scroll_top = True


def restart() -> None:
    for k in list(st.session_state.keys()):
        del st.session_state[k]
    st.session_state.p = dict(DEFAULT)
    st.session_state.stage = "intro"


def pick_class(c: int) -> None:
    P()["pclass"] = c
    P()["fare"] = FARES[c]["median"]
    st.session_state["w_fare"] = FARES[c]["median"]


# ----------------------------------------------------------------------------- look & feel

st.html("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@600;700;800&display=swap');
h1, h2, h3, h4 { font-family: 'Playfair Display', Georgia, serif !important; letter-spacing: .2px; }
.block-container { max-width: 1180px; padding-top: 2.2rem; }
.kicker { text-transform: uppercase; letter-spacing: 3px; font-size: .74rem; color: #e9b949; margin-bottom: .2rem; }
.lead { font-size: 1.1rem; color: #d3ccbc; line-height: 1.65; }
.muted { color: #9aa6b5; font-size: .92rem; }
.steps { display:flex; gap:.5rem; margin: .2rem 0 1.2rem; flex-wrap: wrap; }
.step { padding:.35rem .85rem; border-radius: 999px; border:1px solid #2b415c; color:#8f9bab; font-size:.85rem; }
.step.on { background:#e9b949; color:#1b1408; border-color:#e9b949; font-weight:700; }
.step.done { color:#e9b949; border-color:#6b5623; }
.event { background: #0f2033; border:1px solid #22384f; border-radius: 14px; padding: 1rem 1.2rem; height: 100%; }
.event h3 { margin: 0 0 .4rem; font-size: 1.45rem; }
.you { background: linear-gradient(135deg, #2a2210, #1a1a14); border:1px solid #6b5623; border-radius: 14px; padding: 1rem 1.2rem; }
.you .tag { color:#e9b949; font-size:.72rem; letter-spacing:2.5px; text-transform:uppercase; }
.verdict { font-family: 'Playfair Display', Georgia, serif; font-size: 2.1rem; font-weight: 800; line-height: 1.15; margin:.2rem 0 .4rem; }
.bigpct { font-family: 'Playfair Display', Georgia, serif; font-size: 3.4rem; font-weight: 800; text-align:center; margin-top:-.6rem; }
.epilogue { border-radius: 14px; padding: 1rem 1.2rem; margin-top: .6rem; animation: rise .5s ease-out; }
.epilogue.live { background: #10302c; border:1px solid #2f7a6e; }
.epilogue.lost { background: #261a1a; border:1px solid #6e3a32; }
.epilogue b { font-family: 'Playfair Display', Georgia, serif; font-size: 1.3rem; }
@keyframes rise { from { opacity: 0; transform: translateY(8px) } to { opacity: 1; transform: none } }
.fam { font-size: 2.2rem; letter-spacing: .3rem; line-height: 1.4; }
.class-card-title { font-family:'Playfair Display', Georgia, serif; font-size:1.3rem; font-weight:700; }
</style>
""")

if st.session_state.pop("scroll_top", False):
    components.html(
        "<script>const d=window.parent.document;"
        "for (const s of ['[data-testid=\"stMain\"]','[data-testid=\"stAppViewContainer\"]','section.main']) "
        "{const el=d.querySelector(s); if(el){el.scrollTo({top:0});}} window.parent.scrollTo(0,0);</script>",
        height=0,
    )


def step_bar(active: int) -> None:
    names = ["1 · Your ticket", "2 · About you", "3 · Travelling with"]
    chips = "".join(
        f'<span class="step {"on" if i == active else "done" if i < active else ""}">{n}</span>'
        for i, n in enumerate(names)
    )
    st.html(f'<div class="steps">{chips}</div>')


def boarding_pass() -> None:
    p = with_names(P())
    st.html(g.boarding_pass_html(p, story.PORTS[p["embarked"]]))


# ----------------------------------------------------------------------------- stage: intro

def stage_intro() -> None:
    st.html(g.as_img(g.ship_svg(label="Southampton", date="10 April 1912 · Departure day"), "Titanic at Southampton", radius=14))
    st.markdown('<div class="kicker">An interactive voyage · 1912</div>', unsafe_allow_html=True)
    st.title("Would You Survive the Titanic?")
    st.markdown(
        '<p class="lead">Just before midnight on 14 April 1912, the "unsinkable" Titanic hit an iceberg in the '
        "North Atlantic. Less than three hours later she was gone, and more than 1,500 people died with her.<br><br>"
        "Buy a ticket, decide who you are and who you're travelling with, then live through that night "
        "minute by minute. At the end, a machine-learning model trained on real passenger records decides "
        "whether you'd have made it into a lifeboat.</p>",
        unsafe_allow_html=True,
    )
    c1, c2, c3 = st.columns(3)
    c1.metric("People aboard", f"{story.PEOPLE_ABOARD:,}")
    c2.metric("Lifeboat seats", f"{story.TOTAL_SEATS:,}", help="20 boats. Enough for about half the people on board.")
    c3.metric("Survivors", f"≈ {story.SURVIVORS}")
    st.write("")
    st.button("🎟️  Board the ship", type="primary", on_click=go, args=("ticket",))
    st.caption(f"Model: gradient boosting trained on {CARD['trained_on_rows']} real passengers. "
               f"Cross-validated accuracy {CARD['cv']['accuracy']:.0%}.")


# ----------------------------------------------------------------------------- stage: ticket

def stage_ticket() -> None:
    step_bar(0)
    left, right = st.columns([1.25, 1], gap="large")
    with left:
        st.header("Choose your ticket")
        st.markdown('<p class="muted">Where you slept decided how far you were from the lifeboats.</p>',
                    unsafe_allow_html=True)
        cols = st.columns(3)
        for c, col in zip((1, 2, 3), cols):
            info, fr = story.CLASSES[c], FARES[c]
            with col.container(border=True):
                st.markdown(f'<div class="class-card-title">{info["name"]}</div>', unsafe_allow_html=True)
                st.caption(f"Typical fare £{fr['low']:.0f}-£{fr['high']:.0f}")
                st.markdown(f"**Decks {info['decks']}**. {info['perks']}")
                st.markdown(f'<span class="muted">To the Boat Deck: {info["boat_deck"]}.</span>',
                            unsafe_allow_html=True)
                chosen = P()["pclass"] == c
                st.button("✓ Your class" if chosen else "Choose", key=f"class_{c}",
                          type="primary" if chosen else "secondary", on_click=pick_class, args=(c,),
                          width="stretch")

        st.subheader("Where do you board?")
        st.radio("Port of embarkation", options=["S", "C", "Q"], horizontal=True, key=bound("embarked"),
                 format_func=lambda k: f"{story.PORTS[k]['name']}, {story.PORTS[k]['country']}",
                 label_visibility="collapsed")
        sync("embarked")
        st.caption(story.PORTS[P()["embarked"]]["blurb"])

        fr = FARES[P()["pclass"]]
        lo, hi = float(min(fr["low"], 5.0)) if P()["pclass"] == 3 else float(fr["low"]), float(fr["max"])
        key = bound("fare")
        st.session_state[key] = float(min(max(st.session_state[key], lo), hi))
        st.slider("Fare paid for your ticket (£)", min_value=lo, max_value=hi, step=0.25, key=key, format="£%.2f",
                  help="Fares in this data are per ticket, and families often shared one ticket, "
                       "so bigger groups paid bigger fares.")
        sync("fare")
        pos = "budget" if P()["fare"] < fr["median"] * 0.8 else "premium" if P()["fare"] > fr["median"] * 1.6 else "typical"
        st.caption(f"A {pos} fare for {story.CLASSES[P()['pclass']]['name'].lower()} "
                   f"(the median was £{fr['median']:.2f}).")
    with right:
        st.markdown('<div class="kicker">Your boarding pass</div>', unsafe_allow_html=True)
        boarding_pass()
        st.write("")
        b1, b2 = st.columns(2)
        b1.button("← Back", on_click=go, args=("intro",), width="stretch")
        b2.button("Next: about you →", type="primary", on_click=go, args=("you",), width="stretch")


# ----------------------------------------------------------------------------- stage: you

def stage_you() -> None:
    step_bar(1)
    left, right = st.columns([1.25, 1], gap="large")
    with left:
        st.header("Who are you?")
        st.text_input("Your name (for the boarding pass)", key=bound("name"), max_chars=40,
                      placeholder="Type your name")
        sync("name")
        st.radio("You are a…", options=["female", "male"], horizontal=True, key=bound("sex"),
                 format_func=lambda s: "Woman / girl" if s == "female" else "Man / boy")
        sync("sex")
        st.slider("Age", min_value=0, max_value=80, key=bound("age"))
        sync("age")
        if P()["age"] < 14:
            P()["spouse"] = False
            P()["children"] = 0
        age, sex = P()["age"], P()["sex"]
        if age <= 14:
            note = "At the lifeboats you'd count as a child. Officers were loading **women and children first**."
        elif sex == "female":
            note = "As a woman, you'd be near the front of the queue for a lifeboat: **women and children first**."
        elif age >= 60:
            note = "An older man. Some officers waved men your age past; others would not."
        else:
            note = "A grown man. Under **women and children first**, you'd be expected to stand back."
        st.info(note, icon="🛟")
    with right:
        st.markdown('<div class="kicker">Your boarding pass</div>', unsafe_allow_html=True)
        boarding_pass()
        st.write("")
        b1, b2 = st.columns(2)
        b1.button("← Ticket", on_click=go, args=("ticket",), width="stretch")
        b2.button("Next: travelling with →", type="primary", on_click=go, args=("family",),
                  width="stretch")


# ----------------------------------------------------------------------------- stage: family

def _big_family_rate() -> tuple[float, int]:
    fam = PAX["SibSp"] + PAX["Parch"]
    sub = PAX[fam >= 4]
    return float(sub["Survived"].mean()), int(len(sub))


def stage_family() -> None:
    step_bar(2)
    left, right = st.columns([1.25, 1], gap="large")
    adult = P()["age"] >= 14
    with left:
        st.header("Who's travelling with you?")
        c1, c2 = st.columns(2)
        with c1:
            st.toggle("My spouse is aboard", key=bound("spouse"), disabled=not adult)
            st.number_input("Brothers & sisters aboard", 0, 7, key=bound("siblings"))
        with c2:
            st.number_input("Parents aboard", 0, 2, key=bound("parents"))
            st.number_input("Children aboard", 0, 6, key=bound("children"), disabled=not adult)
        sync("spouse", "siblings", "parents", "children")
        if not adult:
            P()["spouse"], P()["children"] = False, 0

        p = P()
        you = "👩" if p["sex"] == "female" and adult else "👨" if adult else ("👧" if p["sex"] == "female" else "👦")
        row = you + ("💍" if p["spouse"] else "") + "🧑" * p["siblings"] + "🧓" * p["parents"] + "🧒" * p["children"]
        st.markdown(f'<div class="fam">{row}</div>', unsafe_allow_html=True)

        n = features(p)["SibSp"] + features(p)["Parch"]
        if n == 0:
            st.caption("Travelling alone. Nobody to look for and nobody to wait for.")
        elif n >= 4:
            rate, cnt = _big_family_rate()
            st.warning(f"Big families had a hard time finding each other in the chaos. Of the {cnt} passengers "
                       f"in this data with 4 or more relatives aboard, only **{rate:.0%}** survived.", icon="⚠️")
        else:
            st.caption(f"{n} relative{'s' if n > 1 else ''} aboard. Small groups could stick together on the Boat Deck.")
    with right:
        st.markdown('<div class="kicker">Your boarding pass</div>', unsafe_allow_html=True)
        boarding_pass()
        st.write("")
        b1, b2 = st.columns(2)
        b1.button("← About you", on_click=go, args=("you",), width="stretch")
        b2.button("🚢 Set sail", type="primary", on_click=go, args=("night",), width="stretch")


# ----------------------------------------------------------------------------- stage: the night

def _night_step(delta: int) -> None:
    labels = story.MOMENT_LABELS
    i = labels.index(st.session_state.get("night_t", labels[0]))
    st.session_state.night_t = labels[max(0, min(len(labels) - 1, i + delta))]


def _start_autoplay() -> None:
    st.session_state.autoplay = True


def _ship_view(m: dict, p: dict) -> None:
    launched = story.boats_launched(m["minute"])
    date = "14 April 1912 · ship's time" if m["minute"] < 0 else "15 April 1912 · ship's time"
    marker = story.location(p) if m["minute"] < 125 else None
    st.html(g.as_img(g.ship_svg(label=m["label"], date=date, boats=len(launched), marker=marker, **m["ship"]),
                     f"Titanic at {m['label']}", radius=14))


def _story_view(m: dict, p: dict) -> None:
    launched = story.boats_launched(m["minute"])
    in_boats = sum(b[3] for b in launched)
    seats = sum(b[4] for b in launched)
    c1, c2 = st.columns([1.35, 1], gap="medium")
    with c1:
        st.html(f'<div class="event"><h3>{m["title"]}</h3><div>{m["event"]}</div></div>')
    with c2:
        st.html(f'<div class="you"><div class="tag">Where you are</div><div style="margin-top:.35rem">'
                f'{story.personal_line(m["key"], p)}</div></div>')
        s1, s2, s3 = st.columns(3)
        s1.metric("Boats away", f"{len(launched)}/20")
        s2.metric("In boats", f"≈{in_boats}")
        s3.metric("Empty seats", f"≈{seats - in_boats}" if launched else "-")


def stage_night() -> None:
    p = with_names(P())
    st.markdown('<div class="kicker">R.M.S. Titanic · North Atlantic</div>', unsafe_allow_html=True)
    st.header("The night of 14 April 1912")
    labels = story.MOMENT_LABELS

    if st.session_state.pop("autoplay", False):
        start = labels.index(st.session_state.get("night_t", labels[0]))
        if start == len(labels) - 1:
            start = 0
        holder = st.empty()
        for m in story.MOMENTS[start:]:
            with holder.container():
                _ship_view(m, p)
                st.caption("▶ Playing the night…")
                _story_view(m, p)
            time.sleep(4.0)
        holder.empty()
        st.session_state.night_t = labels[-1]

    ship_slot = st.container()  # filled below, once we know which moment the slider is on
    t = st.select_slider("Scrub through the night", options=labels, key="night_t")
    c = st.columns(4)
    c[0].button("◀ Earlier", on_click=_night_step, args=(-1,), width="stretch")
    c[1].button("Later ▶", on_click=_night_step, args=(1,), width="stretch")
    c[2].button("▶ Play it all", on_click=_start_autoplay, width="stretch")
    c[3].button("Skip to my fate ⏭", on_click=go, args=("fate",), width="stretch")
    m = story.MOMENTS[labels.index(t)]
    with ship_slot:
        _ship_view(m, p)
    _story_view(m, p)

    st.write("")
    if t == labels[-1]:
        st.button("Did you survive? Find out →", type="primary", on_click=go, args=("fate",))
    else:
        st.caption("Drag the slider or press **Later ▶** to move through the night.")


# ----------------------------------------------------------------------------- stage: fate

def verdict_for(prob: float) -> tuple[str, str]:
    if prob >= 0.7:
        return "You would very likely survive.", "🛟"
    if prob >= 0.5:
        return "You'd probably make it into a boat.", "🚣"
    if prob >= 0.3:
        return "It's a coin toss, and the coin is against you.", "🪙"
    return "You would very likely be lost.", "🌊"


def _profile_sig(p: dict) -> str:
    return json.dumps(features(p), sort_keys=True)


def _roll() -> None:
    p = with_names(P())
    prob = odds(P())
    rng = random.Random()
    survived = rng.random() < prob
    st.session_state.setdefault("rolls", []).append(story.live_the_night(p, survived, rng))


def lifelines(p: dict) -> list[tuple[str, dict]]:
    out: list[tuple[str, dict]] = []
    for c in (1, 2, 3):
        if c != p["pclass"]:
            out.append((f"Travel {story.CLASSES[c]['name'].lower()}", {**p, "pclass": c, "fare": FARES[c]["median"]}))
    out.append(("Be a woman" if p["sex"] == "male" else "Be a man", {**p, "sex": "female" if p["sex"] == "male" else "male"}))
    if p["age"] > 14:
        out.append(("Be 8 years old", {**p, "age": 8, "spouse": False, "children": 0}))
    else:
        out.append(("Be 30 years old", {**p, "age": 30}))
    if p["age"] < 60:
        out.append(("Be 65 years old", {**p, "age": 65}))
    if features(p)["SibSp"] + features(p)["Parch"] > 0:
        out.append(("Travel alone", {**p, "spouse": False, "siblings": 0, "parents": 0, "children": 0}))
    elif p["age"] >= 18:
        out.append(("Bring your spouse", {**p, "spouse": True}))
        out.append(("Bring spouse + 4 kids", {**p, "spouse": True, "children": 4}))
    for port in ("S", "C", "Q"):
        if port != p["embarked"]:
            out.append((f"Board at {story.PORTS[port]['name']}", {**p, "embarked": port}))
    fr = FARES[p["pclass"]]
    if p["fare"] < fr["high"]:
        out.append(("Pay a top-5% fare", {**p, "fare": fr["high"]}))
    return out


def tab_what_if(p: dict, prob: float) -> None:
    st.subheader("What would have changed your fate?")
    st.caption("Each bar changes one thing about you and asks the model again.")
    scen = lifelines(p)
    probs = predict([s for _, s in scen])
    df = pd.DataFrame({"Change": [n for n, _ in scen], "New odds": probs})
    df["Shift"] = df["New odds"] - prob
    df["Label"] = df["Shift"].map(lambda d: f"{d * 100:+.0f} pts")
    df["Helps"] = df["Shift"] >= 0
    df = df.sort_values("Shift", ascending=False)
    base = alt.Chart(df).encode(
        y=alt.Y("Change:N", sort=None, title=None, axis=alt.Axis(labelLimit=220, labelFontSize=13)),
        x=alt.X("Shift:Q", title="Change in survival odds", axis=alt.Axis(format="+%")),
        tooltip=[alt.Tooltip("Change:N"), alt.Tooltip("New odds:Q", format=".0%"), alt.Tooltip("Shift:Q", format="+.0%")],
    )
    bars = base.mark_bar(cornerRadiusEnd=4, size=18).encode(
        color=alt.Color("Helps:N", scale=alt.Scale(domain=[True, False], range=[g.TEAL, g.RED]), legend=None))
    labels = base.mark_text(align="left", dx=6, color="#d3ccbc").encode(text="Label:N").transform_filter("datum.Shift >= 0")
    labels_neg = base.mark_text(align="right", dx=-6, color="#d3ccbc").encode(text="Label:N").transform_filter("datum.Shift < 0")
    st.altair_chart((bars + labels + labels_neg).properties(height=34 * len(df) + 30), width="stretch")

    best = df.iloc[0]
    if best["Shift"] > 0.02:
        st.success(f"Your best lifeline: **{best['Change'].lower()}**, which takes you to **{best['New odds']:.0%}**.")

    st.divider()
    st.subheader("How your odds change with age")
    ages = list(range(0, 81))
    other = "female" if p["sex"] == "male" else "male"
    rows = [{**p, "age": a, "spouse": p["spouse"] and a >= 14, "children": p["children"] if a >= 14 else 0} for a in ages]
    rows_o = [{**r, "sex": other} for r in rows]
    pr = predict(rows + rows_o)
    curve = pd.DataFrame({
        "Age": ages * 2,
        "Survival odds": pr,
        "Who": [f"You ({p['sex']})"] * len(ages) + [f"Same, but {other}"] * len(ages),
    })
    who = [f"You ({p['sex']})", f"Same, but {other}"]
    line = alt.Chart(curve).mark_line(strokeWidth=3, interpolate="monotone").encode(
        x=alt.X("Age:Q", scale=alt.Scale(domain=[0, 80])),
        y=alt.Y("Survival odds:Q", axis=alt.Axis(format="%"), scale=alt.Scale(domain=[0, 1])),
        color=alt.Color("Who:N", scale=alt.Scale(domain=who, range=[g.GOLD, "#7f9cc0"]), legend=alt.Legend(orient="top", title=None)),
        strokeDash=alt.StrokeDash("Who:N", scale=alt.Scale(domain=who, range=[[1, 0], [6, 4]]), legend=None),
        tooltip=["Who:N", "Age:Q", alt.Tooltip("Survival odds:Q", format=".0%")],
    )
    you = alt.Chart(pd.DataFrame({"Age": [p["age"]], "Survival odds": [prob]})).mark_point(
        size=160, filled=True, color=g.GOLD, stroke="#1b1408", strokeWidth=2).encode(x="Age:Q", y="Survival odds:Q")
    st.altair_chart((line + you).properties(height=300), width="stretch")

    st.divider()
    sandbox(p, prob)


def _sandbox_class_changed() -> None:
    st.session_state.s_fare = float(FARES[st.session_state.s_pclass]["median"])


@st.fragment
def sandbox(p: dict, prob: float) -> None:
    st.subheader("Build an alternate you")
    st.caption("Change anything. The odds update as you go.")
    keys = ("s_pclass", "s_sex", "s_age", "s_fare", "s_embarked", "s_sibsp", "s_parch")
    if st.session_state.get("s_reset", True) or any(k not in st.session_state for k in keys):
        for f in ("pclass", "sex", "age", "fare", "embarked"):
            st.session_state["s_" + f] = p[f]
        st.session_state["s_sibsp"] = features(p)["SibSp"]
        st.session_state["s_parch"] = features(p)["Parch"]
        st.session_state.s_reset = False

    c1, c2, c3 = st.columns(3)
    with c1:
        st.radio("Class", [1, 2, 3], key="s_pclass", horizontal=True, format_func=lambda c: ["1st", "2nd", "3rd"][c - 1],
                 on_change=_sandbox_class_changed)
        st.radio("Sex", ["female", "male"], key="s_sex", horizontal=True)
    with c2:
        st.slider("Age", 0, 80, key="s_age")
        fr = FARES[st.session_state.s_pclass]
        lo, hi = (5.0 if st.session_state.s_pclass == 3 else float(fr["low"])), float(fr["max"])
        if not lo <= st.session_state.s_fare <= hi:
            st.session_state.s_fare = float(fr["median"])
        st.slider("Fare (£)", lo, hi, key="s_fare", step=0.25, format="£%.2f")
    with c3:
        st.radio("Port", ["S", "C", "Q"], key="s_embarked", horizontal=True,
                 format_func=lambda k: story.PORTS[k]["name"])
        a, b = st.columns(2)
        a.number_input("Spouse+siblings", 0, 8, key="s_sibsp")
        b.number_input("Parents+kids", 0, 6, key="s_parch")

    alt_p = {"pclass": st.session_state.s_pclass, "sex": st.session_state.s_sex, "age": st.session_state.s_age,
             "fare": st.session_state.s_fare, "embarked": st.session_state.s_embarked,
             "spouse": False, "siblings": st.session_state.s_sibsp, "parents": 0, "children": st.session_state.s_parch}
    q = odds(alt_p)
    m1, m2 = st.columns([1, 2.4], vertical_alignment="center")
    m1.metric("Alternate you", f"{q:.0%}", delta=f"{(q - prob) * 100:+.0f} pts vs. you",
              delta_color="normal" if abs(q - prob) >= 0.005 else "off")
    m2.progress(q, text=verdict_for(q)[0])
    if st.button("↺ Reset to the real me"):
        st.session_state.s_reset = True
        st.rerun(scope="fragment")


def _companions(row: pd.Series) -> str:
    bits = []
    if row["SibSp"]:
        bits.append(f"{row['SibSp']} sibling/spouse")
    if row["Parch"]:
        bits.append(f"{row['Parch']} parent/child")
    return ", ".join(bits) if bits else "alone"


def tab_lookalikes(p: dict) -> None:
    f = features(p)
    df = PAX.copy()
    age_gap = np.where(df["Age"].isna(), 0.6, (df["Age"] - f["Age"]).abs() / 10)
    df["dist"] = (
        3.0 * (df["Sex"] != f["Sex"])
        + 1.5 * (df["Pclass"] - f["Pclass"]).abs()
        + age_gap
        + 0.8 * (np.log1p(df["Fare"]) - math.log1p(f["Fare"])).abs()
        + 0.4 * (df["SibSp"] - f["SibSp"]).abs()
        + 0.4 * (df["Parch"] - f["Parch"]).abs()
        + 0.3 * (df["Embarked"] != f["Embarked"])
    )
    df = df.sort_values("dist")
    st.subheader("Meet your doppelgängers")
    st.caption("Real people who sailed on Titanic and look most like you on paper: same sex, a similar class, "
               "age, fare and family. This is what actually happened to them.")
    k = st.slider("How many lookalikes?", 6, 40, 6, step=1)
    top = df.head(k)
    saved = int(top["Survived"].sum())
    st.markdown(f"#### {saved} of your {k} closest lookalikes survived")
    cards = top.head(9)
    cols = st.columns(3)
    for i, (_, r) in enumerate(cards.iterrows()):
        with cols[i % 3].container(border=True):
            st.markdown(f"**{r['DisplayName']}**")
            age = "age unknown" if pd.isna(r["Age"]) else f"age {r['Age']:.0f}"
            st.caption(f"{age} · {['1st', '2nd', '3rd'][r['Pclass'] - 1]} class · £{r['Fare']:.2f} · "
                       f"{story.PORTS[r['Embarked']]['name']} · {_companions(r)}")
            st.markdown(":green[**✓ Survived**]" if r["Survived"] else ":red[**✗ Did not survive**]")
    if k > 9:
        with st.expander(f"All {k} lookalikes"):
            table = top[["DisplayName", "Age", "Pclass", "Fare", "Embarked", "SibSp", "Parch", "Survived"]].rename(
                columns={"DisplayName": "Name", "Pclass": "Class", "SibSp": "Sib/Sp", "Parch": "Par/Ch"})
            table["Survived"] = table["Survived"].map({1: "✓", 0: "✗"})
            st.dataframe(table, hide_index=True, width="stretch")


def tab_people_like_you(p: dict) -> None:
    st.subheader("How people like you actually fared")
    grp = PAX.groupby(["Pclass", "Sex"])["Survived"].agg(rate="mean", n="size").reset_index()
    grp["Class"] = grp["Pclass"].map({1: "1st class", 2: "2nd class", 3: "3rd class"})
    grp["You"] = (grp["Pclass"] == p["pclass"]) & (grp["Sex"] == p["sex"])
    mine = grp[grp["You"]].iloc[0]
    st.markdown(f"Of the **{int(mine['n'])}** {mine['Class']} {'women and girls' if p['sex'] == 'female' else 'men and boys'} "
                f"in this data, **{mine['rate']:.0%}** survived. Across everyone, it was **{BASE_RATE:.0%}**.")
    bars = alt.Chart(grp).mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(
        x=alt.X("Class:N", title=None, axis=alt.Axis(labelAngle=0, labelFontSize=13)),
        xOffset=alt.XOffset("Sex:N"),
        y=alt.Y("rate:Q", title="Survived", axis=alt.Axis(format="%"), scale=alt.Scale(domain=[0, 1])),
        color=alt.Color("Sex:N", scale=alt.Scale(domain=["female", "male"], range=[g.GOLD, "#7f9cc0"]),
                        legend=alt.Legend(orient="top", title=None)),
        opacity=alt.condition("datum.You", alt.value(1.0), alt.value(0.4)),
        tooltip=["Class:N", "Sex:N", alt.Tooltip("rate:Q", format=".0%", title="Survived"), alt.Tooltip("n:Q", title="Passengers")],
    )
    text = alt.Chart(grp).mark_text(dy=-8, color="#d3ccbc").encode(
        x="Class:N", xOffset="Sex:N", y="rate:Q", text=alt.Text("rate:Q", format=".0%"))
    st.altair_chart((bars + text).properties(height=320), width="stretch")
    st.caption("Your group is the bright bar.")

    sub = PAX[(PAX["Pclass"] == p["pclass"]) & (PAX["Sex"] == p["sex"]) & PAX["Age"].notna()].copy()
    bins = [0, 10, 15, 20, 30, 40, 50, 60, 81]
    names = ["0-9", "10-14", "15-19", "20-29", "30-39", "40-49", "50-59", "60+"]
    sub["Band"] = pd.cut(sub["Age"], bins=bins, labels=names, right=False)
    band = sub.groupby("Band", observed=False)["Survived"].agg(rate="mean", n="size").reset_index()
    band = band[band["n"] > 0]
    my_band = names[np.searchsorted(bins, p["age"], side="right") - 1]
    band["You"] = band["Band"].astype(str) == my_band
    st.markdown(f"**Within your group, by age** ({story.CLASSES[p['pclass']]['name'].lower()}, {p['sex']})")
    ch = alt.Chart(band).mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(
        x=alt.X("Band:N", sort=names, title="Age", axis=alt.Axis(labelAngle=0)),
        y=alt.Y("rate:Q", title="Survived", axis=alt.Axis(format="%"), scale=alt.Scale(domain=[0, 1])),
        color=alt.condition("datum.You", alt.value(g.GOLD), alt.value("#3d5470")),
        tooltip=[alt.Tooltip("Band:N", title="Age"), alt.Tooltip("rate:Q", format=".0%", title="Survived"),
                 alt.Tooltip("n:Q", title="Passengers")],
    )
    lbl = alt.Chart(band).mark_text(dy=-8, color="#d3ccbc").encode(
        x=alt.X("Band:N", sort=names), y="rate:Q", text=alt.Text("n:Q", format="d"))
    st.altair_chart((ch + lbl).properties(height=260), width="stretch")
    st.caption("Number above each bar = passengers in that age band. Small bands are noisy. Passengers with no recorded age are left out.")


def tab_model() -> None:
    st.subheader("Under the hood")
    cv = CARD["cv"]
    c = st.columns(4)
    c[0].metric("Accuracy", f"{cv['accuracy']:.1%}")
    c[1].metric("ROC AUC", f"{cv['roc_auc']:.3f}")
    c[2].metric("F1 (survived)", f"{cv['f1']:.3f}")
    c[3].metric("Base rate", f"{BASE_RATE:.1%}", help="Share of passengers in the training data who survived.")
    st.caption(f"{CARD['model']}. Scores are {CARD['cv_scheme']} cross-validation on {CARD['trained_on_rows']} passengers.")
    imp = pd.DataFrame({"Input": list(CARD["permutation_importance"].keys()),
                        "Importance": [max(0.0, v) for v in CARD["permutation_importance"].values()]})
    imp["Input"] = imp["Input"].map({"Pclass": "Ticket class", "Sex": "Sex", "Age": "Age", "SibSp": "Siblings/spouse",
                                     "Parch": "Parents/children", "Fare": "Fare", "Embarked": "Port"})
    st.markdown("**What the model pays attention to**: how much accuracy drops when each input is shuffled.")
    st.altair_chart(
        alt.Chart(imp).mark_bar(color=g.GOLD, cornerRadiusEnd=4, size=18).encode(
            y=alt.Y("Input:N", sort="-x", title=None, axis=alt.Axis(labelFontSize=13)),
            x=alt.X("Importance:Q", title="Accuracy lost when shuffled", axis=alt.Axis(format="%")),
            tooltip=["Input:N", alt.Tooltip("Importance:Q", format=".1%")],
        ).properties(height=260),
        width="stretch",
    )
    st.markdown(
        "- **Training data:** Kaggle's `train.csv`, 891 of the roughly 2,224 people aboard. Crew aren't in it.\n"
        "- **What it can't see:** which side of the ship you were on, how fast you got to the Boat Deck, "
        "luck, courage, or who you knew. The night was far messier than seven columns.\n"
        "- **Reproduce it:** `python models/train_model.py` retrains the model and rewrites `model_card.json`."
    )


def stage_fate() -> None:
    p = with_names(P())
    prob = odds(P())
    sig = _profile_sig(P())
    if st.session_state.get("rolls_sig") != sig:
        st.session_state.rolls = []
        st.session_state.rolls_sig = sig
        st.session_state.s_reset = True

    top = st.columns([3, 1, 1])
    top[0].markdown('<div class="kicker">15 April 1912 · Your fate</div>', unsafe_allow_html=True)
    top[1].button("✏️ Change my answers", on_click=go, args=("ticket",), width="stretch")
    top[2].button("↺ Start over", on_click=restart, width="stretch")

    verdict, icon = verdict_for(prob)
    left, right = st.columns([1, 1.25], gap="large")
    with left:
        st.html(g.as_img(g.gauge_svg(prob), f"Survival gauge at {prob:.0%}", max_width=340))
        st.markdown(f'<div class="bigpct" style="color:{g.odds_color(prob)}">{prob:.0%}</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="verdict" style="text-align:center">{icon} {verdict}</div>', unsafe_allow_html=True)
        ratio = prob / BASE_RATE
        who = f"{html.escape(p['short_name'])}, that's" if p["short_name"] else "That's"
        st.markdown(f'<p class="muted" style="text-align:center">{who} <b>{ratio:.1f}×</b> the odds of the '
                    f'average passenger ({BASE_RATE:.0%}).</p>', unsafe_allow_html=True)
    with right:
        n = int(round(prob * 100))
        st.markdown(f"#### 100 versions of you board the ship. **{n}** make it home.")
        st.html(g.as_img(g.crowd_svg(n), f"{n} of 100 figures survive"))
        st.caption("Gold = survived, grey = lost. Each figure is one run of the night at your odds.")

    st.divider()
    st.subheader("Live the night")
    st.caption("The model gives odds, not certainty. Roll the dice and see how one version of the night plays out for you.")
    st.button("🎲 Live the night once", type="primary", on_click=_roll)
    rolls = st.session_state.get("rolls", [])
    if rolls:
        last = rolls[-1]
        st.html(f'<div class="epilogue {"live" if last["survived"] else "lost"}">'
                f'<b>{"🛟 " if last["survived"] else "🕯️ "}{last["headline"]}</b><div style="margin-top:.35rem">{last["body"]}</div></div>')
        lived = sum(r["survived"] for r in rolls)
        chips = " ".join("🟡" if r["survived"] else "⚫" for r in rolls[-30:])
        st.caption(f"You've lived the night {len(rolls)} time{'s' if len(rolls) != 1 else ''} and survived "
                   f"{lived}. {chips}")

    st.divider()
    t1, t2, t3, t4 = st.tabs(["🔀 What if…", "👥 Your doppelgängers", "📊 People like you", "🧠 Under the hood"])
    with t1:
        tab_what_if(P(), prob)
    with t2:
        tab_lookalikes(P())
    with t3:
        tab_people_like_you(P())
    with t4:
        tab_model()

    st.divider()
    with st.expander("📣 Share your result"):
        st.code(f"I had a {prob:.0%} chance of surviving the Titanic 🚢 "
                f"({story.CLASSES[P()['pclass']]['name']}, age {P()['age']}). Would you make it? {LIVE_URL}",
                language=None)
    st.caption("Built with Streamlit and scikit-learn. A model is a summary of patterns, not a verdict on anyone: "
               "the real night turned on luck, place and the choices of a few officers as much as on who you were.")


# ----------------------------------------------------------------------------- router

STAGES = {
    "intro": stage_intro,
    "ticket": stage_ticket,
    "you": stage_you,
    "family": stage_family,
    "night": stage_night,
    "fate": stage_fate,
}
STAGES[st.session_state.stage]()
