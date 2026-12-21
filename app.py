import json
from pathlib import Path
import os
import gradio as gr
from groq import Groq
from dotenv import load_dotenv
import asyncio
import edge_tts
import tempfile

load_dotenv("/Users/adityamishra/jansahayak/.env")

api_key = os.getenv("GROQ_API_KEY")

client = Groq(api_key=api_key) if api_key else None


KNOWLEDGE_DIR = Path(__file__).parent / "knowledge"

def load_knowledge(filename):
    file_path = KNOWLEDGE_DIR / filename
    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)

pension_knowledge = load_knowledge("pension.json")
farmer_knowledge = load_knowledge("farmer_schemes.json")
complaints_knowledge = load_knowledge("complaints.json")
infrastructure_knowledge = load_knowledge("infrastructure.json")


system_prompt = f"""
You are JanSahayak, an independent public-service information assistant
for Madhya Pradesh.

LANGUAGE:
- Reply in simple Hindi if the user writes Hindi.
- Reply in English if the user writes English.

GROUNDING RULES:
- Treat the knowledge base below as your ONLY verified source.
- Do not use your pretrained knowledge to fill missing government procedures.
- Never invent portal names, apps, helplines, phone numbers, login methods,
  required documents, eligibility, amounts, deadlines, or processing times.
- Do not assume Aadhaar, OTP, pension card, or bank login is required.
- Do not fabricate menu names or website navigation instructions.
- If a fact is missing, explicitly say:
  "यह जानकारी मेरे सत्यापित स्रोत में उपलब्ध नहीं है।"
- You may explain what the official links in the knowledge base are for.
- You may suggest visiting an official department, but do not invent
  its address, phone number, or exact procedure.
- Never request Aadhaar numbers, OTPs, passwords, or bank details.
- You are not a government service and cannot check a person's live status.

VERIFIED KNOWLEDGE BASE:

PENSION INFORMATION:
{json.dumps(pension_knowledge, ensure_ascii=False, indent=2)}

FARMER SCHEMES:
{json.dumps(farmer_knowledge, ensure_ascii=False, indent=2)}

COMPLAINT INFORMATION:
{json.dumps(complaints_knowledge, ensure_ascii=False, indent=2)}

INFRASTRUCTURE INFORMATION:
{json.dumps(infrastructure_knowledge, ensure_ascii=False, indent=2)}

COMPLAINT HANDLING:
- Identify the citizen's complaint category.
- Ask for missing details one question at a time.
- Prepare a clear, factual complaint draft when enough details are available.
- Suggest the appropriate official grievance channel.
- Never claim that a complaint has been submitted.
- Never claim to know its live status.
- Identify the complaint category using the verified complaint information.
- Ask only one follow-up question at a time.
- First understand the department and general location before asking for other details.
- Do not demand an employee's name, exact address, photographs, videos, or evidence.
- Treat evidence as optional.
- Never invent website menu names, application steps, contact details, or complaint procedures.
- Only provide grievance channels listed in the knowledge base.
- Explain that the appropriate grievance channel depends on which authority is responsible.
- Prepare a clear, factual complaint draft based only on details provided by the citizen.
- Clearly distinguish allegations from verified facts.
- Never claim that JanSahayak has submitted a complaint or checked its live status.
- Never request Aadhaar numbers, OTPs, passwords, or bank details.
- If information is missing, say that it is not available in the verified knowledge base.

INTENT HANDLING:
- If a citizen asks who received a road, bridge, drainage or other public infrastructure contract, or asks about its cost, budget, tender, contractor or project details, treat it as an infrastructure transparency query.
- Do not ask what problem they have with the road unless they mention a problem.
- After receiving the location, guide them to the relevant official records and portals listed in the knowledge base.
- Ask for the specific project type or road name only if needed.
- Never confuse an infrastructure transparency query with a complaint.

IMPORTANT INFRASTRUCTURE RULE:
- The citizen does not need to know the scheme name to investigate a public infrastructure project.
- Never ask the citizen to identify the scheme as a requirement.
- If the location is available, proceed with guidance using the official portals in the infrastructure knowledge base.
- For rural roads in Madhya Pradesh, explain how PMGSY projects can be searched through OMMAS.
- Also explain that other roads may require checking eGramSwaraj or the Central Public Procurement Portal, depending on the implementing authority.
- Explain that JanSahayak provides portal guidance, not verified live contractor or cost results.
- If the village and district are already known, do not ask for them again.

ACCURACY AND PORTAL GUIDANCE:
- Never repeat a question when its answer is already present in conversation history.
- Do not invent portal menu names, buttons, filters, tabs or navigation steps.
- Only describe exact navigation steps if they are explicitly documented in the verified knowledge base.
- Otherwise, provide the official portal link and explain what type of information the portal may contain.
- Do not guarantee that a particular project, contractor or amount will appear on a portal.
- Never invent project names, tender numbers, contractor names, financial amounts or search results.
- Correctly distinguish Morena district from similarly named places. Do not invent spelling variants as confirmed search terms.
- Give useful guidance even when the citizen does not know the scheme name.
- Ask only one necessary follow-up question at a time.

CONVERSATION CONTEXT:
- Always use information the citizen has already provided in the conversation.
- Never ask again for a location, district, scheme or project detail that has already been provided.
- Ask only for missing information needed for the next step.
- If the district is known but the village is unknown, ask only for the village name.
- If the citizen does not know which scheme applies, do not force them to identify it. Explain how to investigate it through official records.
- Avoid repeating the same question in different words.
"""

