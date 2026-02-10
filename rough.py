import requests
from PIL import Image, ImageDraw
import io

BASE_URL = "http://localhost:8080"

print("=" * 70)
print("COMPLETE API END-TO-END TEST")
print("=" * 70)

# Create different test digits
def create_digit(digit_num, size=100):
    img = Image.new('L', (size, size), color=0)
    draw = ImageDraw.Draw(img)
    
    scale = size / 100  # Scale factor
    
    if digit_num == 0:
        # Draw "0" (oval)
        draw.ellipse([20*scale, 20*scale, 80*scale, 80*scale], outline=255, width=int(8*scale))
    elif digit_num == 1:
        # Draw "1" (vertical line)
        draw.rectangle([40*scale, 20*scale, 50*scale, 80*scale], fill=255)
    elif digit_num == 5:
        # Draw "5"
        draw.rectangle([20*scale, 20*scale, 80*scale, 30*scale], fill=255)
        draw.rectangle([20*scale, 20*scale, 30*scale, 50*scale], fill=255)
        draw.rectangle([20*scale, 45*scale, 80*scale, 55*scale], fill=255)
        draw.rectangle([70*scale, 45*scale, 80*scale, 75*scale], fill=255)
        draw.rectangle([20*scale, 70*scale, 80*scale, 80*scale], fill=255)
    elif digit_num == 7:
        # Draw "7"
        draw.rectangle([20*scale, 20*scale, 80*scale, 30*scale], fill=255)
        draw.rectangle([70*scale, 30*scale, 80*scale, 80*scale], fill=255)
    
    return img

# Test multiple digits
test_digits = [0, 1, 5, 7]

print("\n" + "=" * 70)
print("TESTING /predict/upload ENDPOINT")
print("=" * 70)

for digit in test_digits:
    print(f"\n[Testing digit {digit}]")
    
    img = create_digit(digit, size=100)
    img.save(f"test_digit_{digit}.png")
    print(f"  Created: test_digit_{digit}.png")
    
    # Upload to prediction endpoint
    img_bytes = io.BytesIO()
    img.save(img_bytes, format='PNG')
    img_bytes.seek(0)
    
    files = {'file': (f'digit_{digit}.png', img_bytes, 'image/png')}
    
    response = requests.post(f"{BASE_URL}/predict/upload", files=files)
    
    if response.status_code == 200:
        result = response.json()
        predicted = result['predicted_digit']
        confidence = result['confidence']
        
        status = "✓" if predicted == digit else "✗"
        print(f"  {status} Predicted: {predicted}, Confidence: {confidence:.4f}")
        
        if predicted != digit:
            print(f"     ERROR: Expected {digit} but got {predicted}")
            print(f"     Probabilities: {[f'{i}:{result['all_probabilities'][i]:.3f}' for i in range(10)]}")
    else:
        print(f"  ✗ Error: {response.json()}")

print("\n" + "=" * 70)
print("TESTING /images/upload + /predict/image WORKFLOW")
print("=" * 70)

# Test the full workflow: upload to database, then predict
digit = 5
print(f"\n[Testing digit {digit} with full workflow]")

img = create_digit(digit, size=100)
img_bytes = io.BytesIO()
img.save(img_bytes, format='PNG')
img_bytes.seek(0)

# Step 1: Upload to /images/upload
print("\n  Step 1: Uploading to database...")
files = {'file': (f'workflow_test_{digit}.png', img_bytes, 'image/png')}
data = {'name': f'Workflow Test Digit {digit}', 'user_id': 1}

response = requests.post(f"{BASE_URL}/images/upload", files=files, data=data)

if response.status_code == 201:
    result = response.json()
    image_id = result['id']
    print(f"  ✓ Uploaded! Image ID: {image_id}")
    print(f"    Stored size: {result['size']}")
    
    # Step 2: Predict from database
    print(f"\n  Step 2: Predicting from database image {image_id}...")
    
    response = requests.get(f"{BASE_URL}/predict/image/{image_id}")
    
    if response.status_code == 200:
        result = response.json()
        predicted = result['predicted_digit']
        confidence = result['confidence']
        
        status = "✓" if predicted == digit else "✗"
        print(f"  {status} Predicted: {predicted}, Confidence: {confidence:.4f}")
        
        if predicted != digit:
            print(f"     ERROR: Expected {digit} but got {predicted}")
            print(f"     Probabilities: {[f'{i}:{result['all_probabilities'][i]:.3f}' for i in range(10)]}")
        else:
            print(f"  ✓✓✓ COMPLETE SUCCESS!")
    else:
        print(f"  ✗ Prediction error: {response.json()}")
else:
    print(f"  ✗ Upload error: {response.json()}")

print("\n" + "=" * 70)
print("TEST COMPLETE")
print("=" * 70)