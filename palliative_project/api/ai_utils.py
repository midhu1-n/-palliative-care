import requests
import json
import os
from .models import AppSettings

# --- Helper Functions ---

def get_settings():
    try:
        return AppSettings.load()
    except:
        return None

def call_openai_chat(system_prompt, user_prompt, temperature=0.3):
    """Call OpenAI Chat Completions API"""
    settings = get_settings()
    api_key = settings.openai_api_key if settings else None
    
    if not api_key:
        # Fallback to env var or hardcoded for dev (optional, but good for safety)
        api_key = os.environ.get('OPENAI_API_KEY')

    if not api_key or 'YOUR_OPENAI_API_KEY' in api_key:
        return {"error": "OpenAI API Key missing in Settings"}

    url = "https://api.openai.com/v1/chat/completions"
    headers = {
        'Content-Type': 'application/json',
        'Authorization': f'Bearer {api_key}'
    }
    data = {
        "model": "gpt-3.5-turbo",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "temperature": temperature
    }
    
    try:
        response = requests.post(url, headers=headers, data=json.dumps(data))
        if response.status_code == 200:
            return response.json()['choices'][0]['message']['content'].strip()
        else:
            return {"error": response.json().get('error', {}).get('message', response.text)}
    except Exception as e:
        return {"error": str(e)}

def call_ollama_chat(system_prompt, user_prompt, temperature=0.3):
    """Call Local Ollama API"""
    settings = get_settings()
    api_url = settings.ollama_api_url if settings and settings.ollama_api_url else "http://127.0.0.1:11434"
    model = settings.ollama_model if settings and settings.ollama_model else "alibayram/medgemma:latest"

    url = f"{api_url.rstrip('/')}/api/generate"
    
    full_prompt = f"System: {system_prompt}\n\nUser: {user_prompt}"
    
    data = {
        "model": model,
        "prompt": full_prompt,
        "stream": False,
        "options": {
            "temperature": temperature
        }
    }
    
    try:
        print(f"DEBUG: Attempting Ollama model {model} at {url}")
        response = requests.post(url, json=data)
        if response.status_code == 200:
            return response.json().get('response', '').strip()
        else:
            return {"error": f"Ollama Error: {response.text}"}
    except Exception as e:
        return {"error": f"Ollama Connection Error: {str(e)}"}

# Prioritized List of Models
GEMINI_MODELS = [
    'gemini-2.5-flash',
    'gemini-2.5-flash-lite',
    'gemini-2.5-flash-tts', # Note: Might not support text-generation, but included as fallback
    'gemini-3-flash'
]

def call_gemini_chat(system_prompt, user_prompt, temperature=0.3, image_data=None):
    """Call Google Gemini API (REST) with Fallback"""
    settings = get_settings()
    api_key = settings.gemini_api_key if settings else None
    
    if not api_key:
         api_key = os.environ.get('GEMINI_API_KEY')

    if not api_key or 'YOUR_GEMINI_API_KEY' in api_key:
        return {"error": "Gemini API Key missing in Settings"}

    # Construct Request
    parts = []
    
    # Text Prompts (System + User)
    full_text = f"System: {system_prompt}\n\nRequest: {user_prompt}"
    parts.append({"text": full_text})
    
    # Image (if provided) - Should be base64 string
    if image_data:
        parts.append({
            "inline_data": {
                "mime_type": "image/jpeg", # Assuming JPEG for simplicity, can make dynamic
                "data": image_data
            }
        })

    data = {
        "contents": [{
            "parts": parts
        }],
        "generationConfig": {
            "temperature": temperature
        }
    }
    headers = {'Content-Type': 'application/json'}

    last_error = "No models available"

    for model in GEMINI_MODELS:
        print(f"DEBUG: Attempting Gemini Model: {model}")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"

        try:
            response = requests.post(url, headers=headers, data=json.dumps(data))
            
            if response.status_code == 200:
                result = response.json()
                try:
                    text = result['candidates'][0]['content']['parts'][0]['text'].strip()
                    print(f"DEBUG: Success with {model}")
                    return text
                except (KeyError, IndexError):
                    last_error = f"{model}: Unexpected response structure"
                    print(f"DEBUG: {last_error}")
            else:
                error_msg = response.json().get('error', {}).get('message', response.text)
                last_error = f"{model}: {error_msg}"
                print(f"DEBUG: Failed with {model} - {error_msg}")
                
        except Exception as e:
            last_error = f"{model}: {str(e)}"
            print(f"DEBUG: Exception with {model} - {str(e)}")
            
        # If we are here, the current model failed. Loop continues to next model.

    # If loop finishes without return, all failed
    return {"error": f"All Gemini models failed. Last Error: {last_error}"}