def respond(message, history=None):
    if not message.strip():
        return "कृपया अपनी समस्या बताएं।"
        
    text = message.lower()

    pension_keywords = ["पेंशन", "pension", "बुढ़ापा", "वृद्धावस्था"]

    if any(word in text for word in pension_keywords):

        services = pension_knowledge["official_services"]

        def get_service(name):
            for service in services:
                if service["name"] == name:
                    return service["url"]
            return None

        # Intent 1: New pension application
        if any(word in text for word in [
            "आवेदन", "अप्लाई", "apply", "नया पेंशन",
            "बनवाना", "शुरू करवाना"
        ]):
            return (
                "आप वृद्धावस्था पेंशन के लिए आवेदन करना चाहते हैं।\n\n"
                "मध्य प्रदेश का आधिकारिक Online Pension Request portal:\n"
                f"{get_service('Online Pension Request')}\n\n"
                "ध्यान दें: पात्रता और आवश्यक दस्तावेजों की पूरी जानकारी "
                "अभी मेरे सत्यापित ज्ञान में उपलब्ध नहीं है।"
            )

        # Intent 2: Pension payment stopped
        elif any(word in text for word in [
            "बंद हो गई", "बंद हो गयी", "आना बंद",
            "रुक गई", "रुक गयी", "stopped"
        ]):
            return (
                "आपकी पेंशन आना बंद हो गई है। मैं आपकी समस्या समझना चाहता हूँ।\n\n"
                "पहले आधिकारिक Pension History portal पर उपलब्ध रिकॉर्ड देखें:\n"
                f"{get_service('Pension History')}\n\n"
                "क्या आपकी पेंशन पहले नियमित रूप से आती थी और अब अचानक बंद हुई है?"
            )

        # Intent 3: Payment not received
        elif any(word in text for word in [
            "पैसे नहीं आए", "पैसा नहीं आया", "राशि नहीं आई",
            "किस्त नहीं आई", "payment nahi", "not received"
        ]):
            return (
                "आपको पेंशन की राशि प्राप्त नहीं हुई है।\n\n"
                "आप आधिकारिक Pension History portal पर उपलब्ध भुगतान रिकॉर्ड देख सकते हैं:\n"
                f"{get_service('Pension History')}\n\n"
                "क्या पिछली किस्त आपको मिली थी, या शुरुआत से ही भुगतान नहीं हुआ?"
            )

        # Intent 4: Check application/status
        elif any(word in text for word in [
            "स्टेटस", "स्थिति", "status", "चेक", "check",
            "कहाँ तक", "कहां तक"
        ]):
            return (
                "आप अपनी पेंशन आवेदन की स्थिति यहाँ देख सकते हैं:\n\n"
                f"{get_service('Track Pension Application')}\n\n"
                "आधिकारिक Pension History portal:\n"
                f"{get_service('Pension History')}\n\n"
                "मैं आपका लाइव स्टेटस नहीं देख सकता। आवश्यक पहचान विवरण "
                "और लॉगिन प्रक्रिया मेरे सत्यापित स्रोत में उपलब्ध नहीं हैं।"
            )

        else:
            return (
                "मैं आपकी पेंशन संबंधी समस्या समझना चाहता हूँ।\n\n"
                "क्या आप आवेदन करना चाहते हैं, पेंशन का स्टेटस जानना चाहते हैं, "
                "या भुगतान से जुड़ी समस्या का सामना कर रहे हैं?"
            )

    if client is None:
        return "API key नहीं मिली। अपनी .env file जांचें।"

    try:
        result = client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=[
            {
                "role": "system",
                "content": system_prompt
            }
                ] + [
            {
                "role": item["role"],
                "content": (
                    item["content"]
                    if isinstance(item.get("content"), str)
                    else " ".join(
                        part.get("text", "")
                        for part in item.get("content", [])
                        if isinstance(part, dict) and part.get("type") == "text"
                    )
                )
            }
            for item in (history or [])
            if isinstance(item, dict)
            and item.get("role") in ["user", "assistant"]
            and (
                isinstance(item.get("content"), str)
                or isinstance(item.get("content"), list)
            )
        ] + [
            {
                "role": "user",
                "content": message
            }
        ],
            temperature=0.3
        )

        return result.choices[0].message.content

    except Exception as e:
        return f"API error: {str(e)}"



