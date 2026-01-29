import os
import json
import base64
import tempfile
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv
from vto_service import JewelleryVTO
import redis

load_dotenv()

app = FastAPI()

# Create uploads directory
os.makedirs("uploads", exist_ok=True)

# Mount static files for image serving
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:4200"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

vto_service = JewelleryVTO()
redis_client = redis.from_url(os.getenv('REDIS_URL'))

class WebSocketHandler:
    def __init__(self):
        self.jewellery_links = self._load_jewellery_links()
        self.messages = {
            'welcome': os.getenv('MSG_WELCOME'),
            'send_photo': os.getenv('MSG_SEND_PHOTO'),
            'processing': os.getenv('MSG_PROCESSING'),
            'error': os.getenv('MSG_ERROR')
        }
        self.prompts = {
            'default': os.getenv('PROMPT_DEFAULT'),
            'saree': os.getenv('PROMPT_INDIAN'),
            'business_formal': os.getenv('PROMPT_BUSINESS_FORMAL'),
            'business_casual': os.getenv('PROMPT_BUSINESS_CASUAL')
        }
    
    def _load_jewellery_links(self):
        try:
            links_path = os.getenv('JEWELLERY_LINKS_PATH')
            print(f"Loading jewellery links from: {links_path}")  # Debug
            with open(links_path, 'r') as f:
                links = [line.strip() for line in f.readlines() if line.strip()]
            print(f"Loaded {len(links)} jewellery links")  # Debug
            return links
        except Exception as e:
            print(f"Error loading jewellery links: {e}")
            return []
    
    async def send_jewellery_options(self, websocket: WebSocket):
        await websocket.send_text(self.messages['welcome'])
        for i, link in enumerate(self.jewellery_links):
            await websocket.send_json({
                'type': 'jewellery_option',
                'id': i,
                'image_url': link
            })
    
    async def process_selection(self, websocket: WebSocket, selection_id: int):
        try:
            if selection_id >= len(self.jewellery_links):
                await websocket.send_text("Invalid jewellery selection")
                return
                
            selected_jewellery = self.jewellery_links[selection_id]
            redis_client.set(f"session_{id(websocket)}_jewellery", selected_jewellery)
            print(f"Stored jewellery: {selected_jewellery}")  # Debug
            await websocket.send_text(self.messages['send_photo'])
        except Exception as e:
            print(f"Error in process_selection: {e}")
            await websocket.send_text(self.messages['error'])
    
    async def process_photo(self, websocket: WebSocket, photo_data: str, attire_type: str = 'default'):
        try:
            # Send processing message immediately
            await websocket.send_text(self.messages['processing'])
            
            # Small delay to ensure message is sent before processing starts
            import asyncio
            await asyncio.sleep(0.1)
            
            # Decode base64 image
            image_data = base64.b64decode(photo_data)
            
            # Save to temp file
            with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as temp_file:
                temp_file.write(image_data)
                model_photo_path = temp_file.name
            
            # Get selected jewellery
            jewellery_url = redis_client.get(f"session_{id(websocket)}_jewellery")
            if not jewellery_url:
                await websocket.send_text("Please select a jewellery first")
                return
            jewellery_url = jewellery_url.decode()
            
            # Download jewellery image
            import requests
            jewellery_response = requests.get(jewellery_url)
            with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as temp_file:
                temp_file.write(jewellery_response.content)
                jewellery_photo_path = temp_file.name
            
            # Process VTO
            try:
                selected_prompt = self.prompts.get(attire_type, self.prompts['default'])
                result_path = vto_service.process_vto_request(
                    model_photo_path, 
                    jewellery_photo_path, 
                    selected_prompt
                )
            except Exception as vto_error:
                print(f"VTO processing failed: {vto_error}")
                await websocket.send_text("VTO service is currently unavailable. Please try again later.")
                return
            
            # Send result
            with open(result_path, 'rb') as f:
                result_data = base64.b64encode(f.read()).decode()
            
            await websocket.send_json({
                'type': 'result',
                'image_data': result_data
            })
            
            # Cleanup
            os.unlink(model_photo_path)
            os.unlink(jewellery_photo_path)
            os.unlink(result_path)
            
        except Exception as e:
            print(f"Error in process_photo: {e}")  # Debug logging
            await websocket.send_text(self.messages['error'])

@app.websocket("/webhook")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    handler = WebSocketHandler()
    state = "initial"
    uploaded_photo = None
    
    try:
        while True:
            data = await websocket.receive_text()
            
            if state == "initial":
                await handler.send_jewellery_options(websocket)
                state = "awaiting_selection"
            
            elif state == "awaiting_selection":
                try:
                    selection_id = int(data)
                    await handler.process_selection(websocket, selection_id)
                    state = "awaiting_photo"
                except ValueError:
                    await websocket.send_text("Please select a valid jewellery option")
            
            elif state == "awaiting_photo":
                uploaded_photo = data
                await websocket.send_text("Photo received! Please select your preferred attire:")
                await websocket.send_json({
                    'type': 'attire_selection',
                    'options': ['saree', 'business_formal', 'business_casual']
                })
                state = "awaiting_attire"
            
            elif state == "awaiting_attire":
                attire_type = data.strip().lower()
                if attire_type in ['saree', 'business_formal', 'business_casual']:
                    await handler.process_photo(websocket, uploaded_photo, attire_type)
                    break
                else:
                    await websocket.send_text("Please select a valid attire option")
                
    except WebSocketDisconnect:
        pass
    except Exception as e:
        try:
            await websocket.send_text(handler.messages['error'])
        except:
            pass
