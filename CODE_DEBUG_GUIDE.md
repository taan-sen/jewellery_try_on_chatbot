# Code Architecture & Debugging Guide

## Backend Code Structure

### `main.py`
```python
import uvicorn
from websocket_server import app
uvicorn.run(app, host="0.0.0.0", port=8000)
```
**Purpose**: Entry point that starts the FastAPI server
**Debug**: Check if server starts on correct host/port

### `websocket_server.py`

#### Imports & Setup
```python
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
```
**Purpose**: FastAPI for WebSocket + CORS for frontend communication
**Debug**: CORS issues → check `allow_origins=["http://localhost:4200"]`

#### WebSocketHandler Class
```python
class WebSocketHandler:
    def __init__(self):
        self.jewellery_links = self._load_jewellery_links()
        self.messages = {...}  # From env variables
        self.prompts = {...}   # From env variables
```
**Purpose**: Centralized handler for all WebSocket logic
**Debug**: 
- Empty jewellery_links → check `JEWELLERY_LINKS_PATH` in .env
- Missing messages → check `MSG_*` variables in .env

#### `_load_jewellery_links()`
```python
with open(links_path, 'r') as f:
    links = [line.strip() for line in f.readlines() if line.strip()]
```
**Purpose**: Load jewellery URLs from text file
**Debug**: 
- FileNotFoundError → check path in .env
- Empty list → check file content format (one URL per line)

#### `send_jewellery_options()`
```python
await websocket.send_json({
    'type': 'jewellery_option',
    'id': i,
    'image_url': link
})
```
**Purpose**: Send jewellery options as JSON to frontend
**Debug**: Frontend not showing options → check JSON structure and WebSocket connection

#### `process_selection()`
```python
redis_client.set(f"session_{id(websocket)}_jewellery", selected_jewellery)
```
**Purpose**: Store selected jewellery in Redis using WebSocket ID as session key
**Debug**: 
- Redis connection error → check `REDIS_URL` in .env
- Selection not persisting → check Redis server status

#### `process_photo()` - Critical Method
```python
async def process_photo(self, websocket: WebSocket, photo_data: str, attire_type: str = 'default'):
```
**Flow**:
1. Send processing message immediately
2. Add 100ms delay for message delivery
3. Decode base64 image to temp file
4. Get jewellery URL from Redis
5. Download jewellery image to temp file
6. Upload both images to external hosting
7. Call VTO API with hosted URLs
8. Download result and send to frontend

**Debug Points**:
- Processing message not showing → check WebSocket message delivery
- Base64 decode error → check frontend image encoding
- Redis key not found → check session storage in `process_selection`
- Image upload fails → check FreeImage/ImgBB API responses
- VTO API fails → check API key, URL format, multipart data
- Result not displaying → check JSON response format

#### WebSocket Endpoint State Machine
```python
state = "initial" | "awaiting_selection" | "awaiting_photo" | "awaiting_attire"
```
**Flow**:
- `initial` → send jewellery options → `awaiting_selection`
- `awaiting_selection` → validate int(data) → `awaiting_photo`
- `awaiting_photo` → store photo → send attire options → `awaiting_attire`
- `awaiting_attire` → validate attire → process VTO → end

**Debug**: State stuck → check data validation and state transitions

### `vto_service.py`

#### JewelleryVTO Class
```python
def __init__(self):
    self.api_url = os.getenv('API_URL')
    self.api_key = os.getenv('API_KEY')
    self.redis_client = redis.from_url(os.getenv('REDIS_URL'))
```
**Purpose**: VTO API integration with environment configuration
**Debug**: Missing env vars → check .env file

#### `upload_to_freeimage()`
```python
response = requests.post(
    'https://freeimage.host/api/1/upload',
    data={'key': '6d207e02198a847aa98d0a2a901485a5'},
    files={'source': f}
)
```
**Purpose**: Upload images to public hosting for VTO API access
**Debug**: 
- Upload fails → check API response and file format
- Falls back to ImgBB → check FreeImage service status

