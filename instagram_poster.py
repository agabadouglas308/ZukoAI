from instagrapi import Client
from groq import Groq
from pathlib import Path

from config import GROQ_API_KEY
groq_client = Groq(api_key=GROQ_API_KEY)

instagram = Client()
# Ensure the session is reused to avoid re-authentication
try:
    instagram.load_settings("instagram_session.json")
    instagram.login("turtle.5426606", "turtle.1234@")
    print("Session loaded successfully.")
except Exception as error:
    print(f"Failed to load session: {error}")
    try:
        instagram.login("turtle.5426606", "turtle.1234@")
        instagram.dump_settings("instagram_session.json")
        print("Logged in and session saved.")
    except Exception as login_error:
        print(f"Login failed: {login_error}")
        print("Please verify your account manually and try again.")

def ask_ai(prompt):
    response = groq_client.chat.completions.create(
        model="openai/gpt-oss-120b",
        max_tokens=1024,
        messages=[
            {"role": "user", "content": prompt}
        ]
    )
    return response.choices[0].message.content

def post_to_instagram(image_path, topic, mood):
    print(f"Asking AI to write a caption about:{topic}")

    caption = ask_ai(f"""Write an instagram caption about: {topic} Mood: {mood}
                     Rules: 
                     -Make it personal and authentic sounding like a human wrote it.
                     -keep it under 50 and 150 words.
                     -Include relevant hashtags at the end of the caption.
                     -do not add captions around the captions
                     -do not add any explanation before the caption
                     -Write it as a young ugandan person is posting""")
    print("---------------------")
    print("AI wrote this caption:")
    print(caption)
    print("---------------------")

    image = Path(image_path)
    if not image.exists():
        print(f"Error: Could not find image at {image_path}")
        print("Make sure your photo is in the same folder as this file.")
        return
    try:
        instagram.photo_upload(
            image,
            caption=caption
        )
        print("posted to instagram successfully, sir!")
    except Exception as error:
        print(f"posting failed:{error}")


# Example usage:
if __name__ == "__main__":
    post_to_instagram(
        image_path="download (20).jpg",
        topic="a movie worth watching",
        mood="happy and relaxed"
    )

