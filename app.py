# app.py
import os
import streamlit as st
from chatbot import HiringAssistant
from utils import init_db, save_candidate, sanitize_email, sanitize_phone, fetch_all_candidates, save_review, fetch_all_reviews
from prompts import GREETING_TEXT

st.set_page_config(page_title="TalentScout - Hiring Assistant", layout="wide")

# Initialize DB
DB_PATH = "candidates.db"
init_db(DB_PATH)

# Create assistant
assistant = HiringAssistant(db_path=DB_PATH)

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "stage" not in st.session_state:
    st.session_state.stage = "greet"
if "candidate" not in st.session_state:
    st.session_state.candidate = {}

st.title("TalentScout - Hiring Assistant 🤖")

# Top navigation: Candidate / Admin
menu = st.sidebar.selectbox("Mode", ["Candidate", "Admin"])

if menu == "Candidate":
    st.write(GREETING_TEXT)

    def render_chat():
        for item in st.session_state.chat_history:
            if item["role"] == "assistant":
                st.markdown(f"**Assistant:** {item['text']}")
            else:
                st.markdown(f"**You:** {item['text']}")

    def end_conversation():
        st.session_state.stage = "done"
        st.session_state.chat_history.append({
            "role": "assistant",
            "text": (
                "Thank you for your time. We'll review your responses and get back to you with next steps."
            )
        })

    if st.session_state.stage in ["greet", "gather_info"]:
        st.header("Candidate Details")
        with st.form("candidate_form"):
            full_name = st.text_input("Full name", value=st.session_state.candidate.get("full_name", ""))
            email = st.text_input("Email", value=st.session_state.candidate.get("email", ""))
            phone = st.text_input("Phone number", value=st.session_state.candidate.get("phone", ""))
            years = st.number_input("Years of experience", min_value=0, max_value=50, value=st.session_state.candidate.get("years", 0))
            desired = st.text_input("Desired position(s) (comma-separated)", value=st.session_state.candidate.get("desired", ""))
            location = st.text_input("Current location", value=st.session_state.candidate.get("location", ""))
            tech_stack = st.text_area("Tech stack (comma-separated). Example: Python, Django, MySQL, AWS", value=st.session_state.candidate.get("tech_stack", ""))
            preferred_lang = st.selectbox("Preferred language for the interview (auto-translate)", ["English", "Tamil", "Hindi", "Spanish"], index=0)
            submitted = st.form_submit_button("Start screening")

        if submitted:
            email_clean = sanitize_email(email)
            phone_clean = sanitize_phone(phone)
            if not full_name.strip():
                st.error("Please enter your full name.")
            elif not email_clean:
                st.error("Please enter a valid email.")
            elif not phone_clean:
                st.error("Please enter a valid phone number (digits, + allowed).")
            elif not tech_stack.strip():
                st.error("Please declare at least one technology in Tech Stack.")
            else:
                candidate = {
                    "full_name": full_name.strip(),
                    "email": email_clean,
                    "phone": phone_clean,
                    "years": int(years),
                    "desired": desired.strip(),
                    "location": location.strip(),
                    "tech_stack": tech_stack.strip(),
                    "preferred_lang": preferred_lang
                }
                st.session_state.candidate = candidate
                save_candidate(DB_PATH, candidate)
                st.session_state.chat_history.append({
                    "role": "assistant",
                    "text": f"Thanks {full_name.strip()}. I will now ask technical questions based on your tech stack: {tech_stack.strip()}."
                })
                st.session_state.stage = "interview"

    if st.session_state.stage == "interview":
        render_chat()
        st.subheader("Technical Screening")
        st.markdown("The assistant will generate 3–5 technical questions per technology you declared. Answer each question in the input box below it.")
        if "generated_questions" not in st.session_state:
            techs = [t.strip() for t in st.session_state.candidate["tech_stack"].split(",") if t.strip()]
            questions = assistant.generate_questions_for_stack(techs, lang=st.session_state.candidate.get("preferred_lang", "English"))
            st.session_state.generated_questions = questions
            st.session_state.answers = {tech: [""] * len(qs) for tech, qs in questions.items()}

        for tech, qs in st.session_state.generated_questions.items():
            st.markdown(f"### {tech}")
            for idx, q in enumerate(qs):
                st.write(f"**Q{idx+1}.** {q}")
                ans = st.text_area(f"Answer for {tech} Q{idx+1}", value=st.session_state.answers[tech][idx], key=f"{tech}_{idx}")
                st.session_state.answers[tech][idx] = ans

        if st.button("Submit Answers and Finish"):
            assistant.save_responses(st.session_state.candidate["email"], st.session_state.answers, lang=st.session_state.candidate.get("preferred_lang", "English"))
            st.session_state.chat_history.append({
                "role": "assistant",
                "text": "Thanks for submitting your answers. We'll evaluate and contact you soon."
            })
            end_conversation()

    if st.session_state.stage == "done":
        st.success("Conversation completed.")
        for item in st.session_state.chat_history:
            if item["role"] == "assistant":
                st.markdown(f"**Assistant:** {item['text']}")
            else:
                st.markdown(f"**You:** {item['text']}")
        if st.button("Start Over"):
            for k in ["stage", "chat_history", "candidate", "generated_questions", "answers"]:
                if k in st.session_state:
                    del st.session_state[k]
            st.rerun()

    with st.expander("Debug / Session state"):
        st.json({
            "stage": st.session_state.get("stage"),
            "candidate": st.session_state.get("candidate"),
            "has_questions": "generated_questions" in st.session_state
        })

