# create_chrome_layer.py - Script to create your own Chrome layer
import requests
import zipfile
import os
import shutil

def download_chrome_layer():
    """Download and prepare Chrome layer for Lambda"""
    
    print("🚀 Creating Chrome layer for Lambda...")
    
    # Clean up previous attempts
    if os.path.exists('chrome-layer'):
        shutil.rmtree('chrome-layer')
    if os.path.exists('chrome-layer.zip'):
        os.remove('chrome-layer.zip')
    
    # Create layer structure
    os.makedirs('chrome-layer/opt/chrome', exist_ok=True)
    
    print("📥 Downloading Chrome binary...")
    
    # Option 1: Download pre-built Chrome for Lambda
    chrome_urls = [
        "https://github.com/adieuadieu/serverless-chrome/releases/download/v1.0.0-57/stable-headless-chromium-amazonlinux-2.zip",
        "https://github.com/alixaxel/chrome-aws-lambda/releases/download/v10.1.0/chrome-aws-lambda-layer.zip"
    ]
    
    success = False
    for i, url in enumerate(chrome_urls):
        try:
            print(f"Trying download source {i+1}...")
            response = requests.get(url, stream=True)
            response.raise_for_status()
            
            filename = f"chrome-download-{i}.zip"
            with open(filename, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            print(f"✓ Downloaded: {filename}")
            
            # Extract the downloaded file
            with zipfile.ZipFile(filename, 'r') as zip_ref:
                zip_ref.extractall('chrome-layer')
            
            print("✓ Extracted Chrome files")
            success = True
            os.remove(filename)  # Clean up download
            break
            
        except Exception as e:
            print(f"✗ Failed source {i+1}: {e}")
            continue
    
    if not success:
        print("❌ Could not download Chrome automatically.")
        print("Manual solution:")
        print("1. Download Chrome for Lambda manually from:")
        print("   https://github.com/adieuadieu/serverless-chrome/releases/")
        print("2. Extract to chrome-layer/opt/chrome/")
        print("3. Make sure the binary is named 'chrome' and is executable")
        return False
    
    # Ensure proper structure
    chrome_layer_files = []
    for root, dirs, files in os.walk('chrome-layer'):
        for file in files:
            chrome_layer_files.append(os.path.join(root, file))
    
    print(f"📁 Layer contains {len(chrome_layer_files)} files")
    
    # Create layer zip
    with zipfile.ZipFile('chrome-layer.zip', 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk('chrome-layer'):
            for file in files:
                file_path = os.path.join(root, file)
                # Make sure paths are relative to chrome-layer
                arcname = os.path.relpath(file_path, 'chrome-layer')
                zipf.write(file_path, arcname)
    
    size_mb = os.path.getsize('chrome-layer.zip') / (1024 * 1024)
    print(f"✅ Chrome layer created: chrome-layer.zip ({size_mb:.1f} MB)")
    
    return True

def create_deployment_instructions():
    """Create instructions for uploading the layer"""
    
    instructions = """
# Chrome Layer Deployment Instructions

## Upload via AWS Console:
1. Go to AWS Lambda Console
2. Click "Layers" in the left sidebar
3. Click "Create layer"
4. Layer name: chrome-for-automation
5. Upload: chrome-layer.zip
6. Compatible runtimes: Python 3.9, Python 3.10
7. Click "Create"
8. Copy the layer ARN that appears

## Upload via AWS CLI:
```bash
aws lambda publish-layer-version \\
    --layer-name chrome-for-automation \\
    --zip-file fileb://chrome-layer.zip \\
    --compatible-runtimes python3.9 python3.10 \\
    --description "Chrome and ChromeDriver for Lambda automation"
```

## Then add to your Lambda function:
- Use the ARN of your newly created layer
- Format: arn:aws:lambda:REGION:ACCOUNT:layer:chrome-for-automation:1
"""
    
    with open('chrome-layer-instructions.md', 'w', encoding='utf-8') as f:
        f.write(instructions)
    
    print("✓ Instructions saved: chrome-layer-instructions.md")

if __name__ == "__main__":
    if download_chrome_layer():
        create_deployment_instructions()
        
        print("\n🎯 NEXT STEPS:")
        print("1. Upload chrome-layer.zip to Lambda Layers")
        print("2. Copy the layer ARN")
        print("3. Add that ARN to your Lambda function")
        print("\n📖 See chrome-layer-instructions.md for detailed steps")
    else:
        print("❌ Failed to create Chrome layer")