# Jewellery Chatbot Demo

## Quick Start with Docker

1. **Setup environment file:**
   ```bash
   cp backend/.env.example backend/.env
   ```
   Edit `backend/.env` and replace `YOUR_API_KEY_HERE` with your actual API key.

2. **Build the Docker image:**
   ```bash
   docker build -t jewellery-chatbot .
   ```

3. **Run the container:**
   ```bash
   docker run -p 8000:8000 jewellery-chatbot
   ```

4. **Backend will be available at:** `http://localhost:8000`

## Configuration

- **API Key:** Replace `YOUR_API_KEY_HERE` in `backend/.env` with your VTO API key
- **Jewellery Links:** Edit `jewellery_images/jewellery_links.txt` to add your jewellery image URLs
- **Prompts:** Modify the `PROMPT_*` variables in `backend/.env` to customize VTO prompts

## API Endpoints

- **WebSocket:** `ws://localhost:8000/webhook`

## Frontend

The frontend is in the `frontend/` directory. Run it separately:

```bash
cd frontend
npm install
npm start
```

Frontend will be available at `http://localhost:4200`
