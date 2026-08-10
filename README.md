# Sentinel

Sentinel is an early warning system designed to identify and support students at risk of dropping out. It uses historical and real-time data, such as attendance, academic performance, and fee payment status, to provide actionable insights for educators, counselors, and administrators.

## Project Structure

The repository is divided into two main components:

- `frontend/`: A React-based web application built with Vite and Tailwind CSS.
- `backend/`: A FastAPI application that handles data processing, API endpoints, and machine learning models.

## Setup Instructions

### Prerequisites

- Node.js (v18 or higher recommended)
- Python 3.9+
- Supabase account (for database hosting)

### Backend Setup

1. Navigate to the backend directory:
   cd backend

2. Create a virtual environment and activate it:
   python -m venv venv
   source venv/bin/activate  # On Windows use `venv\Scripts\activate`

3. Install the dependencies:
   pip install -r requirements.txt

4. Configure the environment variables. Create a `.env` file in the `backend/` directory:
   SUPABASE_URL=your_supabase_url
   SUPABASE_KEY=your_supabase_anon_key
   SECRET_KEY=your_jwt_secret_key

5. Start the FastAPI server:
   uvicorn app.main:app --reload

The backend API will be available at http://localhost:8000.

### Frontend Setup

1. Navigate to the frontend directory:
   cd frontend

2. Install the dependencies:
   npm install

3. Configure the environment variables. Create a `.env` file in the `frontend/` directory (you can copy `.env.example`):
   VITE_API_URL=http://localhost:8000
   VITE_SUPABASE_URL=your_supabase_url
   VITE_SUPABASE_ANON_KEY=your_supabase_anon_key

4. Start the development server:
   npm run dev

The frontend application will be accessible at http://localhost:5173.

## Features

- Predictive Modeling: Uses a Random Forest classifier to generate risk scores based on student data.
- Dashboard & Reporting: Clear visualization of attendance trends, academic performance, and risk factors.
- Intervention Tracking: Allows staff to log counseling sessions, meetings, and financial aid support.
- Data Integration: Supports manual data entry and CSV uploads for batch processing.

## License

This project is licensed under the MIT License.
