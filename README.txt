BRAINORA AI - SETUP GUIDE
=========================

1. Extract the BrainoraAI_FullProject folder.
2. Open that folder in VS Code.
3. Open VS Code Terminal.
4. Run:

   cd backend
   python -m venv venv

5. Activate the virtual environment on Windows PowerShell:

   .\venv\Scripts\Activate.ps1

   If activation is blocked, use Command Prompt:
   venv\Scripts\activate.bat

6. Install packages:

   pip install -r requirements.txt

7. Create database tables:

   python init_db.py

8. Optional: insert five DEMO students:

   python seed_data.py

   Demo password for each account: DemoPass123
   Example demo login: arun.demo@example.com

9. Start the website and backend:

   python app.py

10. Open this address in Chrome:

    http://127.0.0.1:5000

IMPORTANT:
- Keep the terminal running while using the website.
- Open the website through http://127.0.0.1:5000, NOT by double-clicking index.html.
- Database is automatically stored at backend/brainora.db.
- Never upload backend/.env or share your API key.
- AI routes require a valid OpenAI API key, an available model and API credits.
- To enable AI, copy backend/.env.example to backend/.env and fill in
  OPENAI_API_KEY and OPENAI_MODEL with values valid for your API account.
- ChatGPT subscription and API billing are separate. Do not add billing without
  permission from a parent/guardian.
- PDF page currently extracts text from PDFs. It does not yet create an AI summary.
- This is a learning/demo project. Add production security, HTTPS, CSRF protection,
  stronger secret management and deployment configuration before public deployment.
