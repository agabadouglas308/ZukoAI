from groq import Groq
from config import GROQ_API_KEY
import time

# Initialize Groq client
try:
    groq_client = Groq(api_key=GROQ_API_KEY)
except Exception as e:
    raise RuntimeError(f"Failed to initialize Groq client: {e}")

SUPPORTED_LANGUAGES = {
    "Swahili": "Swahili (East African)",
    "Luganda": "Luganda (Central Uganda)",
    "English": "English (Standard)",
    "Bilingual Swahili": "Mix of English and Swahili",
    "Bilingual Luganda": "Mix of English and Luganda"
}

def validate_language(language):
    return SUPPORTED_LANGUAGES.get(language, "English")

def generate_prompt(base, topic, language, tone):
    return f"""
    {base} about: {topic}

    Language: {language}
    Tone: {tone}

    If Luganda or Swahili:
    - Use authentic vocabulary
    - Keep it natural not robotic
    - Add relevant cultural context
    - Under 200 words

    If Bilingual:
    - Mix naturally like real East Africans speak
    - Code-switch naturally
    - Under 200 words

    No quotes around it.
    """

def ask_ai(prompt, retries=3):
    for attempt in range(retries):
        try:
            response = groq_client.chat.completions.create(
                model="openai/gpt-oss-120b",
                max_tokens=1024,
                timeout=30,
                messages=[
                    {
                        "role": "system",
                        "content": """You are Zuko writing
                        content for Douglas — a software
                        engineering student from kampala Uganda.
                        You write authentic East African content
                        in Swahili, Luganda or bilingual mixing.
                        Make content culturally relevant and
                        appropriate for Ugandan audience."""
                    },
                    {"role": "user", "content": prompt}
                ]
            )
            return response.choices[0].message.content
        except Exception as e:
            if attempt < retries - 1:
                time.sleep(5)
            else:
                return f"AI unavailable: {e}"

def write_content(topic, language, content_type="social_media", tone="casual"):
    lang_instruction = validate_language(language)

    content_types = {
        "social_media": "Write a social media post",
        "caption": "Write an Instagram caption",
        "message": "Write a casual message",
        "announcement": "Write an announcement",
        "motivational": "Write a motivational message",
        "tech_tip": "Write a tech tip"
    }

    base = content_types.get(content_type, "Write content")
    prompt = generate_prompt(base, topic, lang_instruction, tone)
    return ask_ai(prompt)

def translate_to_language(text, target_language):
    lang_instruction = validate_language(target_language)
    return ask_ai(f"""
    Translate this to {lang_instruction}:

    {text}

    Keep the meaning and tone.
    Make it sound natural not robotic.
    Provide translation only, no explanation.
    """)

def write_multilingual_post(topic):
    results = {}

    languages = ["English", "Swahili", "Luganda"]
    for lang in languages:
        content = write_content(topic, lang, "social_media", "casual")
        results[lang] = content
        time.sleep(1)

    return results

def get_common_phrases(language):
    lang_instruction = validate_language(language)
    return ask_ai(f"""
    Give Douglas 10 common tech and coding phrases
    in {lang_instruction} that he can use in content creation.

    Format:
    English → {lang_instruction}
    1. Hello → ...
    2. Follow me → ...
    3. Like this post → ...
    4. New project → ...
    5. Learning to code → ...
    6. Tech news → ...
    7. Software developer → ...
    8. Building apps → ...
    9. Uganda tech → ...
    10. Good morning → ...
    """)