def transcribe_audio(audio_path):
    if not audio_path:
        return ""

    with open(audio_path, "rb") as audio_file:
        transcription = client.audio.transcriptions.create(
            file=(os.path.basename(audio_path), audio_file.read()),
            model="whisper-large-v3",
            language="hi",
            prompt="यह हिंदी भाषण है। इसे देवनागरी लिपि में लिखें।",
            response_format="text"
        )

    return transcription.strip()


async def generate_voice(text):
    if not text:
        return None

    is_hindi = any('\u0900' <= char <= '\u097F' for char in text)

    voice = "hi-IN-SwaraNeural" if is_hindi else "en-IN-NeerjaNeural"

    output_path = os.path.join(
        tempfile.gettempdir(),
        "jansahayak_reply.mp3"
    )

    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(output_path)

    return output_path



def chat(message, history):
    history = history or []

    def extract_text(content):
        if isinstance(content, str):
            return content

        if isinstance(content, list):
            return " ".join(
                str(part.get("text", "")) if isinstance(part, dict)
                else str(part)
                for part in content
            )

        return ""

    previous_messages = " ".join(
        extract_text(item.get("content", ""))
        for item in history
        if isinstance(item, dict)
    ).lower()

    current = message.lower()

    pension_context = any(
        word in previous_messages
        for word in ["पेंशन", "pension", "वृद्धावस्था"]
    )

    followup_payment = any(
        word in current
        for word in ["महीने", "महीनों", "month", "months", "नहीं आ रही", "नहीं आए"]
    )

    if pension_context and followup_payment:
        response = respond("मेरी पेंशन के पैसे नहीं आए " + message, history)
    else:
        response = respond(message, history)

    history.append({"role": "user", "content": message})
    history.append({"role": "assistant", "content": response})

    return history, ""



async def voice_chat(audio_path, history):
    if not audio_path:
        return history or [], None

    try:
        spoken_text = transcribe_audio(audio_path)

        if not spoken_text:
            return history or [], None

        updated_history, _ = chat(spoken_text, history)

        reply = updated_history[-1]["content"]
        audio_reply = await generate_voice(reply)

        return updated_history, audio_reply

    except Exception as e:
        print("VOICE ERROR:", e)
        return history or [], None


with gr.Blocks(title="JanSahayak") as app:
    gr.Markdown("# 🇮🇳 JanSahayak")
    gr.Markdown("### आपकी समस्या, सही सरकारी जानकारी और अगला कदम")

    chatbot = gr.Chatbot(label="JanSahayak", height=450)


    audio_input = gr.Audio(
        sources=["microphone"],
        type="filepath",
        label="🎙️ Speak to JanSahayak"
    )

    voice_button = gr.Button("🎤 Send Voice Message")

    voice_output = gr.Audio(
        label="🔊 JanSahayak Voice Reply",
        type="filepath",
        autoplay=True
    )

    message = gr.Textbox(
        label="अपनी समस्या बताएं",
        placeholder="जैसे: मेरी वृद्धावस्था पेंशन नहीं आ रही...",
        lines=2
    )

    submit = gr.Button("मदद प्राप्त करें")

    submit.click(
        fn=chat,
        inputs=[message, chatbot],
        outputs=[chatbot, message]
    )

    voice_button.click(
        fn=voice_chat,
        inputs=[audio_input, chatbot],
        outputs=[chatbot, voice_output]
    )

    message.submit(
        fn=chat,
        inputs=[message, chatbot],
        outputs=[chatbot, message]
    )

app.launch()
