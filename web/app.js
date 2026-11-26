"use strict";

const byId = id => document.getElementById(id);
const notice = text => { byId("notice").textContent = text; };
const state = { token: "", socket: null, ready: false, active: false, answer: "", bubble: null,
  lastAnswer: "", voiceText: "", recorder: null, micPending: false, recognition: null, wake: false, voiceSerial: 0, ttsLocal: false, speechQueue: Promise.resolve(), audio: null, playbackId: 0 };

function resetSocket() {
  state.active = false;
  state.ready = false;
  state.socket?.close();
  state.socket = null;
  byId("connection").textContent = "Sin conexión";
}

async function api(path, options = {}) {
  const response = await fetch("/api/" + path, {
    ...options, headers: { Authorization: "Bearer " + state.token, ...options.headers }
  });
  if (!response.ok) {
    const details = await response.json().catch(() => ({}));
    throw new Error(typeof details.detail === "string" ? details.detail : "Solicitud rechazada (" + response.status + ").");
  }
  return response;
}

const json = body => ({ method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });

function message(role, content) {
  const wrapper = document.createElement("article");
  wrapper.className = "message " + role;
  const title = document.createElement("strong");
  title.textContent = role === "user" ? "Tú" : "JARVIS";
  const body = document.createElement("p");
  body.textContent = content;
  wrapper.append(title, body);
  byId("messages").append(wrapper);
  scrollMessages();
  return body;
}

function scrollMessages() {
  const list = byId("messages");
  list.scrollTop = list.scrollHeight;
}

function cancelSpeech() {
  state.playbackId++;
  state.audio?.pause();
  state.audio?.dispatchEvent(new Event("ended"));
  state.audio = null;
  state.speechQueue = Promise.resolve();
  window.speechSynthesis?.cancel();
}

function speak(text) {
  if (!byId("speech").checked || !text.trim()) return;
  if (state.ttsLocal) {
    const id = state.playbackId;
    for (const part of text.match(/.{1,550}(?:\s|$)|.{1,550}/gs) || []) {
      state.speechQueue = state.speechQueue.then(async () => {
        if (id !== state.playbackId) return;
        const response = await api("speak", json({ text: part }));
        const blob = await response.blob();
        if (id !== state.playbackId) return;
        const url = URL.createObjectURL(blob);
        const audio = new Audio(url);
        state.audio = audio;
        try {
          const finished = new Promise(resolve => {
            audio.onended = audio.onerror = resolve;
          });
          await audio.play();
          await finished;
        } finally {
          URL.revokeObjectURL(url);
          if (state.audio === audio) state.audio = null;
        }
      }).catch(error => { if (id === state.playbackId) notice(error.message); });
    }
    return;
  }
  if (!window.speechSynthesis) return;
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = "es-PE";
  utterance.voice = speechSynthesis.getVoices().find(voice => voice.lang === "es-PE")
    || speechSynthesis.getVoices().find(voice => voice.lang.startsWith("es")) || null;
  speechSynthesis.speak(utterance);
}

function connect() {
  if (state.socket) return;
  const url = new URL("/ws", location.href);
  url.protocol = location.protocol === "https:" ? "wss:" : "ws:";
  const socket = new WebSocket(url);
  state.socket = socket;
  byId("connection").textContent = "Conectando";
  socket.onopen = () => socket.send(state.token);
  socket.onclose = () => {
    if (state.socket !== socket) return;
    resetSocket();
    if (state.token) setTimeout(() => { if (state.token) connect(); }, 2500);
  };
  socket.onmessage = ({ data }) => {
    if (state.socket !== socket) return;
    const event = JSON.parse(data);
    if (event.type === "ready") {
      state.ready = true;
      byId("connection").textContent = "Sesión activa";
    } else if (event.type === "delta") {
      state.answer += event.text;
      state.voiceText += event.text;
      state.bubble.textContent = state.answer;
      const boundary = state.voiceText.search(/[.!?]\s|\n/);
      if (boundary >= 0) {
        speak(state.voiceText.slice(0, boundary + 1));
        state.voiceText = state.voiceText.slice(boundary + 1);
      }
      scrollMessages();
    } else if (event.type === "done") {
      state.active = false;
      speak(state.voiceText);
      state.lastAnswer = state.answer;
      byId("download").disabled = false;
      byId("timing").textContent = "Primer texto " + event.first_ms + " ms · Total " + event.total_ms + " ms";
    } else if (event.type === "stopped") {
      state.active = false;
    } else if (event.type === "error" || event.type === "busy") {
      state.active = false;
      cancelSpeech();
      notice(event.text);
    }
  };
}

function interrupt() {
  cancelSpeech();
  if (state.ready && state.active) state.socket.send(JSON.stringify({ type: "stop" }));
}

