from dotenv import load_dotenv
import base64
import streamlit as st
import os
import io
import time
from PIL import Image
import pdf2image
import google.generativeai as genai
import google.api_core.exceptions as google_exceptions

# Load environment variables
load_dotenv()

# Configure Gemini with API key
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))

# Function to get Gemini response with fallback
def get_gemini_response(input_text, pdf_content, prompt):
    models_to_try = ["gemini-2.5-pro", "gemini-1.5-flash"]  # try Pro, then Flash
    for model_name in models_to_try:
        try:
            model = genai.GenerativeModel(model_name)
            response = model.generate_content([input_text, pdf_content[0], prompt])
            return response.text
        except google_exceptions.ResourceExhausted:
            st.warning(f"⚠️ Quota exceeded for {model_name}, trying fallback model...")
            time.sleep(2)  # small delay before retry
            continue
    st.error("❌ All models failed due to quota limits.")
    return None

# Function to process uploaded PDF
def input_pdf_setup(uploaded_file):
    if uploaded_file is not None:
        images = pdf2image.convert_from_bytes(uploaded_file.read())
        first_page = images[0]
        img_byte_arr = io.BytesIO()
        first_page.save(img_byte_arr, format="JPEG")
        img_byte_arr = img_byte_arr.getvalue()

        pdf_parts = [
            {
                "mime_type": "image/jpeg",
                "data": base64.b64encode(img_byte_arr).decode(),
            }
        ]
        return pdf_parts
    else:
        raise FileNotFoundError("No file uploaded")

# ------------------- Streamlit App -------------------

st.set_page_config(page_title="ATS Resume Expert")

st.markdown(
    """
    <style>
    /* ====== App Background ====== */
    .stApp {
        background: linear-gradient(135deg, #D81B60, #8E24AA);
        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
        color: #2C2C2C;
    }

    /* ====== Navigation Bar ====== */
    header[data-testid="stHeader"] {
         background: linear-gradient(135deg, #D81B60, #8E24AA);
    }
    header[data-testid="stHeader"] * {
        color: #FFFFFF !important; /* White text */
        font-weight: bold;
    }

    /* ====== Main content container ====== */
    .block-container {
        background-color: #FFFFFF !important; /* Clean white */
        margin-top:100px;
        padding: 2rem 3rem;
        border-radius: 14px;
        box-shadow: 0px 6px 18px rgba(0,0,0,0.2);
    }

    /* ====== Title ====== */
    .css-10trblm, .stMarkdown h1 {
        color: #4B0082; /* Matches nav bar */
        text-align: center;
        font-size: 38px !important;
        font-weight: bold;
        margin-bottom: 20px;
    }

    /* ====== Buttons ====== */
    .stButton > button {
        background: linear-gradient(135deg, #D81B60, #8E24AA); /* Pink → Purple */
        color: white;
        padding: 12px 28px;
        border-radius: 10px;
        border: none;
        font-size: 16px;
        font-weight: bold;
        transition: 0.3s;
        box-shadow: 0px 6px 16px rgba(0,0,0,0.25);
    }
    .stButton > button:hover {
        background: linear-gradient(135deg, #AD1457, #6A1B9A); /* Darker hover */
        transform: translateY(-2px);
    }

    /* ====== Text area ====== */
    textarea {
        border: 2px solid #8E24AA !important;
        border-radius: 10px !important;
        padding: 12px !important;
        font-size: 15px !important;
        background-color: #fff !important;
        color: #2C2C2C !important;
    }

    /* ====== Uploaded file box ====== */
    .uploadedFile {
        border: 2px dashed #D81B60;
        padding: 15px;
        border-radius: 12px;
        background: #FFF0F6; /* light pink */
        text-align: center;
        color: #4B0082;
        font-weight: 500;
    }

    /* ====== Subheaders ====== */
    h3 {
        color: #8E24AA; /* Purple accent */
        margin-top: 25px;
        font-weight: bold;
    }

    /* ====== Response Card ====== */
    .response-card {
        background-color: #FFFFFF;
        border-left: 6px solid #D81B60; /* Pink accent */
        border-radius: 12px;
        padding: 22px;
        box-shadow: 0px 4px 14px rgba(0,0,0,0.15);
        margin-top: 20px;
        color: #2C2C2C;
    }
    </style>
    """,
    unsafe_allow_html=True
)

#App header
st.markdown("<h1>📊 ATS Resume Expert</h1>", unsafe_allow_html=True)

# Job description input
input_text = st.text_area("Job Description: ", key="input")

# Resume upload
uploaded_file = st.file_uploader("Upload your resume (PDF)...", type=["pdf"])

if uploaded_file is not None:
    st.success("✅ PDF Uploaded Successfully")

# Buttons
submit1 = st.button("Tell Me About the Resume")
submit3 = st.button("Percentage Match")

# Prompts
input_prompt1 = """
You are an experienced Technical Human Resource Manager. 
Your task is to review the provided resume against the job description. 
Please share your professional evaluation on whether the candidate's profile aligns with the role. 
Highlight the strengths and weaknesses of the applicant in relation to the specified job requirements.
"""

input_prompt3 = """
You are a skilled ATS (Applicant Tracking System) scanner with a deep understanding of data science and ATS functionality. 
Your task is to evaluate the resume against the provided job description. 
Give me the percentage of match if the resume matches the job description. 
First, the output should come as percentage, then keywords missing, and finally your overall thoughts.
"""

# Button logic
if submit1:
    if uploaded_file is not None:
        pdf_content = input_pdf_setup(uploaded_file)
        with st.spinner("⏳ Analyzing resume..."):
            response = get_gemini_response(input_prompt1, pdf_content, input_text)
        if response:
            st.markdown(
                f"""
                <div style="
                    background-color: #ffffff;
                    border-radius: 10px;
                    padding: 20px;
                    box-shadow: 0px 4px 8px rgba(0,0,0,0.1);
                    margin-top: 20px;
                ">
                <h3>🔎 Gemini Response</h3>
                <p style="font-size:16px; line-height:1.6; color:#2c3e50;">
                {response}
                </p>
                </div>
                """,
                unsafe_allow_html=True
            )
    else:
        st.warning("⚠️ Please upload the resume")

elif submit3:
    if uploaded_file is not None:
        pdf_content = input_pdf_setup(uploaded_file)
        with st.spinner("⏳ Calculating ATS Match..."):
            response = get_gemini_response(input_prompt3, pdf_content, input_text)
        if response:
            st.markdown(
                f"""
                <div style="
                    background-color: #ffffff;
                    border-radius: 10px;
                    padding: 20px;
                    box-shadow: 0px 4px 8px rgba(0,0,0,0.1);
                    margin-top: 20px;
                ">
                <h3>📈 ATS Match Result</h3>
                <p style="font-size:16px; line-height:1.6; color:#2c3e50;">
                {response}
                </p>
                </div>
                """,
                unsafe_allow_html=True
            )
    else:
        st.warning("⚠️ Please upload the resume")
