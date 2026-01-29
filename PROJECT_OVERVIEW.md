# Jewellery Chatbot Demo - Project Overview

## Architecture
- **Frontend**: Angular 21 (TypeScript) - Chat interface with WebSocket
- **Backend**: FastAPI (Python) - WebSocket server + VTO API integration
- **Database**: Redis - Session storage for jewellery selections
- **Deployment**: Docker with embedded Redis

## Core Flow
1. User starts chat → Backend sends jewellery options (images from `jewellery_links.txt`)
2. User selects jewellery → Backend asks for photo
3. User uploads photo → Backend shows attire selection buttons
4. User picks attire (Saree/Business Formal/Business Casual) → VTO processing
5. Backend returns generated image → UI resets for new session

## Key Files

### Backend (`/backend/`)
- **`main.py`**: Entry point, runs uvicorn server on port 8000
- **`websocket_server.py`**: 
  - WebSocket handler with states: initial → selecting → uploading → attire_selection
  - CORS enabled for localhost:4200
  - Manages session data in Redis
- **`vto_service.py`**: 
  - Uploads images to FreeImage.host (fallback: ImgBB)
  - Calls VTO API with multipart/form-data
  - Downloads and returns generated images
- **`.env.example`**: Template with API keys and 4 configurable prompts

### Frontend (`/frontend/`)
- **`src/app/app.ts`**: 
  - WebSocket client with state management
  - Handles jewellery selection, photo upload, attire selection
  - Auto-reconnects for new sessions
- **`src/app/app.html`**: 
  - Dynamic UI based on state
  - Shows jewellery options, file upload, attire buttons, results

### Configuration
- **`jewellery_images/jewellery_links.txt`**: List of jewellery image URLs
- **Environment Variables**:
  - `API_URL`: VTO API endpoint
  - `API_KEY`: VTO API key
  - `PROMPT_DEFAULT/INDIAN/BUSINESS_FORMAL/BUSINESS_CASUAL`: Detailed VTO prompts
  - `MSG_*`: Chat messages

## VTO API Integration
- **Endpoint**: `https://thenewblack.ai/api/1.1/wf/vto_stream`
- **Method**: POST with multipart/form-data
- **Parameters**: `model_photo`, `clothing_photo`, `ratio`, `prompt`
- **Response**: Direct URL to generated image

## WebSocket Protocol
```
Client → "start" → Server sends jewellery options
Client → jewellery_id → Server asks for photo  
Client → base64_image → Server shows attire options
Client → attire_type → Server processes VTO → Returns result
```

## Docker Setup
- Base: `python:3.11-slim`
- Includes: Redis server, Python dependencies
- Exposes: Port 8000
- Command: Start Redis daemon + FastAPI server

## State Management
- **Frontend States**: initial, selecting, uploading, attire_selection
- **Backend States**: initial, awaiting_selection, awaiting_photo, awaiting_attire
- **Redis Keys**: `session_{websocket_id}_jewellery` stores selected jewellery URL

## Image Hosting
- **Primary**: FreeImage.host API
- **Fallback**: ImgBB API with base64 encoding
- **Purpose**: Convert local temp files to public URLs for VTO API

## Key Features
- Real-time chat via WebSocket
- Multiple attire options with custom prompts
- Session management with Redis
- Automatic UI state transitions
- Error handling and fallbacks
- Dockerized deployment
- Git-ready with proper .gitignore and .env.example
