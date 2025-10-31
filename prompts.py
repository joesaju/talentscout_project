# prompts.py
GREETING_TEXT = (
    "Hello! I'm the TalentScout Hiring Assistant. I will gather your basic details and then "
    "ask technical questions tailored to your declared tech stack."
)

def build_question_prompt(tech: str) -> str:
    prompt = (
        f"You are an interviewer producing 3 to 5 concise, medium-difficulty technical questions for assessing a candidate's knowledge of {tech}.\n"
        "Instructions:\n"
        "- Produce 3-5 distinct questions.\n"
        "- Each question should be short (one or two sentences) and clearly targeted.\n"
        "- Prefer practical or scenario-based questions where appropriate.\n"
        "- Output each question on a new line without numbering, bullets, or extra text.\n"
    )
    return prompt

FALLBACK_INSTRUCTIONS = (
    "If the LLM backend is unavailable, generate useful, practical questions using deterministic templates."
)
