"""
Web-based Preview for PPE Detection
Access at: http://localhost:8001
"""

import sys
import os
from pathlib import Path
import io
import base64
from typing import Optional

import uvicorn
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image, ImageDraw, ImageFont
import numpy as np

# Add app directory to path
sys.path.insert(0, str(Path(__file__).parent))

from app.services.ai_detection_service import AIDetectionService
from app.services.ppe_compliance_service import PPEComplianceService

# Initialize FastAPI
app = FastAPI(title="ConstructAI PPE Detection Preview")

# Add CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
detection_service = None
compliance_service = None

@app.on_event("startup")
async def startup_event():
    """Initialize AI services on startup"""
    global detection_service, compliance_service
    
    print("🔧 Initializing AI Detection Service...")
    try:
        detection_service = AIDetectionService()
        compliance_service = PPEComplianceService()
        print("✅ Services initialized successfully!")
    except Exception as e:
        print(f"❌ Failed to initialize services: {e}")
        print("Make sure model weights are downloaded: python download_model.py")


def draw_detections_pil(image: Image.Image, detections: list) -> Image.Image:
    """Draw bounding boxes on PIL image"""
    draw = ImageDraw.Draw(image)
    
    # Color mapping
    colors = {
        'person': (0, 123, 255),
        'hardhat': (40, 200, 40),
        'no-hardhat': (255, 50, 50),
        'safety vest': (40, 200, 40),
        'safety-vest': (40, 200, 40),
        'no-safety vest': (255, 50, 50),
        'no-safety-vest': (255, 50, 50),
        'gloves': (40, 200, 40),
        'no-gloves': (255, 50, 50),
        'excavator': (255, 165, 0),
    }
    
    for det in detections:
        x1, y1, x2, y2 = det['bbox']
        class_name = det['class_name']
        confidence = det['confidence']
        
        color = colors.get(class_name.lower(), (128, 128, 128))
        
        # Draw rectangle
        draw.rectangle([x1, y1, x2, y2], outline=color, width=3)
        
        # Draw label background
        label = f"{class_name} {confidence:.2f}"
        
        # Try to use a default font, fall back to default if not available
        try:
            font = ImageFont.truetype("arial.ttf", 14)
        except:
            font = ImageFont.load_default()
        
        # Get text bbox
        text_bbox = draw.textbbox((x1, y1), label, font=font)
        text_width = text_bbox[2] - text_bbox[0]
        text_height = text_bbox[3] - text_bbox[1]
        
        # Draw background rectangle
        draw.rectangle(
            [x1, y1 - text_height - 10, x1 + text_width + 10, y1],
            fill=color
        )
        
        # Draw text
        draw.text((x1 + 5, y1 - text_height - 5), label, fill=(255, 255, 255), font=font)
    
    return image


def image_to_base64(image: Image.Image) -> str:
    """Convert PIL image to base64 string"""
    buffered = io.BytesIO()
    image.save(buffered, format="JPEG")
    return base64.b64encode(buffered.getvalue()).decode()


