/* =====================================================
   NyayaBot — Application Logic v3
   ===================================================== */

// ---------------------------------------------------------------------------
// Utilities
// ---------------------------------------------------------------------------
async function readJson(response) {
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.detail || JSON.stringify(data, null, 2));
  }
  return data;
}

function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text;
  return div.innerHTML;
}

function showToast(message) {
  const existing = document.querySelector(".toast");
  if (existing) existing.remove();
  const toast = document.createElement("div");
  toast.className = "toast";
  toast.textContent = message;
  document.body.appendChild(toast);
  setTimeout(() => toast.remove(), 2000);
}

function copyToClipboard(text, btn) {
  navigator.clipboard.writeText(text).then(() => {
    btn.classList.add("copied");
    btn.textContent = "✓ Copied";
    showToast("Copied to clipboard");
    setTimeout(() => {
      btn.classList.remove("copied");
      btn.textContent = "Copy";
    }, 1500);
  });
}

function prettifyFieldName(name) {
  return name
    .replace(/_/g, " ")
    .replace(/\b\w/g, (c) => c.toUpperCase());
}

// ---------------------------------------------------------------------------
// Theme Toggle
// ---------------------------------------------------------------------------
const themeToggle = document.getElementById("theme-toggle");
const iconSun = document.getElementById("icon-sun");
const iconMoon = document.getElementById("icon-moon");

function setTheme(theme) {
  document.documentElement.setAttribute("data-theme", theme);
  localStorage.setItem("nyayabot-theme", theme);
  if (theme === "dark") {
    iconSun.style.display = "block";
    iconMoon.style.display = "none";
  } else {
    iconSun.style.display = "none";
    iconMoon.style.display = "block";
  }
}

const savedTheme = localStorage.getItem("nyayabot-theme") || "dark";
setTheme(savedTheme);

themeToggle.addEventListener("click", () => {
  const current = document.documentElement.getAttribute("data-theme");
  setTheme(current === "dark" ? "light" : "dark");
});

// ---------------------------------------------------------------------------
// Panel Navigation
// ---------------------------------------------------------------------------
const navItems = document.querySelectorAll(".nav-item");
const panels = document.querySelectorAll(".panel");

navItems.forEach((item) => {
  item.addEventListener("click", () => {
    const target = item.dataset.panel;
    navItems.forEach((n) => n.classList.remove("active"));
    panels.forEach((p) => p.classList.remove("active"));
    item.classList.add("active");
    document.getElementById(`panel-${target}`).classList.add("active");
  });
});

// ---------------------------------------------------------------------------
// Chat History State
// ---------------------------------------------------------------------------
const chatHistory = []; // { query, answer }

// ---------------------------------------------------------------------------
// Chat Messages
// ---------------------------------------------------------------------------
const chatMessages = document.getElementById("chat-messages");
const chatForm = document.getElementById("chat-form");
const chatQuery = document.getElementById("chat-query");
const sendBtn = document.getElementById("send-btn");
const clearChatBtn = document.getElementById("clear-chat-btn");

function createLoadingMessage() {
  const msg = document.createElement("div");
  msg.className = "message assistant loading-msg";
  msg.innerHTML = `
    <div class="message-avatar">
      <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2 L2 7 L12 12 L22 7 Z"/><path d="M2 17 L12 22 L22 17"/><path d="M2 12 L12 17 L22 12"/></svg>
    </div>
    <div class="message-content">
      <div class="message-text">
        <div class="loading-dots"><span></span><span></span><span></span></div>
      </div>
    </div>
  `;
  return msg;
}

function addUserMessage(text) {
  const msg = document.createElement("div");
  msg.className = "message user";
  msg.innerHTML = `
    <div class="message-avatar">
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>
    </div>
    <div class="message-content">
      <div class="message-text">${escapeHtml(text)}</div>
    </div>
  `;
  chatMessages.appendChild(msg);
  scrollToBottom();
}