def summarize_image_with_ai(image_base64, image_type):
    """
    Summarize medical image using AI with simplified, structured output for Asha workers.
    """
    system_prompt = "You are a medical assistant. Analyze the image and provide a specific, structured summary. Do NOT use any introductory or concluding phrases (like 'Here is the summary'). Output ONLY the bullet points."
    
    if image_type == 'Prescription':
        user_prompt = """
        Analyze this prescription image. Provide a structured summary:
        
        - **Medicines**: List medicine names and dosages.
        - **Instructions**: Usage instructions.
        - **Doctor/Specialty**: Name or specialty if visible.
        
        Output valid markdown bullet points only.
        """
    elif image_type == 'Lab Report':
        user_prompt = """
        Analyze this lab report. Provide a structured summary:
        
        - **Abnormal Values**: List values outside normal range with severity.
        - **Main Observation**: Concise medical observation.
        - **Severity**: Low / Moderate / High.
        
        Output valid markdown bullet points only.
        """
    elif image_type == 'X-Ray' or image_type == 'Wound':
        user_prompt = f"""
        Analyze this {image_type}. Provide a structured summary:
        
        - **Main Cause**: Specific medical cause (e.g., Distal Tibia Fracture).
        - **Affected Part**: Precise body part.
        - **Severity**: Mild / Moderate / Severe.
        - **Key Observation**: Concise description of the visual finding.
        
        Output valid markdown bullet points only. Do not add any extra text.
        """
    else:
        user_prompt = f"""
        Analyze this medical image ({image_type}). Provide a structured summary:
        
        - **Key Finding**: Main visual finding.
        - **Severity**: Assessment of severity.
        - **Note**: Important details.
        
        Output valid markdown bullet points only.
        """
    
    settings = get_settings()
    provider = settings.ai_provider if settings else 'OPENAI'
    
    if provider == 'GEMINI':
        return call_gemini_chat(system_prompt, user_prompt, image_data=image_base64)
    elif provider == 'OLLAMA':
        return call_ollama_chat(system_prompt, f"[Image Analysis may not be fully supported by this local model] {user_prompt}")
    else:
        # Fallback explanation for OpenAI if not Vision-enabled in this context
        return call_openai_chat(system_prompt, f"[Image Analysis Not Supported for OpenAI yet] {user_prompt}")

def unwrap_ai_response(response):
    """Handle error dicts vs string response"""
    if isinstance(response, dict) and "error" in response:
        raise Exception(response["error"])
    return response

# --- Main Features ---

def correct_medical_text_with_ai(text):
    """
    Corrects medical text using the selected AI provider.
    """
    print(f"DEBUG: correct_medical_text_with_ai called. Input len: {len(text) if text else 0}")
    if not text: return ""
    
    settings = get_settings()
    provider = settings.ai_provider if settings else 'OPENAI'
    print(f"DEBUG: Active AI Provider: {provider}")

    system_prompt = """
    You are a medical clinical documentation assistant.

    Your task:
    - Convert informal or layman English into formal medical English.
    - Replace non-medical words with correct medical terminology.
    -You are given symptoms or diseases of patient in layman terms possibly malayalam
    - Do NOT add new symptoms.
    - Do NOT remove any information.
    - Do NOT make diagnoses unless clearly implied.
    - Keep it concise and clinically appropriate.

    Output only the corrected text, no preamble or quotes.
    """
    
    try:
        if provider == 'GEMINI':
            response = call_gemini_chat(system_prompt, text)
        elif provider == 'OLLAMA':
            response = call_ollama_chat(system_prompt, text)
        else:
            response = call_openai_chat(system_prompt, text)
            
        print(f"DEBUG: AI Response received: {str(response)[:50]}...")
        return unwrap_ai_response(response)
            
    except Exception as e:
        print(f"DEBUGGING ERROR: AI Correction Error ({provider}): {e}")
        return text # Fallback to original on error

