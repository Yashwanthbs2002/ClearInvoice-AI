"""Ask each Gemini model one small question and show the real error.

Run: python -m app.check_gemini
"""

from google import genai
from langchain_google_genai import ChatGoogleGenerativeAI

from app.answers import Draft, LlmSettings, model_names

PROMPT = "The guide says: upload the packing list as a PDF. How should it be uploaded? Use source 1."


def explain(error, key):
    """Error type, code and message in one line. The key is removed if it is ever inside."""
    while error.__cause__ is not None:  # the first cause is Google's own error
        error = error.__cause__
    code = getattr(error, "code", None) or "no code"
    message = getattr(error, "message", None) or str(error)
    return f"{type(error).__name__}, {code}: {message}".replace(key, "[key hidden]").replace("\n", " ")[:300]


def check(name, key):
    model = ChatGoogleGenerativeAI(model=name, api_key=key, timeout=30, max_retries=1)
    try:
        draft = model.with_structured_output(Draft).invoke(PROMPT)
    except Exception as error:  # the error is what we want to see
        return False, explain(error, key)
    return draft is not None, "answered" if draft is not None else "answered, but not in our form"


def main():
    settings = LlmSettings()
    key = settings.gemini_api_key.get_secret_value()
    names = model_names(settings)
    client = genai.Client(api_key=key)
    try:
        offered = [model.name.removeprefix("models/") for model in client.models.list()]
        print("Flash models for this key:", ", ".join(n for n in offered if "flash" in n))
    except Exception as error:
        print("Model list failed:", explain(error, key))

    working = []
    for name in names:
        good, text = check(name, key)
        print(f"{name}: {'OK' if good else 'FAILED'}, {text}")
        if good:
            working.append(name)
    print(f"GEMINI CHECK FINISHED: {len(working)} of {len(names)} models work")


if __name__ == "__main__":
    main()
