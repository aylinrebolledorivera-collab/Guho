const authPanel = document.getElementById("auth-panel");
const accountPanel = document.getElementById("account-panel");
const chatPanel = document.getElementById("chat-panel");
const messagesElement = document.getElementById("messages");
const loginForm = document.getElementById("login-form");
const registerForm = document.getElementById("register-form");
const authError = document.getElementById("auth-error");
const authSwitch = document.getElementById("auth-switch");
const statusElement = document.getElementById("status");
const logoutButton = document.getElementById("logout");
const passwordButton = document.getElementById("open-password");
const passwordDialog = document.getElementById("password-dialog");
const passwordForm = document.getElementById("password-form");
const passwordError = document.getElementById("password-error");
const accountEmail = document.getElementById("account-email");
const usageLabel = document.getElementById("usage-label");
const form = document.getElementById("composer");
const prompt = document.getElementById("prompt");
const sendButton = document.getElementById("send");
const modeElement = document.getElementById("mode");
const exportButton = document.getElementById("export");
const clearButton = document.getElementById("clear");
const guideDialog = document.getElementById("guide-dialog");
const installButton = document.getElementById("install-app");
const history = [];
let csrfToken = "";
let registrationEnabled = false;
let supportEmail = "";
let aiConfigured = false;
let deferredInstallPrompt = null;

const demoSamples = {
  resumir: {
    user: "Resume una reunión: acordamos publicar el viernes; Ana revisará el texto y Luis confirmará las imágenes.",
    reply: "Resumen de muestra\n• Decisión: publicar el viernes.\n• Tareas: Ana revisa el texto; Luis confirma las imágenes.\n\nEjemplo ficticio; verifica los detalles antes de usarlo.",
  },
  redactar: {
    user: "Escribe un correo cordial para enviar una propuesta y pedir comentarios.",
    reply: "Asunto: Propuesta para revisión\n\nHola:\n\nTe comparto la propuesta para que puedas revisarla. Cuando tengas oportunidad, agradeceré tus comentarios.\n\nQuedo pendiente. ¡Gracias!",
  },
  planificar: {
    user: "Organiza una semana para preparar una presentación.",
    reply: "Plan de muestra\n1. Lunes: definir objetivo y audiencia.\n2. Martes: reunir información y verificar fuentes.\n3. Miércoles: preparar el borrador.\n4. Jueves: revisar y ensayar.\n5. Viernes: ajustar y presentar.\n\nAdapta las fechas a tu contexto.",
  },
};

function setStatus(kind, text) {
  statusElement.className = `status ${kind}`;
  statusElement.replaceChildren(document.createElement("span"), document.createTextNode(` ${text}`));
}

function escapeText(text) {
  const element = document.createElement("div");
  element.textContent = text;
  return element.innerHTML;
}

function addMessage(role, text, isError = false) {
  const article = document.createElement("article");
  article.className = `message ${role}${isError ? " error" : ""}`;
  if (role === "assistant") {
    article.innerHTML = `<div class="avatar" aria-hidden="true">A</div><div><strong>Aylin</strong><p>${escapeText(text)}</p></div>`;
  } else {
    article.innerHTML = `<div><strong>Tú</strong><p>${escapeText(text)}</p></div>`;
  }
  messagesElement.appendChild(article);
  messagesElement.scrollTop = messagesElement.scrollHeight;
}

function resetConversation() {
  history.splice(0, history.length);
  messagesElement.replaceChildren();
  const article = document.createElement("article");
  article.className = "message assistant";
  article.innerHTML = '<div class="avatar" aria-hidden="true">A</div><div><strong>Aylin</strong><p>Hola. Soy tu asistente. Puedes pedirme ayuda para redactar, analizar una idea o organizar información.</p></div>';
  messagesElement.append(article);
}

function showDemoSample(name) {
  const sample = demoSamples[name];
  if (!sample) return;
  const transcript = document.getElementById("demo-transcript");
  transcript.replaceChildren();
  for (const [label, text] of [["Ejemplo de solicitud", sample.user], ["Respuesta de muestra (ficticia)", sample.reply]]) {
    const block = document.createElement("div");
    const heading = document.createElement("strong");
    heading.textContent = label;
    const paragraph = document.createElement("p");
    paragraph.textContent = text;
    block.append(heading, paragraph);
    transcript.append(block);
  }
}

async function requestJson(path, payload, headers = {}) {
  const response = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...headers },
    body: JSON.stringify(payload),
  });
  let data;
  try {
    data = await response.json();
  } catch {
    throw new Error("El servidor devolvió una respuesta inválida.");
  }
  if (!response.ok) throw new Error(data.error || "No fue posible completar la solicitud.");
  return data;
}

