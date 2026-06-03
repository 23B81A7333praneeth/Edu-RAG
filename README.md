# EduRAG: Role-Based AI Assistant for Educational Institutions

A fully working Streamlit-based role-aware RAG chatbot system.

## Setup Instructions

1. **Install Requirements:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure Environment Variable:**
   Create a `.env` file in the root directory and add your Grok (xAI) API key:
   ```env
   XAI_API_KEY=your_xai_api_key_here
   ```

3. **Run the Application:**
   ```bash
   streamlit run app.py
   ```

## Roles Configuration
- **Student**: Can only ask questions against uploaded documents.
- **Teacher**: Can ask questions.
- **Admin**: Can ask questions, upload new PDF documents, and clear the database vectors.
