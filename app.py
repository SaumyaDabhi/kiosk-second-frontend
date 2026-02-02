import streamlit as st
import requests
from typing import List, Dict, Any

# ----------------- CONFIG -----------------

BACKEND_URL = "http://127.0.0.1:5001"  # FastAPI base URL
DEFAULT_K = 5  # how many conditions to ask backend for

# Symptom library (you can expand/tune this later)
SYMPTOM_GROUPS: Dict[str, List[str]] = {
    "General": [
        "Fever",
        "Chills",
        "Fatigue / tiredness",
        "Unintentional weight loss",
        "Night sweats",
        "Loss of appetite",
    ],
    "Head & Neurologic": [
        "Headache",
        "Dizziness / feeling faint",
        "Trouble concentrating",
        "Confusion",
        "Weakness on one side of the body",
        "Blurred or double vision",
        "Difficulty speaking or slurred speech",
      ],
    "Chest & Breathing": [
        "Chest pain or pressure",
        "Shortness of breath",
        "Rapid breathing",
        "Persistent cough",
        "Coughing up blood",
        "Wheezing",
      ],
    "Heart & Circulation": [
        "Rapid heartbeat / palpitations",
        "Swelling of legs or ankles",
        "Sudden leg pain or swelling",
      ],
    "Abdomen & Digestive": [
        "Stomach / abdominal pain",
        "Nausea",
        "Vomiting",
        "Diarrhea",
        "Constipation",
        "Blood in stool",
      ],
    "Urinary": [
        "Burning with urination",
        "Urinating very often",
        "Blood in urine",
        "Lower back or side (flank) pain",
      ],
    "Skin & Wounds": [
        "New rash",
        "Redness or warmth of skin",
        "Open wound",
        "Wound with pus or bad smell",
      ],
    "Other": [
        "Recent fall or injury",
        "Chest injury",
        "Recent surgery",
    ],
}

DURATION_OPTIONS = ["Less than 24 hours", "1–3 days", "4–7 days", "More than a week"]
AGE_GROUPS = ["Child", "Teenager", "Adult", "Older adult"]


# ----------------- BACKEND HELPERS -----------------


def call_backend_retrieve(query: str, k: int = DEFAULT_K) -> Dict[str, Any]:
    """Call /api/retrieve on the backend."""
    payload = {"query": query, "k": k}
    resp = requests.post(
        f"{BACKEND_URL}/api/retrieve", json=payload, timeout=90
    )
    resp.raise_for_status()
    return resp.json()


def call_backend_triage(query: str, conditions: List[str]) -> Dict[str, Any]:
    """Call /api/triage on the backend."""
    payload = {"query": query, "conditions": conditions}
    resp = requests.post(
        f"{BACKEND_URL}/api/triage", json=payload, timeout=120
    )
    resp.raise_for_status()
    return resp.json()


# ----------------- UI HELPERS -----------------


def build_query_text(
    symptoms: List[str],
    duration: str | None,
    age_group: str | None,
    extra_text: str | None,
) -> str:
    """Turn selected symptoms + metadata into a text query."""
    parts = []

    if age_group:
        parts.append(f"I am a {age_group.lower()}.")

    if symptoms:
        # Turn ["Chest pain", "Shortness of breath", "Dizziness"] into a sentence
        if len(symptoms) == 1:
            sym_str = symptoms[0]
        elif len(symptoms) == 2:
            sym_str = " and ".join(symptoms)
        else:
            sym_str = ", ".join(symptoms[:-1]) + f", and {symptoms[-1]}"
        parts.append(f"I am experiencing {sym_str.lower()}.")

    if duration:
        parts.append(f"This has been going on for {duration.lower()}.")

    if extra_text:
        parts.append(extra_text.strip())

    # Fallback if somehow everything is empty
    if not parts:
        return "I am not feeling well but I am not sure how to describe my symptoms."

    return " ".join(parts)


