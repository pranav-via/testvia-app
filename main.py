"""
In-memory Web Task Manager
Simple FastAPI application for managing tasks with an HTML UI.

Note: Tasks are stored in-memory only and will reset on server restart.
"""

from datetime import datetime
from typing import Optional

from fastapi import FastAPI, Form, Request, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

# Initialize FastAPI app
app = FastAPI(title="Task Manager")

# Mount static files and templates
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


# Data Models
class Task(BaseModel):
    id: int
    title: str
    completed: bool
    created_at: datetime


# Global in-memory storage
tasks: list[Task] = []
next_id: int = 1


@app.get("/", response_class=HTMLResponse)
async def index(request: Request, filter: Optional[str] = "all"):
    """
    Render the main task manager page.
    
    Query params:
        filter: 'all' | 'active' | 'completed' (default: 'all')
    """
    # Filter tasks based on query parameter
    filtered_tasks = tasks
    if filter == "active":
        filtered_tasks = [t for t in tasks if not t.completed]
    elif filter == "completed":
        filtered_tasks = [t for t in tasks if t.completed]
    
    # Calculate task counts
    total_count = len(tasks)
    active_count = len([t for t in tasks if not t.completed])
    completed_count = len([t for t in tasks if t.completed])
    
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "tasks": filtered_tasks,
            "filter": filter,
            "total_count": total_count,
            "active_count": active_count,
            "completed_count": completed_count,
            "error": None,
        }
    )


@app.post("/tasks", response_class=HTMLResponse)
async def create_task(request: Request, title: str = Form(...)):
    """
    Create a new task.
    Returns the main page with all tasks.
    """
    global next_id
    
    # Validate title
    title = title.strip()
    if not title:
        filtered_tasks = tasks
        total_count = len(tasks)
        active_count = len([t for t in tasks if not t.completed])
        completed_count = len([t for t in tasks if t.completed])
        
        return templates.TemplateResponse(
            "index.html",
            {
                "request": request,
                "tasks": filtered_tasks,
                "filter": "all",
                "total_count": total_count,
                "active_count": active_count,
                "completed_count": completed_count,
                "error": "Task title cannot be empty",
            }
        )
    
    # Create new task
    new_task = Task(
        id=next_id,
        title=title,
        completed=False,
        created_at=datetime.now()
    )
    tasks.append(new_task)
    next_id += 1
    
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "tasks": tasks,
            "filter": "all",
            "total_count": len(tasks),
            "active_count": len([t for t in tasks if not t.completed]),
            "completed_count": len([t for t in tasks if t.completed]),
            "error": None,
        }
    )


@app.post("/tasks/{task_id}/toggle", response_class=HTMLResponse)
async def toggle_task(task_id: int, request: Request):
    """
    Toggle the completed status of a task.
    """
    for task in tasks:
        if task.id == task_id:
            task.completed = not task.completed
            break
    else:
        raise HTTPException(status_code=404, detail="Task not found")
    
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "tasks": tasks,
            "filter": "all",
            "total_count": len(tasks),
            "active_count": len([t for t in tasks if not t.completed]),
            "completed_count": len([t for t in tasks if t.completed]),
            "error": None,
        }
    )


@app.post("/tasks/{task_id}/edit", response_class=HTMLResponse)
async def edit_task(
    task_id: int,
    request: Request,
    title: str = Form(...),
    filter: Optional[str] = Form("all")
):
    """
    Update the title of a task.
    """
    # Validate title
    title = title.strip()
    if not title:
        # Apply filter
        filtered_tasks = tasks
        if filter == "active":
            filtered_tasks = [t for t in tasks if not t.completed]
        elif filter == "completed":
            filtered_tasks = [t for t in tasks if t.completed]
        
        return templates.TemplateResponse(
            "index.html",
            {
                "request": request,
                "tasks": filtered_tasks,
                "filter": filter,
                "total_count": len(tasks),
                "active_count": len([t for t in tasks if not t.completed]),
                "completed_count": len([t for t in tasks if t.completed]),
                "error": "Task title cannot be empty",
            }
        )
    
    for task in tasks:
        if task.id == task_id:
            task.title = title
            break
    else:
        raise HTTPException(status_code=404, detail="Task not found")
    
    # Apply filter
    filtered_tasks = tasks
    if filter == "active":
        filtered_tasks = [t for t in tasks if not t.completed]
    elif filter == "completed":
        filtered_tasks = [t for t in tasks if t.completed]
    
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "tasks": filtered_tasks,
            "filter": filter,
            "total_count": len(tasks),
            "active_count": len([t for t in tasks if not t.completed]),
            "completed_count": len([t for t in tasks if t.completed]),
            "error": None,
        }
    )


@app.post("/tasks/{task_id}/delete", response_class=HTMLResponse)
async def delete_task(
    task_id: int,
    request: Request,
    filter: Optional[str] = Form("all")
):
    """
    Delete a task.
    """
    global tasks
    tasks = [t for t in tasks if t.id != task_id]
    
    # Apply filter
    filtered_tasks = tasks
    if filter == "active":
        filtered_tasks = [t for t in tasks if not t.completed]
    elif filter == "completed":
        filtered_tasks = [t for t in tasks if t.completed]
    
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "tasks": filtered_tasks,
            "filter": filter,
            "total_count": len(tasks),
            "active_count": len([t for t in tasks if not t.completed]),
            "completed_count": len([t for t in tasks if t.completed]),
            "error": None,
        }
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000, reload=True)