ConstructAI
Construction Site Safety and Risk Management Platform

ConstructAI is a construction-site safety platform designed to support
site monitoring, PPE review, safety inspections, and violation
management. Its AI-assisted detection workflow uses computer vision to
identify people, selected personal protective equipment (PPE), and
construction machinery in images.
Project status: Active development. The AI model described in this
README is an experimental training build, not a validated production
safety system. Detection results require human review.

<!--
SCREENSHOT: Replace the path below with your main dashboard screenshot.
Suggested file: docs/images/dashboard.png
-->

Contents
- Overview
- Current capabilities
- AI detection
- Technology stack
- Repository structure
- Requirements
- Local setup
- Configuration
- Using the application
- API documentation
- Model training and evaluation
- Screenshots
- Known limitations and next
  steps
- Security notes
- Contributing
- License
Overview
Construction sites contain changing work areas, equipment, and safety
conditions. ConstructAI aims to bring relevant site information into one
application and provide an AI-assisted workflow for reviewing potential
PPE issues.

The platform is intended to help authorized users:
- Manage construction-site records.
- Organize and track safety inspections.
- Submit images for AI-assisted PPE detection.
- Review potential safety concerns and their supporting evidence.
- Record, assign, and follow up on safety violations.
- View site-level safety information and reports.
AI output is decision support only. It must not be treated as a final
compliance decision without an appropriate human review.
Current capabilities
The application is being developed around the following modules.
Availability may vary by the current branch and implementation status.
  Module                              Purpose
  Authentication and roles            Sign-in and role-based access for
administrators, site managers, and
safety officers

  Site management                     Maintain construction-site details
and status

  Inspections                         Create and track safety inspection
records

  AI detection                        Submit images and review model
predictions

  Violation management                Record and track potential issues
through a review and resolution
workflow
Reports and analytics               Present site and safety information
for monitoring
<!--
SCREENSHOT: Add a screenshot of the site overview or dashboard.
![Site dashboard](docs/images/dashboard.png)
-->
<!--
SCREENSHOT: Add a screenshot of the site management page.
![Site management](docs/images/sites.png)
-->
AI detection
Model and dataset status
ConstructAI is currently experimenting with a custom YOLOv8s
object-detection model trained on a combined construction and PPE
dataset.

The current experimental training configuration uses:
- Model family: YOLOv8s
- Input image size: 640 × 640
- Framework: Ultralytics and PyTorch
- Experimental class count: 13
- Initial training target: 25 epochs
The training run completed 10 epochs before the available GPU session
ended during epoch 11. This is an interrupted experiment, not a
completed training run. Checkpoints should be inspected before resuming.
Experimental detection classes
The current 13-class experiment uses these labels:
ID Class

 0 person
 1 hardhat
 2 no-hardhat
 3 safety-vest
 4 no-safety-vest
 5 gloves
 6 safety-shoes
 7 excavator
 8 wheel-loader
 9 dump-truck
10 goggles
11 no-goggles
12 no-gloves
A future target schema may include no-mask, but that class is not part
of the current 13-class experiment because suitable annotated training
data has not yet been established. Do not describe it as a currently
supported model class.
Important interpretation and review policy
- A detected PPE item is a model prediction, not proof that a worker
  is fully compliant.
- Failure to detect an item does not by itself prove that the item is
  absent.
- Occlusion, image quality, camera angle, lighting, and confidence
  thresholds can affect predictions.
- Use an uncertain / needs review outcome when the evidence is
  incomplete or ambiguous.
- Mark a case compliant only when there is positive evidence for
  every required item.
- A potential violation should be confirmed by an authorized reviewer
  before it is treated as a confirmed non-compliance record.
Store the original image and prediction details where supported,
including confidence values and model version. Keep reviewer decisions
separate from raw model output.
<!--
SCREENSHOT: Add a detection result screenshot showing an image, predicted boxes,
class labels, confidence values, and the review status.
![AI detection result](docs/images/detection-result.png)
-->
Technology stack
  Layer                      Technologies
  Frontend                   React, TypeScript, Vite
UI and styling             Tailwind CSS, shadcn/ui, Lucide React
Routing and API requests   React Router, Axios
Backend                    Python, FastAPI, Pydantic
Database                   PostgreSQL, SQLAlchemy, Alembic
Authentication             JWT-based authentication
Computer vision            Ultralytics YOLO, PyTorch, OpenCV, Pillow
API reference              FastAPI Swagger UI and ReDoc

Versions should be confirmed against the project's dependency files
before release.
Repository structure
The following is the intended high-level structure. Adjust it if the
actual repository differs.
construct_AI/
├── backend/
│   ├── alembic/
│   │   └── versions/
│   ├── app/
│   │   ├── api/
│   │   │   └── v1/
│   │   ├── core/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── repositories/
│   │   ├── config.py
│   │   ├── database.py
│   │   └── main.py
│   ├── models/
│   ├── uploads/
│   ├── media/
│   └── requirements.txt
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── components/
│   │   ├── hooks/
│   │   ├── lib/
│   │   ├── pages/
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── package.json
│   └── vite.config.ts
├── docs/
│   └── images/
├── .gitignore
├── README.md
└── LICENSE
Requirements
Install the following before setting up the project:
- Python 3.11 or later
- Node.js 18 or later
- npm 9 or later
- PostgreSQL 13 or later
- Git
Use the versions specified in the repository's dependency and
configuration files if they differ.
Local setup
1. Clone the repository
git clone https://github.com/MuhammadAreebKhadim/construct_AI.git
cd construct_AI
2. Set up the backend
cd backend