def render_triage_result(triage: Dict[str, Any]) -> None:
    """Render ONLY what the patient needs: urgency + next steps + warning signs."""
    triage_level = triage.get("triage_level", "unknown")
    primary_condition = triage.get("primary_condition", "Not clear")
    level_explanation = triage.get("level_explanation", "").strip()

    # Map triage level to color + message
    # triage_level_clean = triage_level.replace("_", " ").title()
    #
    # if triage_level == "emergency":
    #     color = "#ffcccc"
    #     msg = (
    #         "Your symptoms may be serious. You should seek emergency medical care "
    #         "right away (for example, call 911 or your local emergency number)."
    #     )
    # elif triage_level == "semi_emergency":
    #     color = "#ffe9b3"
    #     msg = (
    #         "Your symptoms may need prompt medical attention. You should contact a "
    #         "doctor or urgent care as soon as possible (today or within 24 hours)."
    #     )
    # elif triage_level == "self_care":
    #     color = "#d8f5d0"
    #     msg = (
    #         "Your symptoms may be manageable at home with self-care, but monitor "
    #         "your condition and seek help if things get worse."
    #     )
    # else:
    #     color = "#e0e0e0"
    #     msg = (
    #         "The system could not clearly determine the urgency. If you are worried "
    #         "about your symptoms, contact a health professional."
    #     )
    #
    # # --- Urgency banner (big, simple) ---
    # st.markdown(
    #     f"""
    #     <div style="background-color:{color}; padding:1rem; border-radius:0.75rem; margin-bottom:1rem;">
    #         <h3 style="margin:0;">Recommended urgency: {triage_level_clean}</h3>
    #         <p style="margin:0.5rem 0 0 0;">{msg}</p>
    #     </div>
    #     """,
    #     unsafe_allow_html=True,
    # )

    LEVEL_UI = {
        "self_treatment": {
            "title": "Self-treatment",
            "color": "#d8f5d0",
            "msg": "Your symptoms seem mild. You can try simple care at home for now. If you get worse, get medical help.",
        },
        "wait_to_be_seen": {
            "title": "Wait to be seen",
            "color": "#fff3cd",
            "msg": "You may not need urgent care right now. Watch your symptoms. If they get worse, seek medical help.",
        },
        "go_to_clinic_next_open_day": {
            "title": "Go to the clinic on the next open day",
            "color": "#ffe9b3",
            "msg": "You should see a clinic soon, but you do not need the ER right now. Go when a clinic is open.",
        },
        "go_to_er": {
            "title": "Go to the ER",
            "color": "#ffcccc",
            "msg": "This could be serious. Go to the ER now or call 911. Do not wait.",
        },
        "unknown": {
            "title": "Not sure",
            "color": "#e0e0e0",
            "msg": "We could not clearly decide what to do. If you feel very sick or worried, get medical help.",
        }
    }

    ui = LEVEL_UI.get(triage_level, LEVEL_UI["unknown"])

    # --- Action banner (big, simple) ---
    st.markdown(
        f"""
            <div style="background-color:{ui['color']}; padding:1rem; border-radius:0.75rem; margin-bottom:1rem;">
                <h3 style="margin:0;">Recommended action: {ui['title']}</h3>
                <p style="margin:0.5rem 0 0 0;">{ui['msg']}</p>
            </div>
            """,
        unsafe_allow_html=True,
    )

    # ---- Optional: short sentence about conditions, but not detailed ranking ----
    st.subheader("You might have this")
    # st.write(
    #     "Based on your symptoms, the system considered some possible conditions. "
    #     "This is not a diagnosis, but it helps guide the urgency recommendation."
    # )
    # Show only top 1–2 condition names, no scores, no bands
    ranking = triage.get("ranking", [])
    top_names = [item.get("condition", "Unknown") for item in ranking[:1]]
    if top_names:
        st.markdown("- " + "\n- ".join(top_names))

    # ---- Main thing: Next steps (plan) ----
    follow_up = triage.get("follow_up_actions", [])
    if follow_up:
        st.subheader("What you should do next")
        for step in follow_up:
            st.markdown(f"- {step}")

    # ---- Warning signs to watch out for ----
    watch_outs = triage.get("watch_outs", [])
    if watch_outs:
        st.subheader("Warning signs – seek help immediately if you notice:")
        for w in watch_outs:
            st.markdown(f"- {w}")

    # Optional tiny confidence note at the bottom
    # confidence = triage.get("confidence")
    # if confidence:
    #     st.caption(f"System confidence: {confidence}. This is a computer tool and may be wrong.")