function showAuthError(message) {
  authError.textContent = message;
  authError.hidden = !message;
}

function showAuth(showRegister = false) {
  authPanel.hidden = false;
  accountPanel.hidden = true;
  chatPanel.hidden = true;
  logoutButton.hidden = true;
  passwordButton.hidden = true;
  loginForm.hidden = showRegister;
  registerForm.hidden = !showRegister || !registrationEnabled;
  showAuthError("");

  const title = document.getElementById("auth-title");
  const intro = document.querySelector(".auth-intro");
  title.textContent = showRegister ? "Crear cuenta de piloto" : "Inicia sesión en Aylin";
  intro.textContent = registrationEnabled
    ? "Cada cuenta tiene acceso y cuota separados. El piloto requiere confirmación manual del pago."
    : `El acceso está limitado a cuentas creadas por el operador. Solicita una invitación${supportEmail ? ` a ${supportEmail}` : " a la persona que te compartió esta dirección"}.`;
  authSwitch.replaceChildren();
  if (registrationEnabled) {
    authSwitch.append(
      document.createTextNode(showRegister ? "¿Ya tienes cuenta? " : "¿Primera vez? "),
    );
    const toggle = document.createElement("button");
    toggle.type = "button";
    toggle.textContent = showRegister ? "Inicia sesión" : "Solicita acceso";
    toggle.addEventListener("click", () => showAuth(!showRegister));
    authSwitch.append(toggle);
  }
}

function showAccountState(session) {
  authPanel.hidden = true;
  logoutButton.hidden = false;
  passwordButton.hidden = false;
  accountEmail.textContent = session.email;
  const status = session.subscription.status;
  if (status === "active") {
    accountPanel.hidden = true;
    chatPanel.hidden = false;
    usageLabel.textContent = `${session.usage.remaining} de ${session.usage.limit} mensajes disponibles este mes`;
    setStatus("online", aiConfigured ? "Cuenta activa · IA conectada" : "Cuenta activa · modo demo");
    return;
  }

  chatPanel.hidden = true;
  accountPanel.hidden = false;
  const title = document.getElementById("account-title");
  const description = document.getElementById("account-description");
  const detail = document.getElementById("account-detail");
  title.textContent = status === "pending" ? "Cuenta creada" : "Acceso no disponible";
  description.textContent = status === "pending"
    ? "Tu cuenta espera la confirmación manual del pago. El administrador activará el acceso cuando lo verifique."
    : status === "expired"
      ? "El periodo de acceso terminó. Contacta al administrador para renovar tu piloto."
      : "La cuenta está suspendida. Contacta al administrador para revisar el acceso.";
  detail.textContent = session.subscription.paid_until
    ? `Acceso pagado hasta: ${session.subscription.paid_until}.`
    : "Los mensajes todavía no están habilitados para esta cuenta.";
  setStatus("offline", status === "pending" ? "Pendiente de activación" : "Acceso inactivo");
}

async function loadSession() {
  try {
    const response = await fetch("/api/session", { cache: "no-store" });
    if (!response.ok) throw new Error("No se pudo verificar la cuenta.");
    const session = await response.json();
    if (!session.authenticated) {
      csrfToken = "";
      resetConversation();
      showAuth();
      return;
    }
    csrfToken = session.csrf_token;
    showAccountState(session);
  } catch (error) {
    showAuthError(error.message);
    showAuth();
    setStatus("offline", "Sin conexión");
  }
}

async function checkHealth() {
  try {
    const response = await fetch("/api/health", { cache: "no-store" });
    if (!response.ok) throw new Error("Sin conexión");
    const data = await response.json();
    registrationEnabled = data.registration_enabled;
    supportEmail = data.support_email || "";
    aiConfigured = data.ai_configured;
    setStatus("online", aiConfigured ? "IA conectada" : "Modo demostración");
    await loadSession();
  } catch {
    setStatus("offline", "Sin conexión");
    showAuth();
    showAuthError("No se pudo conectar con Aylin. Actualiza la página para volver a intentar.");
  }
}

async function authenticate(event, endpoint) {
  event.preventDefault();
  const formElement = event.currentTarget;
  showAuthError("");
  const formData = new FormData(formElement);
  const payload = {
    email: formData.get("email"),
    password: formData.get("password"),
  };
  try {
    const result = await requestJson(endpoint, payload);
    csrfToken = result.csrf_token;
    formElement.reset();
    await loadSession();
    if (result.message && accountPanel.hidden && chatPanel.hidden) {
      document.getElementById("account-description").textContent = result.message;
    }
  } catch (error) {
    showAuthError(error.message);
  }
}

