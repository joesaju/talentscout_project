# chatbot.py
import os
import json
import time
from typing import List, Dict

try:
    import openai
except Exception:
    openai = None

try:
    from transformers import pipeline
except Exception:
    pipeline = None

try:
    from textblob import TextBlob
except Exception:
    TextBlob = None

try:
    from deep_translator import GoogleTranslator
except Exception:
    GoogleTranslator = None

from prompts import build_question_prompt, FALLBACK_INSTRUCTIONS

class HiringAssistant:
    def __init__(self, db_path="candidates.db"):
        self.db_path = db_path
        self.openai_key = os.environ.get("OPENAI_API_KEY")
        if openai and self.openai_key:
            openai.api_key = self.openai_key
            self.backend = "openai"
        else:
            hf_model = os.environ.get("HF_MODEL")
            if pipeline and hf_model:
                try:
                    self.generator = pipeline("text2text-generation", model=hf_model)
                    self.backend = "hf"
                except Exception:
                    self.generator = None
                    self.backend = "fallback"
            else:
                self.generator = None
                self.backend = "fallback"

        hf_sent = os.environ.get("HF_SENTIMENT_MODEL")
        if pipeline and hf_sent:
            try:
                self.sentiment_pipe = pipeline("sentiment-analysis", model=hf_sent)
            except Exception:
                self.sentiment_pipe = None
        else:
            self.sentiment_pipe = None

    def generate_questions_for_stack(self, techs: List[str], lang: str = "English") -> Dict[str, List[str]]:
        out = {}
        for tech in techs:
            prompt = build_question_prompt(tech)
            prompt_to_send = prompt
            if lang and lang.lower() != "english":
                prompt_to_send = self._translate_text(prompt, target_lang="english") or prompt
            qs_text = self._call_model_for_questions(prompt_to_send)
            if lang and lang.lower() != "english":
                qs_text = self._translate_text(qs_text, target_lang=lang.lower()) or qs_text
            if isinstance(qs_text, str):
                lines = [l.strip("-• \t") for l in qs_text.splitlines() if l.strip()]
                if len(lines) == 1:
                    import re
                    lines = re.split(r'(?<=\.)\s+', lines[0])
                    lines = [l.strip() for l in lines if l.strip()]
                lines = lines[:5]
            else:
                lines = list(qs_text)[:5]
            if len(lines) < 3:
                lines = self._fallback_generate(tech)
            out[tech] = lines
        return out

    def _call_model_for_questions(self, prompt: str) -> str:
        if self.backend == "openai" and openai:
            try:
                resp = openai.ChatCompletion.create(
                    model=os.environ.get("OPENAI_MODEL", "gpt-3.5-turbo"),
                    messages=[{"role": "system", "content": "You are a helpful assistant that produces concise technical interview questions."},
                              {"role": "user", "content": prompt}],
                    temperature=0.2,
                    max_tokens=400,
                )
                return resp.choices[0].message.content.strip()
            except Exception as e:
                print("OpenAI call failed:", e)
                return self._fallback_generate_text(prompt)
        elif self.backend == "hf" and self.generator:
            try:
                res = self.generator(prompt, max_length=256, num_return_sequences=1)
                return res[0]["generated_text"]
            except Exception as e:
                print("HF generator failed:", e)
                return self._fallback_generate_text(prompt)
        else:
            return self._fallback_generate_text(prompt)

    def _fallback_generate_text(self, prompt: str) -> str:
        tech = None
        if "for" in prompt:
            tech = prompt.split("for")[-1].split(".")[0].strip()
        if not tech:
            tech = prompt[:30]
        qs = self._fallback_generate(tech)
        return "\n".join(qs)

    def _fallback_generate(self, tech: str) -> List[str]:
        tech_low = tech.lower()
        qs = []
        if any(k in tech_low for k in ["python", "java", "c++", "c#", "javascript", "node", "go", "rust"]):
            qs = [
                f"Explain the main differences between synchronous and asynchronous programming in {tech}.",
                f"Describe a common performance pitfall in {tech} and how you would diagnose it.",
                f"Write or describe an example where you'd use data structures effectively in {tech}.",
                f"How do you manage dependencies and package versions in {tech} projects?",
                f"Describe best practices for testing code written in {tech}."
            ]
        elif any(k in tech_low for k in ["django", "flask", "spring", "rails", "express"]):
            qs = [
                f"Explain the request/response lifecycle in the {tech} framework.",
                f"How does routing work in {tech}? Provide an example.",
                f"How would you secure an application built with {tech} against common web vulnerabilities?",
                f"Describe how to structure a medium-sized project using {tech}.",
                f"How do you perform migrations and manage database schema changes in {tech}?"
            ]
        else:
            qs = [
                f"Explain a challenging bug you fixed using {tech}, including how you diagnosed it.",
                f"Describe testing strategies relevant for projects using {tech}.",
                f"How would you design a small system or component using {tech} to meet a non-functional requirement (e.g., latency, throughput)?",
                f"Describe security considerations when using {tech}.",
                f"List 3 best practices when working with {tech} in a team."
            ]
        return qs[:5]

    def save_responses(self, email: str, responses: Dict[str, List[str]], lang: str = "English"):
        safe_email = email.replace("@", "_at_").replace(".", "_")
        out_path = f"responses_{safe_email}.json"
        payload = {
            "email": email,
            "responses": responses,
            "lang": lang,
            "timestamp": int(time.time())
        }
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)

    def load_responses(self, email: str) -> Dict:
        safe_email = email.replace("@", "_at_").replace(".", "_")
        out_path = f"responses_{safe_email}.json"
        if not os.path.exists(out_path):
            return {}
        with open(out_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def _translate_text(self, text: str, target_lang: str = "english") -> str:
        if not text:
            return text
        if not GoogleTranslator:
            return text
        try:
            lang_map = {
                "english": "en",
                "tamil": "ta",
                "hindi": "hi",
                "spanish": "es"
            }
            code = lang_map.get(target_lang.lower(), target_lang)
            return GoogleTranslator(source="auto", target=code).translate(text)
        except Exception as e:
            print("Translation failed:", e)
            return text

    def evaluate_sentiment_for_responses(self, responses: Dict[str, List[str]]) -> Dict:
        all_text = []
        summary = {}
        for tech, ans_list in (responses or {}).items():
            tech_summary = []
            for a in ans_list:
                score = self._sentiment_score(a)
                tech_summary.append({"answer": a, "sentiment": score})
                all_text.append(a)
            summary[tech] = tech_summary
        overall = self._sentiment_score("\\n".join(all_text))
        return {"per_tech": summary, "overall": overall}

    def _sentiment_score(self, text: str) -> Dict:
        if not text:
            return {"polarity": 0.0, "subjectivity": 0.0, "label": "neutral"}
        if self.sentiment_pipe:
            try:
                res = self.sentiment_pipe(text[:512])[0]
                return {"label": res.get('label'), "score": float(res.get('score', 0.0))}
            except Exception as e:
                print("HF sentiment failed:", e)
        if TextBlob:
            try:
                tb = TextBlob(text)
                return {"polarity": tb.sentiment.polarity, "subjectivity": tb.sentiment.subjectivity, "label": "positive" if tb.sentiment.polarity>0.1 else ("negative" if tb.sentiment.polarity<-0.1 else "neutral")}
            except Exception as e:
                print("TextBlob sentiment failed:", e)
        return {"polarity": 0.0, "subjectivity": 0.0, "label": "neutral"}
