import streamlit as st
import requests
import pandas as pd
import time
from PIL import Image
import cv2
import numpy as np
from io import BytesIO
import base64
from google import genai
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Retrieve the API key from the environment
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# Streamlit app title
st.title("💄 Skincare Product Recommendation Engine")
st.write("Find the best skincare products based on your preferences and skin type.")

# Fetch all skincare data from FastAPI
@st.cache_data
def fetch_skincare_data():
    response = requests.get("http://127.0.0.1:8000/skincare-data")
    response.raise_for_status()
    return response.json()

data = fetch_skincare_data()
data_df = pd.DataFrame(data)

# Helper function to crop face from image
def crop_face(image):
    # Convert PIL image to OpenCV format
    image = np.array(image.convert('RGB'))
    gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)

    # Load pre-trained face detection model
    face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
    faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30))

    if len(faces) > 0:
        x, y, w, h = faces[0]  # Take the first detected face
        cropped_face = image[y:y+h, x:x+w]
        return Image.fromarray(cropped_face)
    return None

# Helper function to analyze skin with Gemini via genai.Client()
def analyze_skin_with_gemini(cropped_image):
    # Convert cropped image to bytes using BytesIO
    buffered = BytesIO()
    cropped_image.save(buffered, format="JPEG")  # Ensure the image is in JPEG format
    buffered.seek(0)  # Go to the beginning of the image byte stream

    # Encode image to Base64
    img_base64 = base64.b64encode(buffered.getvalue()).decode('utf-8')

    # Initialize Gemini API client
    client = genai.Client(api_key=GEMINI_API_KEY)

    # Prepare the prompt to send along with the image
    prompt = "Please analyze the skin in this image and provide details about the skin type and any concerns that are visible."

    # Request skin analysis from Gemini
    response = client.models.generate_content(
        model="gemini-2.5-flash",  # Specify the model you are using (Gemini 2.5 in this case)
        contents=f"{prompt}\nImage: {img_base64}"
    )

    return response

# Step 1: Take a photo
st.header("Step 1: Take a Photo")
st.write("Please take a photo to analyze your face.")
image = st.camera_input("Take a photo")

if image:
    image = Image.open(image)
    cropped_face = crop_face(image)

    if cropped_face:
        st.image(cropped_face, caption="Analyzing your face...", use_column_width=True)
        with st.spinner("Analyzing your face..."):
            time.sleep(3)  # Simulate analysis time

        # Call Gemini API to analyze skin
        gemini_response = analyze_skin_with_gemini(cropped_face)
        if gemini_response:
            # Parse the response and display skin analysis details
            skin_analysis_text = gemini_response.text if hasattr(gemini_response, 'text') else "No skin analysis available."
            st.success(f"Skin Analysis: {skin_analysis_text}")

            # Step 2: Generate recommendations
            st.header("Step 2: Your Recommendations")

            # Mock scoring logic based on Gemini response
            def calculate_score(description):
                score = 0
                if "dry" in description.lower():
                    score += 2
                return score

            data_df["score"] = data_df["description"].apply(calculate_score)
            recommendations = data_df.sort_values(by="score", ascending=False).head(5)

            if not recommendations.empty:
                for _, row in recommendations.iterrows():
                    st.markdown(f"**Product Name:** {row.get('product_name', 'N/A')}")
                    st.markdown(f"**Brand:** {row.get('brand', 'N/A')}")
                    st.markdown(f"**Category:** {row.get('category', 'N/A')}")
                    st.markdown(f"**Price:** {row.get('price', 'N/A')}")
                    st.markdown(f"**Description:** {row['description']}")
                    st.markdown("---")
            else:
                st.write("No recommendations found. Try adjusting your preferences.")
    else:
        st.error("No face detected. Please try again.")
