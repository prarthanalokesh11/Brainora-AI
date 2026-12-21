const API = ""; // Same-origin Flask server; no separate frontend server required.

async function api(path, options = {}) {
  const response = await fetch(API + path, {
    credentials: "same-origin",
    ...options,
    headers: { ...(options.headers || {}) }
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error || "Request failed");
  return data;
}
function showMessage(text, isError = false) {
  const el = document.getElementById("message");
  if (el) {
    el.textContent = text;
    el.className = isError ? "message error" : "message success";
  }
}

const signupForm = document.getElementById("signupForm");
if (signupForm) signupForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    const data = await api("/api/signup", {
      method: "POST", headers: {"Content-Type":"application/json"},
      body: JSON.stringify({
        name: document.getElementById("name").value.trim(),
        regno: document.getElementById("regno").value.trim(),
        email: document.getElementById("email").value.trim(),
        password: document.getElementById("password").value,
        department: document.getElementById("department").value.trim(),
        year: document.getElementById("year").value
      })
    });
    showMessage(data.message);
    signupForm.reset();
  } catch (err) { showMessage(err.message, true); }
});

const loginForm = document.getElementById("loginForm");
if (loginForm) loginForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    await api("/api/login", {
      method: "POST", headers: {"Content-Type":"application/json"},
      body: JSON.stringify({
        email: document.getElementById("email").value.trim(),
        password: document.getElementById("password").value
      })
    });
    location.href = "/dashboard.html";
  } catch (err) { showMessage(err.message, true); }
});

async function loadProfile() {
  if (!document.getElementById("studentName")) return;
  try {
    const u = await api("/api/me");
    document.getElementById("studentName").textContent = u.name;
    document.getElementById("pName").textContent = u.name;
    document.getElementById("pRegno").textContent = u.regno;
    document.getElementById("pEmail").textContent = u.email;
    document.getElementById("pDept").textContent = u.department || "-";
    document.getElementById("pYear").textContent = u.year || "-";
  } catch { location.href = "/login.html"; }
}
loadProfile();

const logoutBtn = document.getElementById("logoutBtn");
if (logoutBtn) logoutBtn.addEventListener("click", async () => {
  try { await api("/api/logout", {method:"POST"}); } finally { location.href="/login.html"; }
});

const featureForm = document.getElementById("featureForm");
if (featureForm) featureForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const feature = featureForm.dataset.feature;
  const result = document.getElementById("result");
  showMessage("Generating...");
  result.textContent = "";
  const routes = {
    tutor: ["/api/ai/tutor", {topic: val("topic"), question: val("question")}, "answer"],
    notes: ["/api/ai/notes", {topic: val("topic")}, "notes"],
    quiz: ["/api/ai/quiz", {topic: val("topic"), count: val("count")}, "quiz"],
    "study-planner": ["/api/ai/study-plan", {subject: val("subject"), exam_date: val("exam_date"), hours: val("hours")}, "plan"]
  };
  try {
    const [url, body, key] = routes[feature];
    const data = await api(url, {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(body)});
    result.textContent = data[key];
    showMessage("Content generated successfully.");
  } catch (err) { showMessage(err.message, true); }
});
function val(id) { return document.getElementById(id)?.value ?? ""; }

const pdfButton = document.getElementById("extractPdf");
if (pdfButton) pdfButton.addEventListener("click", async () => {
  const file = document.getElementById("pdfFile").files[0];
  if (!file) return showMessage("Please choose a PDF file.", true);
  const form = new FormData(); form.append("file", file);
  try {
    showMessage("Extracting PDF text...");
    const response = await fetch("/api/pdf/extract", {method:"POST", body:form, credentials:"same-origin"});
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "PDF extraction failed");
    document.getElementById("result").textContent = data.text;
    showMessage("PDF text extracted.");
  } catch (err) { showMessage(err.message, true); }
});

async function loadAnalytics() {
  const history = document.getElementById("history");
  const activities = document.getElementById("activities");
  if (!history || !activities) return;
  try {
    const [h, a] = await Promise.all([api("/api/quiz-history"), api("/api/activities")]);
    history.innerHTML = h.length ? h.map(x => `<p>${escapeHtml(x.subject)} — ${x.score}/${x.total_questions} — ${escapeHtml(x.created_at)}</p>`).join("") : "<p>No quiz results yet.</p>";
    activities.innerHTML = a.length ? a.map(x => `<p>${escapeHtml(x.activity_name)} — ${escapeHtml(x.created_at)}</p>`).join("") : "<p>No activities yet.</p>";
  } catch (err) { history.textContent = err.message; activities.textContent = ""; }
}
function escapeHtml(s) {
  return String(s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
}
loadAnalytics();