#### `generate_vto_image()` - Core VTO Logic
```python
response = requests.post(url, data=data)  # multipart/form-data
```
**Purpose**: Call VTO API with uploaded image URLs
**Data Structure**:
```python
data = {
    'model_photo': model_photo_link,      # User's photo URL
    'clothing_photo': jewellery_photo_link, # Jewellery image URL
    'ratio': 'auto',
    'prompt': selected_prompt             # Based on attire selection
}
```
**Response Handling**:
- Direct URL string → return as-is
- JSON response → parse and extract URL
- Invalid response → raise error

**Debug**:
- Empty model_photo/clothing_photo → check image upload step
- API returns error → check API key and request format
- Invalid response → check API response format changes

#### `process_vto_request()` - Main Pipeline
```python
model_link = self.upload_to_freeimage(model_photo_path)
jewellery_link = self.upload_to_freeimage(jewellery_photo_path)
result_url = self.generate_vto_image(model_link, jewellery_link, prompt)
```
**Purpose**: Complete pipeline from local files to VTO result
**Debug**: Check each step individually with print statements

## Frontend Code Structure

### `app.ts` - Angular Component

#### State Management
```typescript
state: 'initial' | 'selecting' | 'uploading' | 'attire_selection' = 'initial';
photoUploaded = false;
```
**Purpose**: Control UI display based on conversation state
**Debug**: UI not updating → check state transitions and `cdr.detectChanges()`

#### WebSocket Connection
```typescript
this.websocket = new WebSocket('ws://localhost:8000/webhook');
```
**Purpose**: Real-time communication with backend
**Debug**: Connection fails → check backend server and port

#### Message Handling
```typescript
this.websocket.onmessage = (event) => {
    try {
        const parsed = JSON.parse(data);
        // Handle JSON messages (jewellery_option, result, attire_selection)
    } catch {
        // Handle text messages
    }
    this.cdr.detectChanges(); // Critical for UI updates
}
```
**Purpose**: Process different message types from backend
**Debug**: 
- Messages not displaying → check `cdr.detectChanges()` call
- Wrong state transitions → check message type parsing

#### Photo Upload
```typescript
const reader = new FileReader();
reader.onload = () => {
    const base64 = (reader.result as string).split(',')[1]; // Remove data:image prefix
    this.photoUploaded = true;
    this.sendMessage(base64);
};
```
**Purpose**: Convert file to base64 and send to backend
**Debug**: Upload fails → check file reading and base64 encoding

### `app.html` - Template Logic

#### Conditional Rendering
```html
@if (state === 'uploading' && !photoUploaded) {
    <!-- File upload UI -->
} @else if (state === 'attire_selection') {
    <!-- Attire buttons -->
} @else if (state === 'initial') {
    <!-- Text input -->
}
```
**Purpose**: Show different UI based on conversation state
**Debug**: Wrong UI showing → check state values and conditions

#### Message Display
```html
@for (message of messages; track $index) {
    @if (message.type === 'jewellery') {
        <!-- Jewellery option with image and select button -->
    } @else if (message.type === 'result') {
        <!-- Result image from base64 -->
    } @else {
        <!-- Text message -->
    }
}
```
**Purpose**: Render different message types
**Debug**: Messages not showing → check message array and types

## Common Debug Scenarios

### "Processing message not showing immediately"
- Check: WebSocket message delivery timing
- Fix: Added `await asyncio.sleep(0.1)` after sending processing message

### "Empty model_photo/clothing_photo in VTO API"
- Check: Image upload to external hosting
- Fix: Verify FreeImage/ImgBB API responses and URL extraction

### "Frontend not updating after WebSocket message"
- Check: Change detection in Angular
- Fix: Call `this.cdr.detectChanges()` after message handling

### "VTO API returns JSON instead of URL"
- Check: API response format
- Fix: Handle both direct URL and JSON response formats

### "Session data lost between steps"
- Check: Redis connection and key format
- Fix: Verify `session_{websocket_id}_jewellery` key storage

### "Docker container not starting"
- Check: Redis server startup and port binding
- Fix: Ensure Redis daemon starts before FastAPI server

## Environment Variables Debug
- Missing API responses → check `API_KEY`
- Wrong prompts → check `PROMPT_*` variables
- File not found → check `JEWELLERY_LINKS_PATH`
- Redis connection → check `REDIS_URL`
- Message display → check `MSG_*` variables