function addBotMessage(payload) {
  const msg = document.createElement("div");
  msg.className = "message assistant";

  // Build citations HTML
  let citationsHtml = "";
  if (payload.citations && payload.citations.length > 0) {
    const citationItems = payload.citations
      .map(
        (c) => `
      <div class="citation">
        <span class="citation-source">${escapeHtml(c.source)}</span>
        <span class="citation-score">${c.score.toFixed(3)}</span>
        <span class="citation-text">${escapeHtml(c.excerpt)}</span>
      </div>
    `
      )
      .join("");
    citationsHtml = `<div class="citations">${citationItems}</div>`;
  }

  // Rejected badge
  const rejectedBadge = payload.rejected
    ? `<span class="rejected-badge yes">Insufficient Evidence</span>`
    : `<span class="rejected-badge no">Grounded</span>`;

  // Fallback notice
  const fallbackNotice = payload.used_fallback_generation
    ? `<div class="disclaimer" style="margin-bottom:10px;">Hugging Face generation unavailable — showing extractive grounded summary instead.</div>`
    : "";

  // Answer text (basic markdown-like formatting)
  const formattedAnswer = escapeHtml(payload.answer)
    .replace(/\n/g, "<br>")
    .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")
    .replace(/\*(.*?)\*/g, "<em>$1</em>");

  msg.innerHTML = `
    <div class="message-avatar">
      <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2 L2 7 L12 12 L22 7 Z"/><path d="M2 17 L12 22 L22 17"/><path d="M2 12 L12 17 L22 12"/></svg>
    </div>
    <div class="message-content">
      ${rejectedBadge}
      ${fallbackNotice}
      <div class="message-text">${formattedAnswer}</div>
      <button class="copy-btn" data-copy-text="${escapeHtml(payload.answer)}">Copy</button>
      ${citationsHtml}
      <div class="disclaimer">${escapeHtml(payload.disclaimer)}</div>
    </div>
  `;

  // Wire up copy button
  const copyBtn = msg.querySelector(".copy-btn");
  copyBtn.addEventListener("click", () => {
    copyToClipboard(payload.answer, copyBtn);
  });

  chatMessages.appendChild(msg);
  scrollToBottom();
}

function addErrorMessage(errorText) {
  const msg = document.createElement("div");
  msg.className = "message assistant";
  msg.innerHTML = `
    <div class="message-avatar">
      <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2 L2 7 L12 12 L22 7 Z"/><path d="M2 17 L12 22 L22 17"/><path d="M2 12 L12 17 L22 12"/></svg>
    </div>
    <div class="message-content">
      <div class="message-text" style="border-color: var(--error);">
        Something went wrong: ${escapeHtml(errorText)}
        <br><br>
        Please try again or check the server logs.
      </div>
    </div>
  `;
  chatMessages.appendChild(msg);
  scrollToBottom();
}

function scrollToBottom() {
  requestAnimationFrame(() => {
    chatMessages.scrollTop = chatMessages.scrollHeight;
  });
}

// Clear Chat
clearChatBtn.addEventListener("click", () => {
  // Keep only the welcome message (first child)
  while (chatMessages.children.length > 1) {
    chatMessages.removeChild(chatMessages.lastChild);
  }
  chatHistory.length = 0;
  showToast("Chat cleared");
});

// Auto-resize textarea
chatQuery.addEventListener("input", () => {
  chatQuery.style.height = "auto";
  chatQuery.style.height = Math.min(chatQuery.scrollHeight, 120) + "px";
});

// Submit on Enter (Shift+Enter for newline)
chatQuery.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    chatForm.dispatchEvent(new Event("submit"));
  }
});

chatForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const query = chatQuery.value.trim();
  if (!query) return;

  addUserMessage(query);
  chatQuery.value = "";
  chatQuery.style.height = "auto";
  sendBtn.disabled = true;

  const loadingMsg = createLoadingMessage();
  chatMessages.appendChild(loadingMsg);
  scrollToBottom();

  try {
    const payload = await readJson(
      await fetch("/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          query,
          history: chatHistory.slice(-4),
        }),
      })
    );

    loadingMsg.remove();
    addBotMessage(payload);

    // Track history for multi-turn
    chatHistory.push({ query, answer: payload.answer });
  } catch (error) {
    loadingMsg.remove();
    addErrorMessage(error.message);
  } finally {
    sendBtn.disabled = false;
    chatQuery.focus();
  }
});

// ---------------------------------------------------------------------------
// Knowledge Base
// ---------------------------------------------------------------------------
const scanBtn = document.getElementById("scan-btn");
const rebuildBtn = document.getElementById("rebuild-btn");
const scanOutput = document.getElementById("scan-output");

scanBtn.addEventListener("click", async () => {
  scanBtn.disabled = true;
  scanBtn.innerHTML = `<svg class="spin" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10"/></svg> Scanning...`;
  try {
    const payload = await readJson(await fetch("/documents/scan"));
    document.getElementById("index-size").textContent = payload.index_size;
    scanOutput.textContent = JSON.stringify(payload, null, 2);
  } catch (error) {
    scanOutput.textContent = `Error: ${error.message}`;
  } finally {
    scanBtn.disabled = false;
    scanBtn.innerHTML = `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg> Scan Folders`;
  }
});