@app.get("/", response_class=HTMLResponse)
async def home():
    """Serve the preview HTML page"""
    html_content = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>ConstructAI PPE Detection Preview</title>
        <style>
            * {
                margin: 0;
                padding: 0;
                box-sizing: border-box;
            }
            body {
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                min-height: 100vh;
                padding: 20px;
            }
            .container {
                max-width: 1400px;
                margin: 0 auto;
                background: white;
                border-radius: 20px;
                box-shadow: 0 20px 60px rgba(0,0,0,0.3);
                overflow: hidden;
            }
            .header {
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                padding: 30px;
                text-align: center;
            }
            .header h1 {
                font-size: 2.5em;
                margin-bottom: 10px;
            }
            .header p {
                font-size: 1.1em;
                opacity: 0.9;
            }
            .content {
                padding: 40px;
            }
            .upload-section {
                text-align: center;
                margin-bottom: 40px;
            }
            .upload-box {
                border: 3px dashed #667eea;
                border-radius: 15px;
                padding: 60px;
                background: #f8f9ff;
                cursor: pointer;
                transition: all 0.3s;
            }
            .upload-box:hover {
                background: #f0f2ff;
                border-color: #764ba2;
            }
            .upload-box.dragover {
                background: #e8ebff;
                border-color: #5a67d8;
            }
            #fileInput {
                display: none;
            }
            .upload-icon {
                font-size: 4em;
                margin-bottom: 20px;
            }
            .btn {
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                border: none;
                padding: 15px 40px;
                font-size: 1.1em;
                border-radius: 50px;
                cursor: pointer;
                transition: transform 0.2s;
                margin: 10px;
            }
            .btn:hover {
                transform: translateY(-2px);
                box-shadow: 0 10px 25px rgba(102, 126, 234, 0.4);
            }
            .btn:disabled {
                opacity: 0.5;
                cursor: not-allowed;
            }
            .results-container {
                display: grid;
                grid-template-columns: 1fr 1fr;
                gap: 30px;
                margin-top: 40px;
            }
            .image-box {
                border-radius: 15px;
                overflow: hidden;
                box-shadow: 0 5px 20px rgba(0,0,0,0.1);
            }
            .image-box img {
                width: 100%;
                display: block;
            }
            .image-title {
                background: #f8f9fa;
                padding: 15px;
                font-weight: bold;
                text-align: center;
                font-size: 1.1em;
            }
            .stats-container {
                margin-top: 40px;
                padding: 30px;
                background: #f8f9ff;
                border-radius: 15px;
            }
            .stats-grid {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
                gap: 20px;
                margin-top: 20px;
            }
            .stat-card {
                background: white;
                padding: 20px;
                border-radius: 10px;
                box-shadow: 0 2px 10px rgba(0,0,0,0.05);
                text-align: center;
            }
            .stat-value {
                font-size: 2.5em;
                font-weight: bold;
                color: #667eea;
            }
            .stat-label {
                color: #666;
                margin-top: 5px;
            }
            .compliance-list {
                margin-top: 20px;
            }
            .worker-card {
                background: white;
                padding: 15px;
                margin: 10px 0;
                border-radius: 10px;
                border-left: 4px solid #667eea;
            }
            .worker-card.non-compliant {
                border-left-color: #ef4444;
            }
            .ppe-item {
                display: inline-block;
                margin: 5px 10px 5px 0;
                padding: 5px 15px;
                border-radius: 20px;
                font-size: 0.9em;
            }
            .ppe-item.present {
                background: #d4edda;
                color: #155724;
            }
            .ppe-item.missing {
                background: #f8d7da;
                color: #721c24;
            }
            .loading {
                display: none;
                text-align: center;
                padding: 40px;
            }
            .spinner {
                border: 5px solid #f3f3f3;
                border-top: 5px solid #667eea;
                border-radius: 50%;
                width: 60px;
                height: 60px;
                animation: spin 1s linear infinite;
                margin: 0 auto 20px;
            }
            @keyframes spin {
                0% { transform: rotate(0deg); }
                100% { transform: rotate(360deg); }
            }
            .hidden {
                display: none !important;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>🏗️ ConstructAI PPE Detection</h1>
                <p>AI-Powered Construction Safety Analysis</p>
            </div>
            
            <div class="content">
                <div class="upload-section">
                    <div class="upload-box" id="uploadBox">
                        <div class="upload-icon">📸</div>
                        <h2>Drop Construction Site Image Here</h2>
                        <p style="margin: 20px 0;">or</p>
                        <button class="btn" onclick="document.getElementById('fileInput').click()">
                            Choose File
                        </button>
                        <input type="file" id="fileInput" accept="image/*">
                    </div>
                </div>
                
                <div class="loading" id="loading">
                    <div class="spinner"></div>
                    <h3>Running AI Detection...</h3>
                    <p>Analyzing PPE compliance</p>
                </div>
                
                <div id="results" class="hidden">
                    <div class="results-container">
                        <div class="image-box">
                            <div class="image-title">📷 Original Image</div>
                            <img id="originalImage" src="" alt="Original">
                        </div>
                        <div class="image-box">
                            <div class="image-title">🤖 AI Detection Results</div>
                            <img id="annotatedImage" src="" alt="Annotated">
                        </div>
                    </div>
                    
                    <div class="stats-container">
                        <h2>📊 Detection Summary</h2>
                        <div class="stats-grid" id="statsGrid"></div>
                        
                        <div class="compliance-list" id="complianceList"></div>
                    </div>
                </div>
            </div>
        </div>
        
        <script>
            const uploadBox = document.getElementById('uploadBox');
            const fileInput = document.getElementById('fileInput');
            const loading = document.getElementById('loading');
            const results = document.getElementById('results');
            
            // Drag and drop
            uploadBox.addEventListener('dragover', (e) => {
                e.preventDefault();
                uploadBox.classList.add('dragover');
            });
            
            uploadBox.addEventListener('dragleave', () => {
                uploadBox.classList.remove('dragover');
            });
            
            uploadBox.addEventListener('drop', (e) => {
                e.preventDefault();
                uploadBox.classList.remove('dragover');
                const file = e.dataTransfer.files[0];
                if (file && file.type.startsWith('image/')) {
                    processImage(file);
                }
            });
            
            fileInput.addEventListener('change', (e) => {
                const file = e.target.files[0];
                if (file) {
                    processImage(file);
                }
            });
            
            async function processImage(file) {
                loading.style.display = 'block';
                results.classList.add('hidden');
                
                const formData = new FormData();
                formData.append('file', file);
                
                try {
                    const response = await fetch('/detect', {
                        method: 'POST',
                        body: formData
                    });
                    
                    if (!response.ok) {
                        throw new Error('Detection failed');
                    }
                    
                    const data = await response.json();
                    displayResults(data);
                } catch (error) {
                    alert('Error: ' + error.message);
                } finally {
                    loading.style.display = 'none';
                }
            }
            
            function displayResults(data) {
                // Show images
                document.getElementById('originalImage').src = 'data:image/jpeg;base64,' + data.original_image;
                document.getElementById('annotatedImage').src = 'data:image/jpeg;base64,' + data.annotated_image;
                
                // Show stats
                const statsGrid = document.getElementById('statsGrid');
                statsGrid.innerHTML = `
                    <div class="stat-card">
                        <div class="stat-value">${data.stats.total_detections}</div>
                        <div class="stat-label">Total Detections</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-value">${data.stats.people_count}</div>
                        <div class="stat-label">People Detected</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-value">${data.stats.compliant_workers}</div>
                        <div class="stat-label">✅ Compliant</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-value">${data.stats.non_compliant_workers}</div>
                        <div class="stat-label">❌ Non-Compliant</div>
                    </div>
                `;
                
                // Show compliance details
                const complianceList = document.getElementById('complianceList');
                if (data.compliance.length > 0) {
                    complianceList.innerHTML = '<h3 style="margin-top: 30px;">👷 Worker PPE Compliance</h3>';
                    data.compliance.forEach((worker, idx) => {
                        const isCompliant = worker.compliance_status === 'compliant';
                        complianceList.innerHTML += `
                            <div class="worker-card ${isCompliant ? '' : 'non-compliant'}">
                                <strong>Worker #${idx + 1}</strong> - ${worker.compliance_status.toUpperCase()}
                                <div style="margin-top: 10px;">
                                    <span class="ppe-item ${worker.helmet_detected ? 'present' : 'missing'}">
                                        ${worker.helmet_detected ? '✓' : '✗'} Helmet
                                    </span>
                                    <span class="ppe-item ${worker.vest_detected ? 'present' : 'missing'}">
                                        ${worker.vest_detected ? '✓' : '✗'} Safety Vest
                                    </span>
                                    <span class="ppe-item ${worker.gloves_detected ? 'present' : 'missing'}">
                                        ${worker.gloves_detected ? '✓' : '✗'} Gloves
                                    </span>
                                    <span class="ppe-item ${worker.mask_detected ? 'present' : 'missing'}">
                                        ${worker.mask_detected ? '✓' : '✗'} Mask
                                    </span>
                                </div>
                            </div>
                        `;
                    });
                }
                
                results.classList.remove('hidden');
            }
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)