# ----------------- MAIN STREAMLIT APP -----------------


def main():
    st.set_page_config(
        page_title="Triage Kiosk",
        page_icon="🩺",
        layout="centered",
    )

    st.title("🩺 Symptom Checker")
    st.write(
        "This tool uses AI to help you understand how urgent your symptoms might be. "
        "It does **not** provide a diagnosis and does not replace a medical professional."
    )
    st.warning(
        "If you have severe chest pain, trouble breathing, are about to faint, "
        "or feel your life is in danger, stop using this tool and call 911 (or your "
        "local emergency number) immediately."
    )

    st.markdown("---")

    # --- Step 1: Gather info & symptoms ---
    st.header("1. Tell us about your symptoms")

    with st.form("symptom_form"):
        # Age group & duration
        col1, col2 = st.columns(2)
        with col1:
            age_group = st.selectbox(
                "Your age group (optional)", ["Prefer not to say"] + AGE_GROUPS
            )
            if age_group == "Prefer not to say":
                age_group = None
        with col2:
            duration = st.selectbox(
                "How long have you had these symptoms? (optional)",
                ["Prefer not to say"] + DURATION_OPTIONS,
            )
            if duration == "Prefer not to say":
                duration = None

        st.write("Select all the symptoms that apply:")

        selected_symptoms: List[str] = []
        # Render symptoms in groups
        for group_name, symptoms in SYMPTOM_GROUPS.items():
            with st.expander(group_name, expanded=(group_name == "General")):
                cols = st.columns(2)
                for i, symptom in enumerate(symptoms):
                    with cols[i % 2]:
                        if st.checkbox(symptom, key=f"{group_name}-{symptom}"):
                            selected_symptoms.append(symptom)

        extra_text = st.text_area(
            "Anything else you'd like to add? (optional)",
            placeholder="For example, other symptoms, medical history, medications...",
        )

        submitted = st.form_submit_button("Check my symptoms")

    if submitted:
        if not selected_symptoms and not extra_text:
            st.error(
                "Please select at least one symptom or describe your situation in the text box."
            )
            return

        # Build the query string
        query_text = build_query_text(
            symptoms=selected_symptoms,
            duration=duration,
            age_group=age_group,
            extra_text=extra_text,
        )

        # st.markdown("### 2. How the system understands your situation")
        # st.info(query_text)

        # --- Call backend: retrieve + triage ---
        with st.spinner("Analyzing your symptoms..."):
            try:
                retrieve_json = call_backend_retrieve(query_text, k=DEFAULT_K)
            except Exception as e:
                st.error(
                    f"Could not reach the triage engine (retrieve step). "
                    f"Please try again or tell the staff.\n\nDetails: {e}"
                )
                return

            conditions = retrieve_json.get("conditions", [])
            preview = retrieve_json.get("diagnostic", {}).get("preview", [])

            if not conditions:
                st.error(
                    "The system could not match your symptoms to known conditions. "
                    "If you are worried, please contact a medical professional."
                )
                return

            # st.markdown("### 3. Possible related conditions (from medical knowledge)")
            # for item in preview:
            #     cond = item.get("condition", "Unknown condition")
            #     score = item.get("condition_score", 0.0)
            #     st.markdown(f"- **{cond}** (relevance score: {score:.3f})")

            st.markdown("---")
            st.header("Recommendation")

            try:
                triage_json = call_backend_triage(query_text, conditions)
            except Exception as e:
                st.error(
                    f"Could not reach the triage engine (triage step). "
                    f"Please try again or tell the staff.\n\nDetails: {e}"
                )
                return

        # Render triage results nicely
        render_triage_result(triage_json)

        st.markdown("---")
        st.caption(
            "This is a research prototype. It may be inaccurate or incomplete and must not be "
            "used as a substitute for professional medical advice, diagnosis, or treatment."
        )


if __name__ == "__main__":
    main()
