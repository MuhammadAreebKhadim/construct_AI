# ConstructAI Frontend

React + TypeScript frontend for ConstructAI - AI-Powered Construction Site Safety & Risk Management Platform.

## Technology Stack

- **Framework**: React 18
- **Build Tool**: Vite
- **Language**: TypeScript
- **Styling**: Tailwind CSS
- **UI Components**: shadcn/ui
- **Routing**: React Router v6
- **HTTP Client**: Axios
- **Charts**: Recharts
- **Icons**: Lucide React

## Project Structure

```
frontend/
├── public/               # Static assets
├── src/
│   ├── components/
│   │   ├── ui/          # shadcn/ui components
│   │   └── layout/      # Layout components
│   ├── hooks/           # Custom React hooks
│   ├── pages/           # Page components
│   ├── services/        # API services
│   ├── types/           # TypeScript types
│   ├── utils/           # Utility functions
│   ├── App.tsx          # Main App component
│   ├── main.tsx         # Entry point
│   └── index.css        # Global styles
├── .env.example         # Environment variables template
├── package.json         # Dependencies
├── tsconfig.json        # TypeScript configuration
├── vite.config.ts       # Vite configuration
└── README.md
```

## Setup Instructions

### Prerequisites

- Node.js 18 or higher
- npm or yarn

### Installation

1. **Install dependencies**:
   ```bash
   npm install
   ```

2. **Configure environment**:
   
   Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```
   
   Update the API URL if needed:
   ```
   VITE_API_URL=http://localhost:8000/api/v1
   ```

3. **Start the development server**:
   ```bash
   npm run dev
   ```

   The app will be available at http://localhost:5173

4. **Build for production**:
   ```bash
   npm run build
   ```

5. **Preview production build**:
   ```bash
   npm run preview
   ```

## Features (Milestone 1)

✅ Completed:
- Professional UI with Tailwind CSS and shadcn/ui
- Authentication (Login/Logout)
- Protected routes
- Responsive layout with sidebar navigation
- Dashboard with stats cards
- JWT token management
- User context and auth hooks
- Axios API client with interceptors

## Default Login Credentials

After seeding the backend database:

| Email | Password | Role |
|-------|----------|------|
| admin@constructai.com | Admin@123 | Admin |
| manager@constructai.com | Manager@123 | Site Manager |
| officer@constructai.com | Officer@123 | Safety Officer |

## Development

### Adding New Pages

1. Create component in `src/pages/`
2. Add route in `src/App.tsx`
3. Add navigation item in `src/components/layout/Sidebar.tsx`

### Adding New UI Components

shadcn/ui components are already included in `src/components/ui/`. To add more:

1. Copy component from [shadcn/ui](https://ui.shadcn.com/)
2. Place in `src/components/ui/`
3. Import and use

### API Integration

API services are in `src/services/`. Example:

```typescript
import { apiClient } from '@/services/api';

export const myService = {
  async getData() {
    const response = await apiClient.get('/endpoint');
    return response.data;
  }
};
```

## Milestone 1 Status

✅ Completed:
- Project setup with Vite + React + TypeScript
- Tailwind CSS configuration
- shadcn/ui components integration
- Authentication system
- Layout (Sidebar + Header)
- Dashboard page
- Placeholder pages for future features
- Protected routing
- API client with interceptors

## Next Steps (Milestone 2)

- Construction site management UI
- Inspection creation and management
- File upload interface
- Site details page
- Inspection list and filtering