rebuildBtn.addEventListener("click", async () => {
  rebuildBtn.disabled = true;
  rebuildBtn.innerHTML = `<svg class="spin" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10"/></svg> Rebuilding...`;
  scanOutput.textContent = "Rebuilding index — this may take a minute...";
  try {
    const payload = await readJson(
      await fetch("/ingest/rebuild", { method: "POST" })
    );
    document.getElementById("index-size").textContent = payload.chunks_indexed;
    scanOutput.textContent = JSON.stringify(payload, null, 2);
  } catch (error) {
    scanOutput.textContent = `Error: ${error.message}`;
  } finally {
    rebuildBtn.disabled = false;
    rebuildBtn.innerHTML = `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10"/></svg> Rebuild Index`;
  }
});

// ---------------------------------------------------------------------------
// Draft Generator — Dynamic Fields
// ---------------------------------------------------------------------------
const draftForm = document.getElementById("draft-form");
const draftResponse = document.getElementById("draft-response");
const draftSubmitBtn = document.getElementById("draft-submit-btn");
const draftType = document.getElementById("draft-type");
const draftDynamicFields = document.getElementById("draft-dynamic-fields");

// Cache of { draft_type: [field_names] }
let draftFieldsMap = {};

async function loadDraftFields() {
  try {
    draftFieldsMap = await readJson(await fetch("/drafts/fields"));
  } catch (err) {
    console.warn("Could not load draft field definitions:", err);
    // Fallback definitions
    draftFieldsMap = {
      affidavit: ["address", "date", "deponent_name", "facts", "place", "purpose"],
      legal_notice: ["date", "deadline_days", "facts", "recipient_name", "relief_sought", "sender_name", "subject"],
      rental_agreement: ["landlord_name", "monthly_rent", "notice_period", "property_address", "security_deposit", "start_date", "tenant_name", "term_months"],
      police_complaint: ["complainant_name", "facts", "incident_date", "incident_place", "requested_action"],
      bail_application: ["accused_name", "case_reference", "court_name", "facts", "grounds", "relief_sought"],
    };
  }
}

function renderDraftFields(docType) {
  const fields = draftFieldsMap[docType] || [];
  draftDynamicFields.innerHTML = "";

  // Determine which fields should be textareas (multi-line)
  const multilineFields = new Set(["facts", "grounds", "relief_sought", "requested_action"]);

  fields.forEach((fieldName) => {
    const group = document.createElement("div");
    group.className = "form-group";

    const label = document.createElement("label");
    label.setAttribute("for", `field-${fieldName}`);
    label.textContent = prettifyFieldName(fieldName);

    let input;
    if (multilineFields.has(fieldName)) {
      input = document.createElement("textarea");
      input.rows = 3;
    } else {
      input = document.createElement("input");
      input.type = "text";
    }
    input.id = `field-${fieldName}`;
    input.name = fieldName;
    input.placeholder = prettifyFieldName(fieldName);

    group.appendChild(label);
    group.appendChild(input);
    draftDynamicFields.appendChild(group);
  });
}

// Load fields on page load and when type changes
loadDraftFields().then(() => {
  renderDraftFields(draftType.value);
});

draftType.addEventListener("change", () => {
  renderDraftFields(draftType.value);
});

draftForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const documentType = draftType.value;
  const fields = {};

  // Gather fields from dynamic form inputs
  const inputs = draftDynamicFields.querySelectorAll("input, textarea");
  inputs.forEach((input) => {
    if (input.name && input.value.trim()) {
      fields[input.name] = input.value.trim();
    }
  });

  // Validate all fields have values
  const expectedFields = draftFieldsMap[documentType] || [];
  const missing = expectedFields.filter((f) => !fields[f]);
  if (missing.length > 0) {
    draftResponse.innerHTML = `<div style="color: var(--error)">Missing required fields: ${missing.map(prettifyFieldName).join(", ")}</div>`;
    return;
  }

  draftSubmitBtn.disabled = true;
  draftResponse.innerHTML = `<div class="loading-dots"><span></span><span></span><span></span></div>`;

  try {
    const payload = await readJson(
      await fetch("/drafts/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ document_type: documentType, fields }),
      })
    );

    const formatted = escapeHtml(payload.body).replace(/\n/g, "<br>");
    draftResponse.innerHTML = `
      <h3 style="margin-bottom: 12px; color: var(--accent); font-family: var(--font-serif);">${escapeHtml(payload.title)}</h3>
      <div style="margin-bottom: 16px; line-height: 1.8;">${formatted}</div>
      <button class="copy-btn" id="copy-draft-btn">Copy</button>
      <div class="disclaimer" style="margin-top: 12px;">${escapeHtml(payload.disclaimer)}</div>
    `;

    // Wire copy button for draft
    document.getElementById("copy-draft-btn").addEventListener("click", function () {
      copyToClipboard(payload.body, this);
    });
  } catch (error) {
    draftResponse.innerHTML = `<div style="color: var(--error)">Error: ${escapeHtml(error.message)}</div>`;
  } finally {
    draftSubmitBtn.disabled = false;
  }
});
