from __future__ import annotations

import json
import urllib.parse
import urllib.request
from collections.abc import Iterator

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from langchain_groq import ChatGroq

from .config import CHAT_HISTORY_EXCHANGES, GROQ_MODEL
from . import repositories

SYSTEM_PROMPT = """You are a helpful personal task assistant. Use the task tools for any request to create,
list, update, complete, or delete a task. Never claim an action succeeded without using a tool. Ask for missing
details; reminders and events require a precise scheduled_at ISO-8601 date/time. Keep responses concise."""

def _json(value: object) -> str:
    return json.dumps(value, default=str)

def task_tools(user_id: int):
    @tool
    def list_my_tasks(status: str | None = None, scope: str | None = None) -> str:
        """List the current user's tasks. scope can be this_week or upcoming; status is pending or completed."""
        return _json(repositories.list_tasks(user_id, status, scope))

    @tool
    def create_my_task(title: str, task_type: str = "todo", description: str | None = None, scheduled_at: str | None = None) -> str:
        """Create a task. task_type must be todo, reminder, or event. scheduled_at is required for reminder/event in ISO-8601 format."""
        if task_type not in {"todo", "reminder", "event"}:
            return "Error: task_type must be todo, reminder, or event."
        if task_type != "todo" and not scheduled_at:
            return "Error: reminders and events require scheduled_at."
        return _json(repositories.create_task({"user_id": user_id, "title": title, "description": description, "task_type": task_type, "scheduled_at": scheduled_at}))

    @tool
    def complete_my_task(task_id: int) -> str:
        """Mark one of the current user's tasks as completed."""
        result = repositories.update_task(task_id, user_id, {"status": "completed"})
        return _json(result) if result else "Error: task not found."

    @tool
    def delete_my_task(task_id: int) -> str:
        """Permanently delete one of the current user's tasks."""
        return "Task deleted." if repositories.delete_task(task_id, user_id) else "Error: task not found."

    @tool
    def weather_for_location(location: str) -> str:
        """Get current weather for a city/location. Use when weather matters for task planning."""
        try:
            query = urllib.parse.urlencode({"name": location, "count": 1, "language": "en", "format": "json"})
            with urllib.request.urlopen(f"https://geocoding-api.open-meteo.com/v1/search?{query}", timeout=8) as response:
                place = json.load(response).get("results", [None])[0]
            if not place: return "No matching location found."
            forecast = urllib.parse.urlencode({"latitude": place["latitude"], "longitude": place["longitude"], "current": "temperature_2m,apparent_temperature,precipitation,weather_code"})
            with urllib.request.urlopen(f"https://api.open-meteo.com/v1/forecast?{forecast}", timeout=8) as response:
                data = json.load(response)
            return _json({"location": place["name"], "country": place.get("country"), "current": data["current"]})
        except Exception as exc:
            return f"Weather lookup failed: {exc}"
    return [list_my_tasks, create_my_task, complete_my_task, delete_my_task, weather_for_location]

def stream_reply(user_id: int, user_message: str) -> Iterator[str]:
    history = repositories.recent_messages(user_id, limit=CHAT_HISTORY_EXCHANGES * 2)
    messages = [SystemMessage(SYSTEM_PROMPT)] + [HumanMessage(m["content"]) if m["role"] == "user" else AIMessage(m["content"]) for m in history]
    messages.append(HumanMessage(user_message))
    repositories.add_message(user_id, "user", user_message)
    model = ChatGroq(model=GROQ_MODEL, temperature=0.2).bind_tools(task_tools(user_id))
    response = model.invoke(messages)
    while getattr(response, "tool_calls", None):
        messages.append(response)
        tools_by_name = {item.name: item for item in task_tools(user_id)}
        for call in response.tool_calls:
            result = tools_by_name[call["name"]].invoke(call["args"])
            messages.append(ToolMessage(content=str(result), tool_call_id=call["id"]))
        response = model.invoke(messages)
    # Stream the final natural-language answer after any required tool work.
    final_messages = messages + [response] if response.content else messages
    text = ""
    for chunk in ChatGroq(model=GROQ_MODEL, temperature=0.2).stream(final_messages):
        token = chunk.content if isinstance(chunk.content, str) else ""
        if token:
            text += token
            yield token
    if not text:
        text = str(response.content)
        yield text
    repositories.add_message(user_id, "assistant", text)
