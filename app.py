import streamlit as st
from datetime import date
from hrbot.slotspec import INTENT_SLOTS, required_for
from hrbot.widgets import widget_for, accept
from hrbot.config import MAX_ASKS
try:
    from hrbot.decide import decide                  # your real classifier
except Exception:
    decide = None                                    # no model on this machine: pick the intent by hand

S = st.session_state
for k, v in {"intent": None, "slots": {}, "asks": 0}.items():
    S.setdefault(k, v)

def show(w, key):                                    # draw ONE widget and return what the user chose
    if w["type"] == "month_picker":
        names = {o["value"]: o["label"] for o in w["options"]}
        return st.multiselect(w["label"], list(names), format_func=names.get, key=key)
    if w["type"] == "date_picker":
        d = st.date_input(w["label"], value=None, min_value=date.fromisoformat(w["min"]), key=key)
        return d.isoformat() if d else None
    return st.radio(w["label"], w["options"], index=None, key=key)

st.title("HR bot: slot test")
text = st.text_input("Your message")
manual = st.selectbox("Intent (used only when there is no model)", list(INTENT_SLOTS)) if decide is None else None
if st.button("Send") and text:
    S.intent = (decide(text)[0] if decide else manual); S.slots, S.asks = {}, 0

if S.intent == "ambiguous":
    st.warning("Which one do you mean? Please tell me a little more.")
elif S.intent:
    st.info(f"Intent: {S.intent}")
    a, b = S.slots.get("from_date"), S.slots.get("to_date")
    if a and b and a > b:                            # an end date before the start date is not usable
        del S.slots["to_date"]
    missing = [n for n in required_for(S.intent, S.slots) if n not in S.slots]
    if not missing:
        st.success(f"READY: {S.intent} with {S.slots}")
    elif S.asks >= MAX_ASKS:
        st.error("I could not get the details I need. Please try again.")
    else:
        with st.form(f"form{S.asks}"):
            values = {n: show(widget_for(n, S.slots), f"{n}{S.asks}") for n in missing}
            if st.form_submit_button("Submit"):
                for n in missing:
                    v = accept(n, values[n])
                    if v is not None: S.slots[n] = v
                S.asks += 1
                st.rerun()
