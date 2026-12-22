import mss
from PIL import Image
import google.generativeai as genai

# Yahan apni Gemini API key daal dena
genai.configure(api_key="TUMHARI_GEMINI_API_KEY_YAHAN_DAALO")

def capture_and_analyze_screen(prompt_text="Describe what is on my screen in short"):
    print("ALTRON is looking at the screen...")
    
    with mss.mss() as sct:
        # Screen ka frame (photo) lena
        monitor = sct.monitors[1]
        sct_img = sct.grab(monitor)
        
        # Raw data ko Image mein convert karna (RAM mein)
        img = Image.frombytes("RGB", sct_img.size, sct_img.bgra, "raw", "BGRX")
        
        # Gemini Vision Model ko bulana
        model = genai.GenerativeModel('gemini-1.5-flash')
        
        try:
            # Photo aur sawal Google ko bhejna
            response = model.generate_content([img, prompt_text])
            return response.text
        except Exception as e:
            return f"Sir, screen dekhne mein problem aayi: {str(e)}"