function send(text) {
  if (!text) return;
  if (!state.ready || state.active) return notice("Espera a que JARVIS esté disponible o interrumpe la respuesta.");
  notice("");
  cancelSpeech();
  state.active = true;
  state.answer = "";
  state.voiceText = "";
  message("user", text);
  state.bubble = message("assistant", "");
  state.socket.send(JSON.stringify({ type: "chat", text }));
  byId("prompt").value = "";
}

async function refreshTasks() {
  const response = await api("tasks");
  const tasks = await response.json();
  if (!state.token) return;
  const list = byId("tasks");
  const open = new Set([...list.querySelectorAll("[open]")].map(item => item.dataset.id));
  list.replaceChildren();
  const statuses = { queued: "En espera", running: "En curso", done: "Terminada", failed: "Falló" };
  for (const task of tasks) {
    const details = document.createElement("details");
    details.className = "task";
    const title = document.createElement("summary");
    title.textContent = statuses[task.status] + " · " + task.prompt.slice(0, 90);
    details.append(title);
    if (task.result) {
      const result = document.createElement("p");
      result.textContent = task.result;
      details.append(result);
      for (const match of task.result.matchAll(/https:\/\/(?:doi\.org\/|es\.wikipedia\.org\/wiki\/)[\w.()/;:+%_-]+/g)) {
        const row = document.createElement("div");
        const link = document.createElement("a");
        link.href = match[0];
        link.textContent = match[0];
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        row.append(link);
        details.append(row);
      }
    }
    details.dataset.id = task.id;
    details.open = open.has(task.id);
    list.append(details);
  }
}

async function refreshServices() {
  const response = await api("status");
  const status = await response.json();
  if (!state.token) return;
  state.ttsLocal = !!status.tts_local;
  const list = byId("services");
  list.replaceChildren();
  for (const [label, value] of Object.entries({
    OpenJarvis: status.openjarvis, "Microsoft JARVIS": status.multimodal,
    "Transcripción": status.voz ? "configurada" : "sin configurar",
    "Síntesis": status.tts_local ? "local" : "navegador"
  })) {
    const term = document.createElement("dt");
    const desc = document.createElement("dd");
    term.textContent = label;
    desc.textContent = value;
    list.append(term, desc);
  }
}

async function transcribe(blob, autoSend) {
  const token = state.token;
  const generation = state.voiceSerial;
  const response = await api("transcribe", { method: "POST", headers: { "Content-Type": blob.type }, body: blob });
  const { text } = await response.json();
  if (token !== state.token || generation !== state.voiceSerial) return;
  if (!text) return notice("No se detectó texto.");
  byId("prompt").value = text.slice(0, 4000);
  if (autoSend) send(byId("prompt").value);
}

async function microphone() {
  if (state.recorder?.state === "recording") {
    state.recorder.stop();
    return;
  }
  if (state.micPending) return;
  if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) throw new Error("La grabación requiere un navegador compatible y HTTPS.");
  interrupt();
  state.micPending = true;
  const generation = state.voiceSerial;
  let stream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } });
    if (generation !== state.voiceSerial || !state.token) {
      stream.getTracks().forEach(track => track.stop());
      return;
    }
    const recorder = new MediaRecorder(stream);
    state.recorder = recorder;
    const parts = [];
    recorder.ondataavailable = event => parts.push(event.data);
    let timer;
    const finish = () => {
      clearTimeout(timer);
      stream.getTracks().forEach(track => track.stop());
      if (state.recorder === recorder) state.recorder = null;
      byId("mic").textContent = "Grabar";
    };
    recorder.onerror = () => { finish(); notice("Falló la grabación."); };
    recorder.onstop = () => {
      finish();
      if (generation === state.voiceSerial && state.token) {
        transcribe(new Blob(parts, { type: recorder.mimeType || parts[0]?.type }), true).catch(error => notice(error.message));
      }
    };
    recorder.start();
    timer = setTimeout(() => { if (recorder.state === "recording") recorder.stop(); }, 30000);
    byId("mic").textContent = "Enviar voz";
  } catch (error) {
    stream?.getTracks().forEach(track => track.stop());
    throw error;
  } finally {
    state.micPending = false;
  }
}

