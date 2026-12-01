import os, json, threading, time, uuid
from collections import deque
from flask import Flask, render_template, request, jsonify
from google import genai

app = Flask(__name__)
API_KEY = os.environ.get("GEMINI_API_KEY")
MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
client = genai.Client(api_key=API_KEY) if API_KEY else None

DATA_DIR = os.environ.get("DATA_DIR", "data")
os.makedirs(DATA_DIR, exist_ok=True)
STATE_FILE = os.path.join(DATA_DIR, "state.json")

lock = threading.Lock()
state = {
    "running": False, "turn": 0, "last_event_id": 0,
    "events": [], "interventions": [], "memory": [],
    "next_speaker": "Aurora", "status": "Parado"
}
stop_flag = threading.Event()
worker = None

def load_state():
    global state
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            loaded = json.load(f)
        state.update(loaded)
    except (FileNotFoundError, json.JSONDecodeError):
        pass

def save_state():
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)

load_state()

def prompt_for(name):
    path = os.path.join("personagens", "aurora.txt" if name == "Aurora" else "icaro.txt")
    with open(path, encoding="utf-8") as f:
        return f.read()

def recent_context():
    # Keep recent history short for latency and cost.
    return state["events"][-18:]

def call_ai(name, context, intervention=None):
    if not client:
        return "A API ainda não foi configurada. Configure GEMINI_API_KEY no serviço."
    role_prompt = prompt_for(name)
    context_text = "\n".join(f'{e["speaker"]}: {e["text"]}' for e in context)
    if intervention:
        context_text += "\n\nINTERVENÇÃO DO PÚBLICO: " + intervention
    prompt = f"""{role_prompt}

CONTEXTO RECENTE DA HISTÓRIA:
{context_text}

Agora é seu turno. Responda em português brasileiro, de maneira breve (1 a 3 frases),
natural e em personagem. Não descreva ações técnicas nem diga que está lendo um prompt.
Se o público fez uma afirmação, trate-a como alegação dentro da ficção, não como fato confirmado.
"""
    try:
        response = client.models.generate_content(model=MODEL, contents=prompt)
        return (response.text or "").strip()
    except Exception as exc:
        return f"Estou com dificuldade para responder agora. (Erro da API: {exc})"

def add_event(speaker, text, kind="dialogue"):
    with lock:
        state["last_event_id"] += 1
        event = {"id": state["last_event_id"], "speaker": speaker,
                 "text": text, "kind": kind, "time": time.time()}
        state["events"].append(event)
        if kind == "intervention":
            state["memory"].append(text)
        save_state()
        return event

def run_loop():
    while not stop_flag.is_set():
        with lock:
            if not state["running"]:
                break
            interventions = state["interventions"]
            intervention = interventions.pop(0) if interventions else None
            speaker = state["next_speaker"]
            context = list(state["events"][-18:])
            save_state()
        # When a visitor interrupts, Aurora/Ícaro gets the first chance to react.
        if intervention:
            add_event("Público", intervention, "intervention")
            context = recent_context()
        answer = call_ai(speaker, context, intervention)
        if stop_flag.is_set():
            break
        add_event(speaker, answer)
        with lock:
            state["next_speaker"] = "Ícaro" if speaker == "Aurora" else "Aurora"
            state["turn"] += 1
            state["status"] = f"Última fala: {speaker}"
            save_state()
        # Slow pacing, with queue checked before next generation.
        for _ in range(12):
            if stop_flag.is_set():
                break
            time.sleep(0.5)
    with lock:
        state["running"] = False
        state["status"] = "Parado"
        save_state()

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/aurora")
def aurora():
    return render_template("phone.html", character="Aurora")

@app.route("/icaro")
def icaro():
    return render_template("phone.html", character="Ícaro")

@app.route("/api/status")
def status():
    with lock:
        return jsonify({"running": state["running"], "status": state["status"],
                        "last_event_id": state["last_event_id"], "turn": state["turn"]})

@app.route("/api/events")
def events():
    since = int(request.args.get("since", "0"))
    with lock:
        out = [e for e in state["events"] if e["id"] > since]
        return jsonify(out)

@app.route("/api/intervene", methods=["POST"])
def intervene():
    text = (request.json or {}).get("text", "").strip()
    if not text:
        return jsonify({"error": "Digite ou fale uma intervenção."}), 400
    with lock:
        if len(state["interventions"]) >= 12:
            return jsonify({"error": "Fila de intervenções cheia. Aguarde um pouco."}), 429
        state["interventions"].append(text[:500])
        state["status"] = "Intervenção recebida"
        save_state()
    return jsonify({"ok": True})

@app.route("/api/start", methods=["POST"])
def start():
    global worker
    with lock:
        if state["running"]:
            return jsonify({"ok": True, "message": "Já está em execução."})
        state["running"] = True
        state["status"] = "Conversa iniciada"
        state["next_speaker"] = "Aurora"
        save_state()
    stop_flag.clear()
    worker = threading.Thread(target=run_loop, daemon=True)
    worker.start()
    return jsonify({"ok": True})

@app.route("/api/stop", methods=["POST"])
def stop():
    stop_flag.set()
    with lock:
        state["running"] = False
        state["status"] = "Parando"
        save_state()
    return jsonify({"ok": True})

@app.route("/api/reset", methods=["POST"])
def reset():
    stop_flag.set()
    with lock:
        state.update({"running": False, "turn": 0, "last_event_id": 0,
                      "events": [], "interventions": [], "memory": [],
                      "next_speaker": "Aurora", "status": "Reiniciado"})
        save_state()
    return jsonify({"ok": True})

@app.route("/api/queue")
def queue():
    with lock:
        return jsonify({"count": len(state["interventions"])})

if __name__ == "__main__":
    # Set FLASK_PORT if hosting platform provides it.
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")))
