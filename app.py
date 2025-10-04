import streamlit as st
from groq import Groq
import openai
from audio_recorder_streamlit import audio_recorder
import tempfile
import os

# Page config
st.set_page_config(page_title="MedScribe AI", page_icon="🏥", layout="wide")

# Initialize clients
groq_client = Groq(api_key=os.getenv("GROQ_API_KEY", ""))

# OpenRouter configuration for Claude
openai.api_key = os.getenv("OPENAI_API_KEY", "")
openai.api_base = "https://openrouter.ai/api/v1"

# Medical documentation prompt
MEDICAL_PROMPT = """You are an expert medical documentation assistant. Based on the following doctor-patient conversation, generate comprehensive medical documentation.

Conversation:
{transcript}

Please provide:

1. **SOAP NOTES**
   - Subjective: Patient's complaints and history
   - Objective: Observable findings and vital signs
   - Assessment: Diagnosis and clinical impression
   - Plan: Treatment plan and follow-up

2. **ICD-10 CODES**
   - List relevant diagnosis codes with descriptions

3. **PRESCRIPTION**
   - Medications with dosage, frequency, and duration
   - Format as a proper prescription

4. **INSURANCE CLAIM SUMMARY**
   - Brief summary suitable for Indian health insurance claims
   - Include diagnosis, treatment provided, and estimated costs

Format the output clearly with headers and proper medical terminology."""

def transcribe_audio(audio_bytes):
    """Transcribe audio using Groq Whisper"""
    try:
        # Save audio to temp file
        with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as temp_audio:
            temp_audio.write(audio_bytes)
            temp_audio_path = temp_audio.name
        
        # Transcribe with Groq Whisper
        with open(temp_audio_path, "rb") as audio_file:
            transcription = groq_client.audio.transcriptions.create(
                file=audio_file,
                model="whisper-large-v3",
                response_format="text"
            )
        
        # Cleanup
        os.unlink(temp_audio_path)
        
        return transcription
    except Exception as e:
        return f"Error transcribing audio: {str(e)}"

def generate_documentation(transcript):
    """Generate medical documentation using Claude via OpenRouter"""
    try:
        response = openai.ChatCompletion.create(
            model="anthropic/claude-sonnet-4.5",
            messages=[
                {"role": "user", "content": MEDICAL_PROMPT.format(transcript=transcript)}
            ],
            temperature=0.3,
            max_tokens=4000
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"Error generating documentation: {str(e)}"

# UI
st.title("🏥 MedScribe AI")
st.subheader("AI-Powered Healthcare Documentation Assistant")
st.markdown("---")

# Tabs for different input methods
tab1, tab2, tab3 = st.tabs(["🎤 Record Audio", "📁 Upload Audio", "⌨️ Type Transcript"])

with tab1:
    st.write("**Record a doctor-patient conversation:**")
    audio_bytes = audio_recorder(pause_threshold=3.0, sample_rate=16000)
    
    if audio_bytes:
        st.audio(audio_bytes, format="audio/wav")
        
        if st.button("Generate Documentation from Recording", type="primary"):
            with st.spinner("Transcribing audio..."):
                transcript = transcribe_audio(audio_bytes)
                
            if "Error" not in transcript:
                st.success("✅ Transcription complete!")
                
                with st.expander("📝 View Transcript", expanded=False):
                    st.write(transcript)
                
                with st.spinner("Generating medical documentation..."):
                    documentation = generate_documentation(transcript)
                
                st.markdown("### 📋 Generated Documentation")
                st.markdown(documentation)
            else:
                st.error(transcript)

with tab2:
    st.write("**Upload an audio file of the consultation:**")
    uploaded_file = st.file_uploader("Choose an audio file", type=['wav', 'mp3', 'ogg', 'm4a'])
    
    if uploaded_file:
        st.audio(uploaded_file)
        
        if st.button("Generate Documentation from Upload", type="primary"):
            with st.spinner("Transcribing audio..."):
                audio_bytes = uploaded_file.read()
                transcript = transcribe_audio(audio_bytes)
                
            if "Error" not in transcript:
                st.success("✅ Transcription complete!")
                
                with st.expander("📝 View Transcript", expanded=False):
                    st.write(transcript)
                
                with st.spinner("Generating medical documentation..."):
                    documentation = generate_documentation(transcript)
                
                st.markdown("### 📋 Generated Documentation")
                st.markdown(documentation)
            else:
                st.error(transcript)

with tab3:
    st.write("**Paste or type the conversation transcript:**")
    transcript_input = st.text_area(
        "Enter conversation",
        height=200,
        placeholder="Doctor: Hello, what brings you here today?\nPatient: I've been having severe headaches for the past week..."
    )
    
    if st.button("Generate Documentation from Text", type="primary"):
        if transcript_input.strip():
            with st.spinner("Generating medical documentation..."):
                documentation = generate_documentation(transcript_input)
            
            st.markdown("### 📋 Generated Documentation")
            st.markdown(documentation)
        else:
            st.warning("Please enter a conversation transcript.")

# Sidebar with sample conversation
with st.sidebar:
    st.markdown("### 📌 Sample Conversation")
    st.markdown("""
    **Try this sample:**
    
    Doctor: Good morning! What brings you in today?
    
    Patient: Hi doctor. I've been having severe headaches for the past week, mainly in the morning. Also feeling nauseous sometimes.
    
    Doctor: I see. On a scale of 1-10, how would you rate the pain?
    
    Patient: Around 7 or 8. It's really affecting my work.
    
    Doctor: Any history of migraines in your family?
    
    Patient: Yes, my mother has them.
    
    Doctor: Let me check your blood pressure. 140/90, slightly elevated. Any stress recently?
    
    Patient: Yes, work has been really demanding.
    
    Doctor: Based on your symptoms and family history, this appears to be migraine with possible stress triggers. I'm prescribing Sumatriptan for acute attacks and suggesting some lifestyle modifications.
    
    Patient: Thank you, doctor.
    """)
    
    st.markdown("---")
    st.markdown("### ℹ️ About MedScribe AI")
    st.markdown("""
    Powered by:
    - 🧠 Claude Sonnet 4.5 (via OpenRouter)
    - 🎙️ Groq Whisper (Transcription)
    
    Built for Anthropic Hackathon 2024
    """)