def analyze_patient_condition(current_data, history_data, patient_profile):
    """
    Analyzes patient data to recommend a condition assessment.
    """
    print("DEBUG: analyze_patient_condition called.")
    settings = get_settings()
    provider = settings.ai_provider if settings else 'OPENAI'
    print(f"DEBUG: Active AI Provider: {provider}")

    system_prompt = "You are a helpful medical CLI assistant. Output valid JSON only."
    
    user_prompt = f"""
    You are a senior palliative care doctor. Analyze the following patient data and recommend a Condition Assessment (Stable, Moderate, or Severe).
    
    Patient Profile:
    - Age: {patient_profile.get('age')}
    - Disease: {patient_profile.get('disease')}
    - Existing Condition: {patient_profile.get('condition')}

    Patient History (Last 3 Visits):
    {history_data}

    Current Visit Input:
    - Symptoms: {current_data.get('symptoms')}
    - Notes: {current_data.get('notes')}
    - Service Performed: {current_data.get('service')}

    Task:
    1. Determine the clinical status: "Stable", "Moderate", or "Severe".
    2. Provide a short, one-sentence medical reasoning.
    
    Output JSON format:
    {{ "recommendation": "Status", "reason": "Reasoning..." }}
    """

    try:
        if provider == 'GEMINI':
            # Gemini acts better when explicit about JSON in prompt if not using structured output mode
            # We already asked for JSON in user_prompt.
            response = call_gemini_chat(system_prompt, user_prompt, temperature=0.2)
        elif provider == 'OLLAMA':
            response = call_ollama_chat(system_prompt, user_prompt, temperature=0.2)
        else:
            response = call_openai_chat(system_prompt, user_prompt, temperature=0.2)
            
        content = unwrap_ai_response(response)
        
        # Clean markdown
        if content.startswith("```json"):
            content = content[7:-3]
        elif content.startswith("```"):
            content = content[3:-3]
            
        return json.loads(content)

    except Exception as e:
        print(f"DEBUGGING ERROR: AI Analysis Error ({provider}): {e}")
        return {"recommendation": "Stable", "reason": f"AI Error ({provider}): {str(e)[:50]}..."}

def analyze_patient_images_and_medications(patient_profile, image_data, visit_history):
    """
    Analyzes patient images and visit history to provide trends and medication summary.
    """
    print("DEBUG: analyze_patient_images_and_medications called.")
    settings = get_settings()
    provider = settings.ai_provider if settings else 'OPENAI'
    
    system_prompt = "You are a helpful medical assistant. Output valid JSON only."
    
    # Construct the user prompt with all available data
    user_prompt = f"""
    You are a senior palliative care doctor. Analyze the following patient data to provide insights on:
    1. Condition Progression (Trends based on images/visit history)
    2. Current Medications (Extracted from prescriptions/visits)
    
    **Patient Profile:**
    - Age: {patient_profile.get('age')}
    - Disease: {patient_profile.get('disease')}
    
    **Medical Images Summary (Last 5):**
    {image_data if image_data else "No images available."}
    
    **Recent Visit History (Context for trends & meds):**
    {visit_history if visit_history else "No recent visits."}
    
    **Task:**
    1. **General Summary (For Overview Tab)**: Brief, high-level summary of the patient's current status and key vital trends.
    2. **Image Analysis (For Images Tab)**: Specific insights derived *only* from the medical images. Categorize if possible (e.g., "X-Rays show...", "Labs indicate...").
    3. **Trend Analysis**: How the condition is changing over time.
    4. **Medication List**: Consolidated list of current medications.
    
    **Output JSON format:**
    {{
        "general_summary": "Brief patient status summary...",
        "image_analysis": "Specific insights from images...",
        "trend_analysis": "Progression trend...",
        "medications": ["Med A", "Med B", ...]
    }}
    """
    
    try:
        if provider == 'GEMINI':
            response = call_gemini_chat(system_prompt, user_prompt, temperature=0.2)
        elif provider == 'OLLAMA':
            response = call_ollama_chat(system_prompt, user_prompt, temperature=0.2)
        else:
            response = call_openai_chat(system_prompt, user_prompt, temperature=0.2)
            
        content = unwrap_ai_response(response)
        
        # Clean markdown if present
        if content.strip().startswith("```json"):
            # Remove ```json and ```
            content = content.replace("```json", "", 1)
            if content.endswith("```"):
                content = content[:-3]
        elif content.strip().startswith("```"):
             content = content.replace("```", "", 1)
             if content.endswith("```"):
                content = content[:-3]
        
        content = content.strip()
        return json.loads(content)

    except Exception as e:
        print(f"DEBUGGING ERROR: AI Analysis Error ({provider}): {e}")
        return {
            "general_summary": f"Error: {str(e)}",
            "image_analysis": "Unavailable",
            "trend_analysis": "Unavailable",
            "medications": []
        }


