import os
import requests
import redis
import shutil
import json
from dotenv import load_dotenv
from typing import Optional

load_dotenv()

class JewelleryVTO:
    def __init__(self):
        self.api_url = os.getenv('API_URL')
        self.api_key = os.getenv('API_KEY')
        self.redis_client = redis.from_url(os.getenv('REDIS_URL'))
        # Create uploads directory for local serving
        self.uploads_dir = "uploads"
        os.makedirs(self.uploads_dir, exist_ok=True)
    
    def serve_local_file(self, file_path: str) -> str:
        """Copy file to uploads directory and return local URL"""
        filename = f"img_{hash(file_path)}_{os.path.basename(file_path)}"
        local_path = os.path.join(self.uploads_dir, filename)
        shutil.copy2(file_path, local_path)
        # Return localhost URL - adjust port if needed
        return f"http://localhost:8000/uploads/{filename}"
    
    def upload_to_freeimage(self, file_path: str) -> str:
        """Upload image to freeimage.host and return public URL"""
        try:
            with open(file_path, 'rb') as f:
                response = requests.post(
                    'https://freeimage.host/api/1/upload',
                    data={'key': '6d207e02198a847aa98d0a2a901485a5'},  # Free API key
                    files={'source': f}
                )
            
            print(f"FreeImage response: {response.text}")
            result = response.json()
            
            if result.get('success'):
                url = result['image']['url']
                print(f"Uploaded to FreeImage: {url}")
                return url
            else:
                raise ValueError(f"FreeImage upload failed: {result}")
                
        except Exception as e:
            print(f"FreeImage upload error: {e}")
            # Try alternative service
            return self.upload_to_imgbb_alternative(file_path)
    
    def upload_to_imgbb_alternative(self, file_path: str) -> str:
        """Alternative upload using imgbb with different approach"""
        try:
            import base64
            
            with open(file_path, 'rb') as f:
                image_data = base64.b64encode(f.read()).decode()
            
            response = requests.post(
                'https://api.imgbb.com/1/upload',
                data={
                    'key': '7d8c9e1f2a3b4c5d6e7f8a9b0c1d2e3f',
                    'image': image_data
                }
            )
            
            result = response.json()
            if result.get('success'):
                return result['data']['url']
            else:
                raise ValueError(f"ImgBB failed: {result}")
                
        except Exception as e:
            print(f"All upload services failed: {e}")
            raise e
    
    def generate_vto_image(self, model_photo_link: str, jewellery_photo_link: str, prompt: str) -> str:
        """Call VTO API and return generated image URL"""
        try:
            url = f"{self.api_url}?api_key={self.api_key}"
            
            data = {
                'model_photo': model_photo_link,
                'clothing_photo': jewellery_photo_link,
                'ratio': 'auto',
                'prompt': prompt
            }
            
            # Log complete request details
            print(f"VTO API Request URL: {url}")
            print(f"VTO API Request Body: {data}")
            
            response = requests.post(url, data=data)
            
            # Log response details
            print(f"VTO API Response Status: {response.status_code}")
            print(f"VTO API Response Body: {response.text}")
            
            # Check if response is a direct URL or JSON
            response_text = response.text.strip()
            
            if response_text.startswith('http'):
                # Direct URL response
                return response_text
            else:
                # Try parsing as JSON
                try:
                    result = response.json()
                    if result.get('status') != 'success':
                        raise ValueError(f"API returned error: {result}")
                    
                    response_data = result.get('response', {})
                    result_url = response_data.get('url') or response_data.get('image_url') or response_data.get('result_url')
                    
                    if not result_url:
                        raise ValueError(f"No URL found in response: {result}")
                    
                    return result_url
                except json.JSONDecodeError:
                    raise ValueError(f"Invalid response format: {response_text}")
            
        except Exception as e:
            print(f"VTO API error: {e}")
            raise e
    
    def download_image(self, image_url: str, save_path: str) -> str:
        """Download image from URL and save locally"""
        response = requests.get(image_url)
        with open(save_path, 'wb') as f:
            f.write(response.content)
        return save_path
    
    def process_vto_request(self, model_photo_path: str, jewellery_photo_path: str, prompt: str) -> str:
        """Complete VTO pipeline: upload -> generate -> download"""
        print(f"Processing VTO request with model: {model_photo_path}, jewellery: {jewellery_photo_path}")
        
        model_link = self.upload_to_freeimage(model_photo_path)
        jewellery_link = self.upload_to_freeimage(jewellery_photo_path)
        
        print(f"Uploaded images - Model: {model_link}, Jewellery: {jewellery_link}")
        
        result_url = self.generate_vto_image(model_link, jewellery_link, prompt)
        
        output_path = f"output_{hash(result_url)}.jpg"
        return self.download_image(result_url, output_path)
