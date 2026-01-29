import { Component, signal, ChangeDetectorRef } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';

interface Message {
  type: 'user' | 'bot' | 'jewellery' | 'result';
  content: string;
  id?: number;
  imageUrl?: string;
  imageData?: string;
}

@Component({
  selector: 'app-root',
  imports: [CommonModule, FormsModule],
  templateUrl: './app.html',
  styleUrl: './app.css'
})
export class App {
  messages: Message[] = [];
  currentInput = '';
  websocket: WebSocket | null = null;
  state: 'initial' | 'selecting' | 'uploading' | 'attire_selection' = 'initial';
  selectedFile: File | null = null;
  photoUploaded = false;

  constructor(private cdr: ChangeDetectorRef) {}

  ngOnInit() {
    // Don't auto-connect, wait for user to send first message
  }

  connectWebSocket() {
    this.websocket = new WebSocket('ws://localhost:8000/webhook');
    
    this.websocket.onopen = () => {
      this.sendMessage('start');
    };

    this.websocket.onmessage = (event) => {
      const data = event.data;
      console.log('Received message:', data);
      
      try {
        const parsed = JSON.parse(data);
        if (parsed.type === 'jewellery_option') {
          this.messages.push({
            type: 'jewellery',
            content: `Option ${parsed.id}`,
            id: parsed.id,
            imageUrl: parsed.image_url
          });
          this.state = 'selecting';
        } else if (parsed.type === 'result') {
          this.messages.push({
            type: 'result',
            content: 'Here\'s how the jewellery looks on you:',
            imageData: parsed.image_data
          });
          this.websocket?.close();
          this.websocket = null;
          this.state = 'initial'; // Reset to initial state for new session
          this.photoUploaded = false; // Reset upload flag for new session
        } else if (parsed.type === 'attire_selection') {
          this.state = 'attire_selection';
        }
      } catch {
        // Handle text messages
        this.messages.push({
          type: 'bot',
          content: data
        });
        
        // Check if it's asking for photo
        if (data.toLowerCase().includes('photo') || data.toLowerCase().includes('send a front facing') || data.toLowerCase().includes('please send')) {
          this.state = 'uploading';
        }
      }
      
      // Always trigger change detection after receiving any message
      this.cdr.detectChanges();
    };
  }

  sendMessage(message: string) {
    if (this.websocket) {
      this.websocket.send(message);
    }
  }

  selectJewellery(id: number) {
    this.messages.push({
      type: 'user',
      content: `Selected jewellery ${id}`
    });
    this.sendMessage(id.toString());
  }

  onFileSelected(event: any) {
    this.selectedFile = event.target.files[0];
  }

  uploadPhoto() {
    if (this.selectedFile) {
      const reader = new FileReader();
      reader.onload = () => {
        const base64 = (reader.result as string).split(',')[1];
        this.messages.push({
          type: 'user',
          content: 'Photo uploaded'
        });
        this.photoUploaded = true; // Disable upload section
        this.sendMessage(base64);
      };
      reader.readAsDataURL(this.selectedFile);
    }
  }

  selectAttire(attireType: string) {
    this.messages.push({
      type: 'user',
      content: `Selected attire: ${attireType}`
    });
    this.sendMessage(attireType);
  }

  sendTextMessage() {
    if (this.currentInput.trim()) {
      this.messages.push({
        type: 'user',
        content: this.currentInput
      });
      
      // Connect WebSocket on first message
      if (!this.websocket) {
        this.connectWebSocket();
      } else {
        this.sendMessage(this.currentInput);
      }
      
      this.currentInput = '';
    }
  }
}
