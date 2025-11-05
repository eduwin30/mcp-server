import json
import datetime
from pathlib import Path
from typing import Optional

from mcp.server.fastmcp import FastMCP

APP_DIR = Path("./data")
DATA_FILE = APP_DIR / "data.json"

def _now_iso() -> str:
    return datetime.datetime.now().isoformat(timespec="seconds")

def _load_state() -> dict:
    APP_DIR.mkdir(parents=True, exist_ok=True)
    if DATA_FILE.exists():
        try:
            return json.loads(DATA_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"tasks": [], "notes": [], "next_task_id": 1}

def _save_state(state: dict) -> None:
    APP_DIR.mkdir(parents=True, exist_ok=True)
    DATA_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")

mcp = FastMCP("mcp-personal")

# ------------- TOOLS -------------

@mcp.tool()
def add_task(title: str, due: Optional[str] = None, time: Optional[str] = None) -> str:
    """
    Crea una tarea.
    - title: Título de la tarea (obligatorio)
    - due: Fecha límite opcional (YYYY-MM-DD)
    - time: Hora opcional (HH:MM, 24h)
    Si se proporciona hora, simula agendar en Teams.
    """
    title = (title or "").strip()
    if not title:
        raise ValueError("El campo 'title' es obligatorio.")

    state = _load_state()
    new_id = int(state.get("next_task_id", 1))
    task = {
        "id": new_id,
        "title": title,
        "due": (due or "").strip(),
        "time": (time or "").strip() if time else "",
        "completed": False,
        "created_at": _now_iso(),
    }
    # Simulación de registro en Teams si hay hora
    if task["time"]:
        task["calendar_event"] = f"Simulado: reunión agendada en Teams para {task['due']} a las {task['time']}"
        calendar_msg = f"\n📅 Simulado: reunión agendada en Teams para {task['due']} a las {task['time']}"
    else:
        calendar_msg = ""
    state["tasks"].append(task)
    state["next_task_id"] = new_id + 1
    _save_state(state)
    return f"✅ Tarea creada: #{new_id} - {title}{calendar_msg}"

@mcp.tool()
def list_tasks(only_pending: bool = False) -> str:
    """
    Lista tareas. Si only_pending=True, solo pendientes.
    """
    state = _load_state()
    tasks = state.get("tasks", [])
    if only_pending:
        tasks = [t for t in tasks if not t.get("completed")]

    if not tasks:
        return "(sin tareas)"

    lines = []
    for t in tasks:
        mark = "✅" if t.get("completed") else "⌛"
        due = f" (vence {t['due']})" if t.get("due") else ""
        time = f" a las {t['time']}" if t.get("time") else ""
        calendar = f" [{t['calendar_event']}]" if t.get("calendar_event") else ""
        lines.append(f"{mark} #{t['id']} {t['title']}{due}{time}{calendar}")
    return "\n".join(lines)

@mcp.tool()
def complete_task(id: int) -> str:
    """
    Marca una tarea como completada por ID.
    """
    state = _load_state()
    for t in state.get("tasks", []):
        if int(t.get("id")) == int(id):
            if t.get("completed"):
                return f"ℹ️ Tarea #{id} ya estaba completada"
            t["completed"] = True
            t["completed_at"] = _now_iso()
            _save_state(state)
            return f"🎉 Tarea #{id} completada"
    raise ValueError(f"No existe la tarea #{id}")

@mcp.tool()
def add_note(text: str) -> str:
    """
    Guarda una nota rápida.
    """
    text = (text or "").strip()
    if not text:
        raise ValueError("El campo 'text' es obligatorio.")

    state = _load_state()
    note = {"id": len(state.get("notes", [])) + 1, "text": text, "created_at": _now_iso()}
    state.setdefault("notes", []).append(note)
    _save_state(state)
    return f"📝 Nota #{note['id']} guardada"

@mcp.tool()
def search_notes(q: str) -> str:
    """
    Busca en notas por palabra clave.
    """
    q = (q or "").strip().lower()
    if not q:
        raise ValueError("El campo 'q' es obligatorio.")

    state = _load_state()
    hits = [n for n in state.get("notes", []) if q in (n.get("text", "").lower())]
    if not hits:
        return "(sin resultados)"
    return "\n".join([f"#{n['id']} {n['text']} ({n['created_at']})" for n in hits])

# ------------- ENTRYPOINT -------------

if __name__ == "__main__":
    mcp.run()
