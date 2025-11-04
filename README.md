# Setup Instructions

## Prerequisites Setup

### 1. Install Python packages

Open PowerShell in this folder and run:

```powershell
pip install -r requirements.txt
```

### 2. Install ChromeDriver

Download ChromeDriver from: https://chromedriver.chromium.org/

- Check your Chrome version: Chrome menu > Help > About Google Chrome
- Download matching ChromeDriver version
- Extract chromedriver.exe to this folder OR add it to your system PATH

### 3. Configure Environment Variables

Edit the .env file with your actual credentials:

- IFTTT_EMAIL: Your IFTTT account email
- IFTTT_PASS: Your IFTTT account password
- GEMINI_API_KEY: Get from Google AI Studio (https://makersuite.google.com/app/apikey)
- MONGO_URI: Your MongoDB connection string

### 4. Run the script

```powershell
python Automation.py
```

## What this script does:

- Logs into IFTTT
- Creates automation applets
- Connects with SmartThings devices
- Uses AI (Gemini) to help navigate web pages
- Stores data in MongoDB

## Troubleshooting:

- If you get "module not found" errors, install missing packages with pip
- If Chrome doesn't open, check ChromeDriver installation
- If login fails, verify credentials in .env file
- Make sure Chrome browser is installed and up to date