function wakeToggle() {
  if (state.wake) {
    state.wake = false;
    state.recognition?.abort();
    byId("wake").setAttribute("aria-pressed", "false");
    return;
  }
  const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!Recognition) return notice("Este navegador no admite la activación por voz. Usa Grabar.");
  const recognition = new Recognition();
  state.recognition = recognition;
  recognition.lang = "es-PE";
  recognition.continuous = true;
  recognition.onresult = event => {
    for (let i = event.resultIndex; i < event.results.length; i++) {
      const text = event.results[i][0].transcript.trim();
      const match = text.match(/^hola[\s,]+(?:jarvis|yarvis)\b[\s,.!?]*/i);
      if (!match) continue;
      const prompt = text.slice(match[0].length).trim().slice(0, 4000);
      wakeToggle();
      interrupt();
      if (prompt) {
        byId("prompt").value = prompt;
        if (!state.active) send(prompt);
      } else {
        microphone().catch(error => notice(error.message));
      }
      break;
    }
  };
  recognition.onerror = event => { if (event.error !== "aborted") notice("Activación por voz: " + event.error); };
  recognition.onend = () => {
    if (state.recognition === recognition) {
      state.wake = false;
      byId("wake").setAttribute("aria-pressed", "false");
    }
  };
  recognition.start();
  state.wake = true;
  byId("wake").setAttribute("aria-pressed", "true");
  notice("Di «Hola, Jarvis» y tu mensaje. El navegador puede procesar la voz en su servicio de reconocimiento.");
}

byId("login").onsubmit = async event => {
  event.preventDefault();
  state.token = byId("token").value.trim();
  try {
    const history = await (await api("history")).json();
    byId("messages").replaceChildren();
    for (const item of history) {
      message(item.role, item.content);
      if (item.role === "assistant") state.lastAnswer = item.content;
    }
    byId("download").disabled = !state.lastAnswer;
    byId("token").value = "";
    byId("access").hidden = true;
    byId("workspace").hidden = false;
    notice("");
    connect();
    refreshTasks().catch(error => notice(error.message));
    refreshServices().catch(error => notice(error.message));
  } catch (error) {
    state.token = "";
    notice(error.message);
  }
};
byId("compose").onsubmit = event => { event.preventDefault(); send(byId("prompt").value.trim()); };
byId("stop").onclick = interrupt;
byId("mic").onclick = () => microphone().catch(error => notice(error.message));
byId("wake").onclick = wakeToggle;
byId("logout").onclick = () => {
  state.token = "";
  state.voiceSerial++;
  if (state.recorder?.state === "recording") state.recorder.stop();
  if (state.wake) wakeToggle();
  interrupt();
  resetSocket();
  state.lastAnswer = "";
  state.answer = "";
  state.voiceText = "";
  state.bubble = null;
  for (const id of ["messages", "services", "tasks", "timing"]) byId(id).replaceChildren();
  byId("prompt").value = "";
  byId("workspace").hidden = true;
  byId("access").hidden = false;
  byId("connection").textContent = "Sesión cerrada";
  notice("");
};
byId("clear").onclick = async () => {
  if (!confirm("¿Borrar todo el historial de conversación?")) return;
  try {
    await api("history", {method: "DELETE"});
    byId("messages").replaceChildren();
    state.lastAnswer = "";
    byId("download").disabled = true;
  } catch (error) { notice(error.message); }
};
byId("media").onchange = event => {
  const file = event.target.files[0];
  if (file) transcribe(file, false).catch(error => notice(error.message));
  event.target.value = "";
};
byId("image").onchange = async event => {
  const file = event.target.files[0];
  event.target.value = "";
  if (!file) return;
  const token = state.token;
  notice("Analizando imagen…");
  try {
    const response = await api("image", { method: "POST", body: file, headers: {
      "Content-Type": file.type, "X-Media-Prompt": encodeURIComponent(byId("prompt").value.trim().slice(0, 500))
    }});
    const result = await response.json();
    if (token !== state.token) return;
    const interpretation = result.interpretation ? "\n\nInterpretación del modelo\n" + result.interpretation : "";
    message("assistant", result.message + interpretation);
    notice("");
  } catch (error) {
    if (token === state.token) notice(error.message);
  }
};
byId("download").onclick = async () => {
  try {
    const response = await api("document", json({ title: "JARVIS", text: state.lastAnswer.slice(0, 16000) }));
    const blobUrl = URL.createObjectURL(await response.blob());
    const link = document.createElement("a");
    link.href = blobUrl;
    link.download = "JARVIS.docx";
    link.click();
    setTimeout(() => URL.revokeObjectURL(blobUrl), 1000);
  } catch (error) { notice(error.message); }
};
for (const control of document.querySelectorAll("[data-mode]")) {
  control.onclick = async () => {
    const prompt = byId("prompt").value.trim();
    if (!prompt) return notice("Escribe la instrucción antes de iniciar la tarea.");
    try {
      await api("tasks", json({ mode: control.dataset.mode, prompt }));
      notice("Tarea en cola.");
      await refreshTasks();
    } catch (error) { notice(error.message); }
  };
}
setInterval(() => { if (state.token) refreshTasks().catch(() => {}); }, 5000);
setInterval(() => { if (state.token) refreshServices().catch(() => {}); }, 30000);
if ("serviceWorker" in navigator) navigator.serviceWorker.register("/assets/sw.js", { scope: "/" }).catch(() => {});