@app.post("/detect")
async def detect(file: UploadFile = File(...)):
    """Run detection on uploaded image"""
    if not detection_service:
        raise HTTPException(status_code=503, detail="Detection service not initialized")
    
    try:
        # Read image
        contents = await file.read()
        image = Image.open(io.BytesIO(contents))
        
        # Convert to RGB if needed
        if image.mode != 'RGB':
            image = image.convert('RGB')
        
        # Convert to numpy array
        image_np = np.array(image)
        
        # Run detection
        detections = detection_service.detect_objects(image_np)
        
        # Analyze compliance
        compliance_results = compliance_service.analyze_compliance(detections)
        
        # Draw annotations
        annotated_image = draw_detections_pil(image.copy(), detections)
        
        # Convert images to base64
        original_b64 = image_to_base64(image)
        annotated_b64 = image_to_base64(annotated_image)
        
        # Calculate statistics
        people_count = sum(1 for d in detections if d['class_name'].lower() == 'person')
        compliant_workers = sum(1 for c in compliance_results if c['compliance_status'] == 'compliant')
        non_compliant_workers = sum(1 for c in compliance_results if c['compliance_status'] == 'non_compliant')
        
        return JSONResponse({
            "original_image": original_b64,
            "annotated_image": annotated_b64,
            "stats": {
                "total_detections": len(detections),
                "people_count": people_count,
                "compliant_workers": compliant_workers,
                "non_compliant_workers": non_compliant_workers
            },
            "compliance": compliance_results
        })
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
async def health():
    """Health check endpoint"""
    return {
        "status": "ok",
        "service_initialized": detection_service is not None
    }


if __name__ == "__main__":
    print("""
╔═══════════════════════════════════════════════════════════════╗
║                                                               ║
║   🏗️  ConstructAI PPE Detection - Web Preview                ║
║                                                               ║
║   Starting preview server...                                  ║
║                                                               ║
╚═══════════════════════════════════════════════════════════════╝

📍 Server will start at: http://localhost:8001

🌐 Open your browser and navigate to the URL above
📸 Drag & drop a construction site image to test the AI detection
✅ See real-time PPE compliance analysis

Press Ctrl+C to stop the server
    """)
    
    uvicorn.run(app, host="0.0.0.0", port=8001, log_level="info")
