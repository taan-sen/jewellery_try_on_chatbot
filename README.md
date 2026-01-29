# Jewellery Chatbot Demo

## Quick Start with Docker

1. **Build the Docker image:**
   ```bash
   docker build -t jewellery-chatbot .
   ```

2. **Run the container:**
   ```bash
   docker run -p 8000:8000 jewellery-chatbot
   ```

3. **Backend will be available at:** `http://localhost:8000`

## Configuration

- **Jewellery Links:** Edit `jewellery_images/jewellery_links.txt` to add your jewellery image URLs
- **Environment Variables:** Modify `backend/.env` for API keys and prompts

## API Endpoints

- **WebSocket:** `ws://localhost:8000/webhook`
- **Static Files:** `http://localhost:8000/uploads/`

## Frontend

The frontend is in the `frontend/` directory. Run it separately:

```bash
cd frontend
npm install
npm start
```

Frontend will be available at `http://localhost:4200`