python -m venv .venv
Activate the environment:

Windows PowerShell
.venv\Scripts\Activate.ps1
macOS / Linux
source .venv/bin/activate
Install dependencies:
python -m pip install --upgrade pip
pip install -r requirements.txt
Create the environment file:
# Windows PowerShell
Copy-Item .env.example .env

# macOS / Linux
cp .env.example .env
If .env.example is not present in the repository, create .env using
the configuration section below and the settings expected by the
backend.

Update the database connection and other required values in .env.
Create the PostgreSQL database before running migrations.

Run migrations:
alembic upgrade head
Start the API:
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
Backend address: http://127.0.0.1:8000
3. Set up the frontend
Open a second terminal from the project root:
cd frontend
npm install
npm run dev
Frontend address: http://localhost:5173

If the frontend uses a different API base URL, configure it using the
environment variable or setting expected by the current frontend
implementation.
Configuration
Example backend environment values:
DATABASE_URL=postgresql+psycopg2://USER:PASSWORD@localhost:5432/constructai_db

SECRET_KEY=replace-with-a-long-random-secret
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

UPLOAD_DIR=uploads
PROCESSED_DIR=processed
MAX_UPLOAD_SIZE=52428800

AI_MODEL_PATH=models
DETECTION_CONFIDENCE_THRESHOLD=0.5
PPE_CONFIDENCE_THRESHOLD=0.6

ENVIRONMENT=development
DEBUG=True
API_V1_PREFIX=/api/v1
These are example values, not a guarantee that every variable is
currently read by the application. Check the backend configuration
module before using them. Never commit real passwords, tokens, or
production secrets.
Using the application
A typical development workflow is:
1. Start PostgreSQL.
2. Start the FastAPI backend.
3. Start the React frontend.
4. Sign in with an account configured in the local database.
5. Open the relevant site or inspection module.
6. Submit an image through the detection workflow, if enabled.
7. Review the predictions and supporting image.
8. Record a confirmed decision only after human review.
Development login accounts
If the database seed process creates demo accounts, document those
credentials here for local development only. Do not publish real
credentials or reuse demo passwords in a deployed environment.

  Role             Email                    Password
  Administrator    Set by local seed data   Set by local seed data
Site Manager     Set by local seed data   Set by local seed data
Safety Officer   Set by local seed data   Set by local seed data
API documentation
When the backend is running, FastAPI normally provides interactive
documentation at:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
The available endpoints depend on the current backend implementation.
Use the generated API documentation as the source of truth rather than
relying on a manually maintained endpoint list.
Model training and evaluation
Training data and model checkpoints are maintained separately from the
application source repository because datasets and model weights can be
large.

Before reporting model performance:
- Evaluate on a held-out test set that was not used for training or
  model selection.
- Check class-wise precision, recall, mAP@50, and mAP@50--95.
- Inspect false positives and false negatives for each class.
- Check for duplicate images and video-frame leakage across splits.
- Verify class mappings and annotation quality.
- Record the dataset version, training configuration, checkpoint, and
  evaluation date.
Do not use preliminary validation metrics as final performance claims.
Add a model download link only after a specific checkpoint has been
selected, evaluated, and made available.
Screenshots
Create the folder docs/images/ and place your screenshots there. Use
clear, consistent filenames. Replace the image paths below with your
actual filenames.
<!--
Replace each placeholder filename with your own screenshot.
You can add or remove screenshot sections as the interface changes.
-->
Login

Main dashboard

PPE detection

Site management

Inspection management

Violation review

Known limitations and next steps
Current development considerations:
- The custom 13-class model is an interrupted experimental training
  run and requires further training and evaluation.
- The target no-mask class is not included in the current
  experiment.
- Dataset annotation consistency, duplicate images, and split leakage
  need continued auditing.
- Detection performance may vary by class and site conditions.
- AI predictions require human review; the system should not make
  final safety-compliance decisions autonomously.
- Real-time video processing should only be described as available
  once it has been implemented and tested.
- Model versioning, reviewer audit history, and reliable evidence
  retention should be verified in the application.
Potential next steps:
- Complete and evaluate the current model experiment.
- Improve weak classes using reviewed, representative annotations.
- Add a repeatable model evaluation and versioning process.
- Strengthen the human review and audit workflow.
- Test image upload, inference, storage, and error handling end to
  end.
- Validate reporting and role permissions.
- Document installation and database initialization from a clean
  environment.
Security notes
- Keep .env out of version control.
- Replace development secrets before any shared or deployed use.
- Do not expose demo credentials publicly as production credentials.
- Apply appropriate access controls to uploaded construction-site
  images and user records.
- Validate file type and file size on the backend.
- Restrict administrative actions to authorized roles.
- Keep audit records for reviewer decisions and changes where
  supported.
Contributing
Contributions and issue reports are welcome.
1. Fork the repository.
2. Create a feature branch:
   git checkout -b feature/short-description
3. Make and test your changes.
4. Commit with a clear message:
   git commit -m "Add short description"
5. Push the branch and open a pull request.
Please include relevant screenshots for user-interface changes and
update the documentation when behavior or setup instructions change.
License
The repository currently identifies the project as MIT-licensed. Confirm
that the LICENSE file contains the MIT License text before
distributing the project under that license.
Project author
Muhammad Areeb Khadim

GitHub: @MuhammadAreebKhadim

For questions or bug reports, open an issue in the repository.