# ---------------- Admin panel ----------------
else:  # Admin
    st.header("Admin Panel — Candidate Reviews")
    candidates = fetch_all_candidates(DB_PATH)
    if not candidates:
        st.info("No candidates yet.")
    else:
        # Filters and search
        with st.sidebar.form("admin_filters"):
            search_email = st.text_input("Search by email")
            tech_filter = st.text_input("Filter by tech (substring)")
            status_filter = st.selectbox("Review status", ["Any", "Pass", "Hold", "Fail"])
            submit_filters = st.form_submit_button("Apply")
        # Show table
        cols = st.columns([2, 2, 1, 1, 1, 1])
        cols[0].markdown("**Name**")
        cols[1].markdown("**Email**")
        cols[2].markdown("**Years**")
        cols[3].markdown("**Tech Stack**")
        cols[4].markdown("**View**")
        cols[5].markdown("**Action**")

        for cand in candidates:
            if search_email and search_email.lower() not in cand['email'].lower():
                continue
            if tech_filter and tech_filter.lower() not in cand['tech_stack'].lower():
                continue
            # Optionally filter by review status
            reviews = fetch_all_reviews(DB_PATH, cand['email'])
            latest_status = reviews[0]['status'] if reviews else "Not reviewed"
            if status_filter != "Any" and latest_status != status_filter:
                continue

            c0, c1, c2, c3, c4, c5 = st.columns([2, 2, 1, 1, 1, 1])
            c0.write(cand['full_name'])
            c1.write(cand['email'])
            c2.write(cand['years'])
            c3.write(cand['tech_stack'][:40])
            if c4.button("View", key="view_" + cand['email']):
                # show responses if available
                responses = assistant.load_responses(cand['email'])
                st.subheader(f"Responses — {cand['full_name']} <{cand['email']}>")
                st.write("**Candidate Info**")
                st.json(cand)
                st.write("**Answers**")
                st.json(responses.get('responses', {}))
                # Sentiment summary
                sentiment_summary = assistant.evaluate_sentiment_for_responses(responses.get('responses', {}))
                st.write("**Sentiment summary**")
                st.json(sentiment_summary)
                # Review form
                with st.form("review_form"):
                    status = st.selectbox("Mark result", ["Pass", "Hold", "Fail"])
                    notes = st.text_area("Reviewer notes")
                    submit_rev = st.form_submit_button("Save Review")
                if submit_rev:
                    save_review(DB_PATH, cand['email'], status, notes)
                    st.success("Saved review")
            if c5.button("Export responses", key="export_" + cand['email']):
                responses = assistant.load_responses(cand['email'])
                # write CSV
                import csv
                safe = cand['email'].replace("@", "_at_").replace(".", "_")
                out_csv = f"export_{safe}.csv"
                rows = []
                for tech, answers in responses.get("responses", {}).items():
                    for i, a in enumerate(answers, start=1):
                        rows.append({"tech": tech, "q_no": i, "answer": a})
                if rows:
                    with open(out_csv, "w", newline='', encoding='utf-8') as f:
                        writer = csv.DictWriter(f, fieldnames=["tech", "q_no", "answer"])
                        writer.writeheader()
                        writer.writerows(rows)
                    st.success(f"Exported to {out_csv}")
                else:
                    st.info("No responses to export.")

    # Bulk export all reviews + responses
    if st.button("Export all reviews+responses to CSV"):
        import csv, glob, json
        out_all = "all_candidates_export.csv"
        fields = ["full_name","email","years","tech_stack","review_status","review_notes","answer_count"]
        rows_all = []
        for cand in candidates:
            reviews = fetch_all_reviews(DB_PATH, cand['email'])
            latest = reviews[0] if reviews else {"status":"Not reviewed","notes":""}
            responses = assistant.load_responses(cand['email'])
            answer_count = sum(len(v) for v in responses.get("responses", {}).values()) if responses else 0
            rows_all.append({
                "full_name": cand['full_name'],
                "email": cand['email'],
                "years": cand['years'],
                "tech_stack": cand['tech_stack'],
                "review_status": latest.get("status","Not reviewed"),
                "review_notes": latest.get("notes",""),
                "answer_count": answer_count
            })
        with open(out_all, "w", newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows_all)
        st.success(f"Exported all to {out_all}")
