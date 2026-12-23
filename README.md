# 🏗️ ConstructAI - Construction Site Safety & Risk Management Platform

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.168+-green.svg)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-18.0+-61DAFB.svg)](https://reactjs.org/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.0+-3178C6.svg)](https://www.typescriptlang.org/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

An AI-powered construction site safety monitoring system that uses YOLOv8 for real-time Personal Protective Equipment (PPE) detection and violation tracking.

![ConstructAI Banner](docs/images/banner.png)

## 🌟 Features

### 🤖 AI-Powered PPE Detection
- **Real-time Detection**: YOLOv8s model detecting 14 safety classes
- **PPE Classes**: Hardhat, safety vest, gloves, mask detection
- **Violation Detection**: Automatic detection of missing or incorrect PPE
- **Confidence Scoring**: Adjustable thresholds for different safety equipment

### 🏗️ Construction Site Management
- **Multi-Site Support**: Manage multiple construction sites from one dashboard
- **Site Status Tracking**: Active, inactive, and under-review site monitoring
- **Location Management**: GPS coordinates and address tracking
- **Site Analytics**: Performance metrics and safety statistics

### 🔍 Safety Inspections
- **Scheduled Inspections**: Plan and assign safety inspections
- **Inspector Assignment**: Role-based inspector allocation
- **Inspection History**: Complete audit trail of all inspections
- **Status Tracking**: Scheduled, in-progress, completed, and cancelled states

### ⚠️ Violation Management
- **Automatic Detection**: AI-powered violation identification
- **Severity Levels**: Critical, high, medium, and low classification
- **Resolution Workflow**: Track violations from detection to resolution
- **Compliance Tracking**: Monitor PPE compliance rates over time

### 📊 Reports & Analytics
- **Safety Dashboards**: Real-time overview of site safety metrics
- **Custom Reports**: Generate reports by site, date range, or violation type
- **Trend Analysis**: Identify patterns in safety violations
- **Export Options**: PDF and Excel report generation

### 👥 User Management
- **Role-Based Access Control**: Admin, Site Manager, Safety Officer roles
- **JWT Authentication**: Secure token-based authentication
- **User Profiles**: Manage user information and permissions
- **Activity Logging**: Track user actions and system events

---

## 🚀 Quick Start

### Prerequisites

**Backend Requirements:**
- Python 3.11 or higher
- PostgreSQL 13 or higher
- pip (Python package manager)

**Frontend Requirements:**
- Node.js 18 or higher
- npm 9 or higher

### Installation

#### 1. Clone the Repository
```bash
git clone https://github.com/MuhammadAreebKhadim/construct_AI.git
cd construct_AI
```

#### 2. Backend Setup

```bash
# Navigate to backend directory
cd backend

# Install Python dependencies
pip install -r requirements.txt

# Configure environment variables
cp .env.example .env
# Edit .env with your database credentials and settings

# Run database migrations
alembic upgrade head

# Start the backend server
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

**Backend will be available at:** http://localhost:8000

#### 3. Frontend Setup

```bash
# Navigate to frontend directory (from project root)
cd frontend

# Install dependencies
npm install

# Start the development server
npm run dev
```

**Frontend will be available at:** http://localhost:5173

---

## 🔐 Default Login Credentials

After setting up the database, use these credentials to login:

| Role | Email | Password |
|------|-------|----------|
| **Admin** | admin@constructai.com | Admin@123 |
| **Site Manager** | manager@constructai.com | Manager@123 |
| **Safety Officer** | officer@constructai.com | Officer@123 |

> ⚠️ **Security Note**: Change these default passwords in production!

---

## 📁 Project Structure

```
construct_AI/
├── backend/                    # FastAPI backend
│   ├── alembic/               # Database migrations
│   │   └── versions/          # Migration scripts
│   ├── app/
│   │   ├── api/               # API routes
│   │   │   └── v1/            # API version 1 endpoints
│   │   ├── core/              # Core functionality (security, config)
│   │   ├── models/            # SQLAlchemy database models
│   │   ├── schemas/           # Pydantic schemas
│   │   ├── services/          # Business logic
│   │   ├── repositories/      # Data access layer
│   │   ├── config.py          # Application configuration
│   │   ├── database.py        # Database connection
│   │   └── main.py            # FastAPI application entry
│   ├── models/                # AI models (YOLOv8)
│   ├── uploads/               # Uploaded images
│   ├── media/                 # Static files
│   ├── requirements.txt       # Python dependencies
│   └── .env                   # Environment variables
│
├── frontend/                   # React frontend
│   ├── public/                # Static assets
│   ├── src/
│   │   ├── components/        # Reusable React components
│   │   │   ├── layout/        # Layout components
│   │   │   └── ui/            # UI components (shadcn/ui)
│   │   ├── hooks/             # Custom React hooks
│   │   ├── lib/               # Utilities and helpers
│   │   ├── pages/             # Page components
│   │   ├── App.tsx            # Main application component
│   │   └── main.tsx           # Application entry point
│   ├── index.html             # HTML template
│   ├── package.json           # Node dependencies
│   ├── tsconfig.json          # TypeScript configuration
│   └── vite.config.ts         # Vite configuration
│
├── .gitignore                 # Git ignore rules
├── README.md                  # This file
└── LICENSE                    # MIT License
```

---

## 🛠️ Technology Stack

### Backend
- **Framework**: FastAPI 0.168+
- **Database**: PostgreSQL with SQLAlchemy ORM
- **Authentication**: JWT (JSON Web Tokens)
- **AI Model**: YOLOv8s (Ultralytics)
- **Image Processing**: OpenCV, Pillow
- **API Documentation**: Swagger UI / ReDoc (auto-generated)

### Frontend
- **Framework**: React 18 with TypeScript
- **Build Tool**: Vite 5
- **Styling**: TailwindCSS 3
- **UI Components**: shadcn/ui
- **Routing**: React Router 6
- **HTTP Client**: Axios
- **Icons**: Lucide React

### Database Schema
- **Users**: User accounts and authentication
- **Construction Sites**: Site information and status
- **Inspections**: Safety inspection records
- **Detections**: AI detection results
- **Violations**: Safety violation records
- **Reports**: Generated reports and analytics

---

## 📚 API Documentation

Once the backend is running, access the interactive API documentation:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### Key API Endpoints

#### Authentication
```
POST   /api/v1/auth/login          # User login
GET    /api/v1/auth/me             # Get current user
POST   /api/v1/auth/logout         # User logout
```

#### Sites
```
GET    /api/v1/sites               # List all sites
POST   /api/v1/sites               # Create new site
GET    /api/v1/sites/{id}          # Get site details
PUT    /api/v1/sites/{id}          # Update site
DELETE /api/v1/sites/{id}          # Delete site
```

#### Inspections
```
GET    /api/v1/inspections         # List inspections
POST   /api/v1/inspections         # Create inspection
GET    /api/v1/inspections/{id}    # Get inspection details
PUT    /api/v1/inspections/{id}    # Update inspection
```

#### PPE Detection
```
POST   /api/v1/detections/upload   # Upload image for detection
GET    /api/v1/detections          # List all detections
GET    /api/v1/detections/{id}     # Get detection details
```

#### Violations
```
GET    /api/v1/violations          # List violations
GET    /api/v1/violations/{id}     # Get violation details
PATCH  /api/v1/violations/{id}/resolve  # Resolve violation
```

---

## 🤖 AI Model Information

### YOLOv8s PPE Detection Model

**Model Details:**
- **Architecture**: YOLOv8s (Small variant)
- **Parameters**: 11.1 million
- **Input Size**: 640×640 pixels
- **Format**: PyTorch (.pt)
- **Version**: v0.3

**Detectable Classes (14 total):**

| Category | Classes |
|----------|---------|
| **PPE Present** | person, hardhat, safety-vest, gloves, mask |
| **PPE Missing** | no-hardhat, no-safety-vest, no-gloves, no-mask |
| **PPE Incorrect** | hardhat-incorrect |
| **Objects** | safety-cone, machinery, vehicle, worker |

**Model Performance:**
- Overall mAP@50: ~46%
- Person detection: 100% recall
- Safety vest: 95.6% recall
- Hardhat: 67.8% recall
- Note: Glove detection requires improvement

> 📝 **Note**: The AI model is not included in this repository due to file size constraints. Download it separately and place it in `backend/models/construction-site-safety-hazards/`.

**Model Download:** [Link to model] (Add your model hosting link)

---

## 🔧 Configuration

### Backend Configuration (.env)

```env
# Database
DATABASE_URL=postgresql+psycopg2://user:password@localhost:5432/constructai_db

# JWT Authentication
SECRET_KEY=your-secret-key-here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# File Storage
UPLOAD_DIR=uploads
PROCESSED_DIR=processed
MAX_UPLOAD_SIZE=52428800  # 50MB

# AI Model
AI_MODEL_PATH=models
DETECTION_CONFIDENCE_THRESHOLD=0.5
PPE_CONFIDENCE_THRESHOLD=0.6

# Application
ENVIRONMENT=development
DEBUG=True
API_V1_PREFIX=/api/v1
```

### Frontend Configuration

The frontend connects to the backend API via the base URL defined in the code. Update if your backend runs on a different port or domain.

---

## 🧪 Testing

### Backend Tests
```bash
cd backend
pytest
```

### Frontend Tests
```bash
cd frontend
npm test
```

### Manual Testing
1. Start both backend and frontend servers
2. Open http://localhost:5173 in your browser
3. Login with default credentials
4. Upload a construction site image
5. View PPE detection results
6. Check violations and generate reports

---

## 📸 Screenshots

### Login Page
![Login](https://github.com/MuhammadAreebKhadim/construct_AI/blob/902bc4ff3c91af79866e37e42be97e9f5fe6085f/docs/Screenshot%202026-12-23%20150816.png)

### Dashboard
![Dashboard](https://github.com/MuhammadAreebKhadim/construct_AI/blob/902bc4ff3c91af79866e37e42be97e9f5fe6085f/docs/Screenshot%202026-12-23%20150906.png)

### PPE Detection
![Detection]([docs/screenshots/detection.png](https://github.com/MuhammadAreebKhadim/construct_AI/blob/902bc4ff3c91af79866e37e42be97e9f5fe6085f/docs/Screenshot%202026-12-23%20151042.png))

### Site Management
![Sites](https://github.com/MuhammadAreebKhadim/construct_AI/blob/902bc4ff3c91af79866e37e42be97e9f5fe6085f/docs/Screenshot%202026-12-23%20150938.png)

### Violations
![Violations](https://github.com/MuhammadAreebKhadim/construct_AI/blob/902bc4ff3c91af79866e37e42be97e9f5fe6085f/docs/Screenshot%202026-12-23%20151123.png)

---

## 🚢 Deployment

### Backend Deployment

#### Using Docker
```bash
cd backend
docker build -t constructai-backend .
docker run -p 8000:8000 constructai-backend
```

#### Manual Deployment
1. Set up Python environment on server
2. Install dependencies: `pip install -r requirements.txt`
3. Configure environment variables
4. Set up PostgreSQL database
5. Run migrations: `alembic upgrade head`
6. Start with production server: `gunicorn -w 4 -k uvicorn.workers.UvicornWorker app.main:app`

### Frontend Deployment

#### Build for Production
```bash
cd frontend
npm run build
```

The `dist/` folder contains the production build ready for deployment.

#### Deploy to Vercel/Netlify
```bash
# Vercel
vercel deploy

# Netlify
netlify deploy --prod
```

---

## 🤝 Contributing

We welcome contributions! Please follow these steps:

1. **Fork the repository**
2. **Create a feature branch**: `git checkout -b feature/AmazingFeature`
3. **Commit your changes**: `git commit -m 'Add some AmazingFeature'`
4. **Push to the branch**: `git push origin feature/AmazingFeature`
5. **Open a Pull Request**

### Coding Standards
- **Python**: Follow PEP 8 style guide
- **TypeScript/React**: Follow Airbnb style guide
- **Commits**: Use conventional commit messages
- **Documentation**: Update README for significant changes

---

## 🐛 Known Issues & Limitations

### Current Limitations
1. **Glove Detection**: Low recall (0%) - requires model improvement
2. **No-Hardhat Detection**: 18% recall - needs more training data
3. **Model Size**: Large model file not included in repo
4. **Real-time Processing**: Currently batch processing only

### Planned Improvements
- [ ] Improve glove detection accuracy
- [ ] Add real-time video stream processing
- [ ] Implement model retraining pipeline
- [ ] Add mobile app support
- [ ] Multi-language support
- [ ] Advanced analytics and reporting
- [ ] Integration with external safety systems

---

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 👥 Authors

**Muhammad Areeb Khadim**
- GitHub: [@MuhammadAreebKhadim](https://github.com/MuhammadAreebKhadim)
- Email: areeb@example.com

---

## 🙏 Acknowledgments

- **YOLOv8**: Ultralytics for the object detection model
- **FastAPI**: For the excellent Python web framework
- **React**: For the frontend framework
- **shadcn/ui**: For beautiful UI components
- **Construction Safety Community**: For domain knowledge and feedback

---

## 📞 Support

For support, email muhammadareeb1087@gmail.com or open an issue on GitHub.

---

## 🔗 Links

- **Documentation**: [Wiki](https://github.com/MuhammadAreebKhadim/construct_AI/wiki)
- **Issue Tracker**: [GitHub Issues](https://github.com/MuhammadAreebKhadim/construct_AI/issues)
- **Discussions**: [GitHub Discussions](https://github.com/MuhammadAreebKhadim/construct_AI/discussions)

---

## ⭐ Star History

[![Star History Chart](https://api.star-history.com/svg?repos=MuhammadAreebKhadim/construct_AI&type=Date)](https://star-history.com/#MuhammadAreebKhadim/construct_AI&Date)

---

**Made with ❤️ for Construction Site Safety**

