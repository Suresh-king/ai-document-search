import streamlit as st
import google.generativeai as genai
from pypdf import PdfReader
from PIL import Image
from io import BytesIO
import os

# --- 1. AI Configuration (The PRO and SECURE Way) ---
# API Key-a code-la podama, Environment Variable-la irundhu edukkum.
API_KEY = os.environ.get("GEMINI_API_KEY") # This reads the key named 'GEMINI_API_KEY'

if not API_KEY:
    # If key is NOT found in environment, check for a hardcoded key for local testing ONLY
    # If you are testing locally, put your key here. REMOVE IT BEFORE pushing to GitHub!
    STAGING_KEY = None # <--- Ippo key-a None nu vechirukom, so adhu environment-a dhaan thedum.
    if STAGING_KEY:
        API_KEY = STAGING_KEY
    else:
        st.warning("⚠️ WARNING: API Key not found! Please set 'GEMINI_API_KEY' as an environment variable (e.g., in Render).")
        model = None
else:
    try:
        genai.configure(api_key=API_KEY)
        # Using the advanced model for complex document/multi-modal tasks
        model = genai.GenerativeModel('gemini-2.5-flash') 
    except Exception as e:
        st.error(f"Error configuring API Key: {e}. Check your key validity.")
        model = None


# --- 2. Helper Functions to Extract Text and Images ---

def extract_text_from_pdf(pdf_file):
    """Extracts text from a PDF file."""
    text = ""
    try:
        reader = PdfReader(pdf_file)
        for page in reader.pages:
            text += page.extract_text() if page.extract_text() else ""
    except Exception:
        # Ignore silent errors during text extraction
        return None
    return text

def extract_image(uploaded_file):
    """Reads a file as a PIL Image by reading the byte stream."""
    try:
        # Crucial fix for PIL reading Streamlit's UploadedFile object
        return Image.open(BytesIO(uploaded_file.read()))
    except Exception:
        # If the image is unidentifiable or corrupted
        return None

# --- 3. Main Streamlit App UI ---

st.set_page_config(page_title="AI Document Search", page_icon="📄", layout="wide")
st.title("📄 AI Document Search Engine")
st.markdown("### Upload documents (PDF, JPG, PNG) and ask questions about their content. This is a Multi-Modal Search Tool. 🧠")

# File Uploader allows multiple file types
uploaded_files = st.file_uploader(
    "Choose Documents (PDF/Images):",
    type=["pdf", "jpg", "jpeg", "png"],
    accept_multiple_files=True
)

user_question = st.text_input("What is your question about the documents?", 
                              value="Summarize the main points and list any dates or figures mentioned in these documents.")

if uploaded_files and user_question:
    
    if st.button("🔍 Get Answer", type="primary"):
        
        if not model:
            st.error("Cannot proceed. The AI model is not configured (API Key Error).")
        
        else:
            all_content = []
            
            # 4. Process all uploaded files
            for uploaded_file in uploaded_files:
                file_type = uploaded_file.name.split('.')[-1].lower()
                
                # Handling PDF (Text Extraction)
                if file_type == 'pdf':
                    text = extract_text_from_pdf(uploaded_file)
                    if text:
                        # Append Text Content with a clear identifier
                        all_content.append(f"--- Document: {uploaded_file.name} (TEXT) ---\n{text}\n\n")
                    else:
                        st.warning(f"Could not extract readable text from PDF: {uploaded_file.name}")
                
                # Handling Images (Image Object)
                elif file_type in ['jpg', 'jpeg', 'png']:
                    image_object = extract_image(uploaded_file)
                    if image_object:
                        # Append Image Object directly to the content list
                        all_content.append(image_object)
                    else:
                        st.warning(f"Could not read the image file: {uploaded_file.name}. Please ensure it is not corrupted.")
                
                else:
                    st.warning(f"Skipping unsupported file: {uploaded_file.name}")

            if all_content:
                # 5. Prepare the Multi-Modal Prompt
                # The prompt list now contains the question string and all document contents (text/images)
                initial_prompt = f"Based on the following documents, answer the user's question clearly. Provide specific details and cite the source document name (e.g., 'Document: Resume.pdf') where the information was found. Question: {user_question}"
                
                # Create the final list for the AI call: [Question_String, Content_1, Content_2, ...]
                final_prompt = [initial_prompt] + all_content
                
                with st.spinner("Analyzing documents (Text and Images)... This may take a moment..."):
                    try:
                        # 6. Call the Multi-Modal AI
                        response = model.generate_content(final_prompt)
                        
                        st.subheader("🤖 AI Search Results:")
                        st.info(response.text)
                        st.success("Search Complete!")
                        
                    except Exception as e:
                        # Catch API errors (like key expiry, rate limit, etc.)
                        st.error(f"AI Search Failed. API or Network Error: {e}")
            else:
                 st.error("No valid content (text or image) was successfully extracted from the uploaded files.")
             
# Display Model used at the bottom
if model:
    st.caption(f"Powered by: {model.model_name}")