import os
import json
import requests
import frappe


API_URL = "https://api.openai.com/v1/chat/completions"

MODEL = "gpt-6-luna"


def generate_response(system_prompt, user_prompt):

    api_key = os.environ.get("OPENAI_API_KEY")

    if not api_key:
        frappe.throw("OpenAI API key is not configured.")

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": MODEL,
        "messages": [
            {
                "role": "system",
                "content": system_prompt
            },
            {
                "role": "user",
                "content": user_prompt
            }
        ],
        "response_format": {
            "type": "json_object"
        },
        "reasoning_effort": "none",
        "max_completion_tokens": 2000,
        "store": False
    }

    try:

        response = requests.post(
            API_URL,
            headers=headers,
            json=payload,
            timeout=(5, 45)
        )

    except requests.Timeout:

        frappe.throw("AI request timed out.")

    except requests.RequestException:

        frappe.throw("Unable to connect to OpenAI.")

    if response.status_code == 401:

        frappe.throw("OpenAI API authentication failed.")

    if response.status_code == 429:

        frappe.throw(
            "OpenAI rate limit or API quota exceeded."
        )

    if not response.ok:

        frappe.throw(
            f"OpenAI API error: {response.status_code}"
        )

    try:

        result = response.json()

        choice = result["choices"][0]

        if choice.get("finish_reason") != "stop":
            frappe.throw("AI response was incomplete.")

        message = choice["message"]

        if message.get("refusal"):
            frappe.throw("AI could not process the request.")

        content = message["content"]

        data = json.loads(content)

    except (ValueError, KeyError, IndexError, TypeError):

        frappe.throw("Invalid response received from AI.")

    if not isinstance(data, dict):

        frappe.throw("Unexpected AI response format.")

    return data
