# StudySphere — AI Study Planner..  

## Requirements
- Python 3.10+
- Ollama (optional for AI-generated quizzes and note summaries)
- Model: `llama3.2`

## Windows PowerShell setup
```powershell
cd "$env:USERPROFILE\Downloads\StudySphere_Complete_Refined"
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:OLLAMA_URL="http://localhost:11434"
$env:OLLAMA_MODEL="llama3.2"
python app.py
```
https://ai-study-planner-and-quiz-generation2-1.onrender.com/quiz

Keep Ollama running in the background. Do not run `ollama serve` if Ollama is already listening on port 11434.

## Existing database
Copy your previous `studysphere.db` into this folder before the first launch if you want to keep accounts, subjects and timetable entries. Back up the database first. The app adds compatible columns/tables when needed. Reset Progress only clears the signed-in user's study sessions, quiz scores and seen-question history; it does not delete accounts, subjects or timetable entries.
