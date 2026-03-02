# Task Manager

A simple, in-memory web task manager built with FastAPI and a clean HTML UI.

## Features

- ✅ Add new tasks
- ✅ Mark tasks as complete
- ✅ Edit task titles
- ✅ Delete tasks with confirmation
- ✅ Filter tasks by: All / Active / Completed
- ✅ Live task count display
- ✅ Clean, responsive UI with dark mode styling

## Setup

1. Create a virtual environment:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Run the server:
   ```bash
   uvicorn main:app --reload
   ```

4. Open your browser:
   ```
   http://127.0.0.1:8000/
   ```

## Usage

- **Add a task**: Type in the input field and click "Add Task"
- **Complete a task**: Click the circular button next to a task
- **Edit a task**: Use the edit field next to an active task (visible only for incomplete tasks)
- **Delete a task**: Click the ✕ button (requires confirmation)
- **Filter tasks**: Use the All / Active / Completed links at the top

## Limitations

⚠️ **In-memory storage only**: All tasks are stored in memory and will be reset when the server restarts. This is a simple demonstration app without database persistence.

## Tech Stack

- **FastAPI**: Modern, fast web framework
- **Jinja2**: Template rendering
- **Uvicorn**: ASGI server
- **Vanilla CSS**: No frameworks required

## License

MIT