loginForm.addEventListener("submit", (event) => authenticate(event, "/api/login"));
registerForm.addEventListener("submit", (event) => authenticate(event, "/api/register"));

logoutButton.addEventListener("click", async () => {
  try {
    await requestJson("/api/logout", {}, { "X-CSRF-Token": csrfToken });
    csrfToken = "";
    resetConversation();
    showAuth();
    setStatus("online", "Sesión cerrada");
  } catch (error) {
    setStatus("offline", error.message);
  }
});

passwordButton.addEventListener("click", () => {
  passwordForm.reset();
  passwordError.hidden = true;
  passwordError.textContent = "";
  passwordDialog.showModal();
});

document.getElementById("close-password").addEventListener("click", () => {
  passwordDialog.close();
});

passwordDialog.addEventListener("click", (event) => {
  if (event.target === passwordDialog) passwordDialog.close();
});

passwordForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const formData = new FormData(passwordForm);
  const currentPassword = formData.get("current_password");
  const newPassword = formData.get("new_password");
  const confirmation = formData.get("confirm_password");
  passwordError.hidden = true;
  passwordError.textContent = "";
  if (newPassword !== confirmation) {
    passwordError.textContent = "Las contraseñas nuevas no coinciden.";
    passwordError.hidden = false;
    return;
  }
  try {
    await requestJson(
      "/api/change-password",
      { current_password: currentPassword, new_password: newPassword },
      { "X-CSRF-Token": csrfToken },
    );
    csrfToken = "";
    passwordDialog.close();
    resetConversation();
    showAuth();
    showAuthError("Contraseña cambiada. Inicia sesión con la nueva contraseña.");
  } catch (error) {
    passwordError.textContent = error.message;
    passwordError.hidden = false;
  }
});

prompt.addEventListener("input", () => {
  prompt.style.height = "auto";
  prompt.style.height = `${Math.min(prompt.scrollHeight, 180)}px`;
});

prompt.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    form.requestSubmit();
  }
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const text = prompt.value.trim();
  if (!text || sendButton.disabled) return;

  addMessage("user", text);
  history.push({ role: "user", content: text });
  prompt.value = "";
  prompt.style.height = "auto";
  sendButton.disabled = true;

  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRF-Token": csrfToken,
      },
      body: JSON.stringify({ messages: history.slice(-30), mode: modeElement.value }),
    });
    const data = await response.json();
    if (response.status === 401) {
      csrfToken = "";
      resetConversation();
      showAuth();
      showAuthError("La sesión terminó. Inicia sesión de nuevo.");
      return;
    }
    if (!response.ok) throw new Error(data.error || "No fue posible obtener una respuesta.");
    addMessage("assistant", data.reply);
    history.push({ role: "assistant", content: data.reply });
    usageLabel.textContent = `${data.usage.remaining} de ${data.usage.limit} mensajes disponibles este mes`;
  } catch (error) {
    addMessage("assistant", error.message, true);
  } finally {
    sendButton.disabled = false;
    prompt.focus();
  }
});

exportButton.addEventListener("click", () => {
  if (!history.length) return;
  const text = history
    .map((message) => `${message.role === "user" ? "Tú" : "Aylin"}:\n${message.content}`)
    .join("\n\n");
  const blob = new Blob([text], { type: "text/plain;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = "conversacion-aylin.txt";
  link.click();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
});

clearButton.addEventListener("click", () => {
  resetConversation();
});

document.getElementById("open-guide").addEventListener("click", () => {
  guideDialog.showModal();
});
document.getElementById("close-guide").addEventListener("click", () => {
  guideDialog.close();
});
guideDialog.addEventListener("click", (event) => {
  if (event.target === guideDialog) guideDialog.close();
});
document.querySelectorAll("[data-demo]").forEach((button) => {
  button.addEventListener("click", () => showDemoSample(button.dataset.demo));
});

window.addEventListener("beforeinstallprompt", (event) => {
  event.preventDefault();
  deferredInstallPrompt = event;
  installButton.hidden = false;
});
installButton.addEventListener("click", async () => {
  if (!deferredInstallPrompt) return;
  try {
    deferredInstallPrompt.prompt();
    await deferredInstallPrompt.userChoice;
  } catch {
    setStatus("online", "Instalación cancelada o no disponible");
  } finally {
    deferredInstallPrompt = null;
    installButton.hidden = true;
  }
});
window.addEventListener("appinstalled", () => {
  deferredInstallPrompt = null;
  installButton.hidden = true;
});

if ("serviceWorker" in navigator && window.isSecureContext) {
  navigator.serviceWorker.register("/sw.js", { scope: "/" }).catch(() => {
    setStatus("online", "Conexión activa · caché offline no disponible");
  });
}

checkHealth();
