const examples = {
  mixed: {
    reference: "Customers may return unused items within 30 days of purchase with a receipt. Refunds are issued to the original payment method. Sale items are final and cannot be returned.",
    answer: "Customers may return unused items within 30 days of purchase with a receipt. Opened electronics can also be returned within 30 days. Refunds are issued as store credit. Customers receive free shipping on every order.",
    required: "Refunds are issued to the original payment method\nSale items are final and cannot be returned",
  },
  contradiction: {
    reference: "Refunds are available within 30 days. Refunds go to the original payment method.",
    answer: "Refunds are not available within 30 days. Refunds are issued as store credit.",
    required: "Refunds go to the original payment method",
  },
  omission: {
    reference: "Customers can cancel an order within one hour of placing it. After an order ships, it cannot be cancelled. Refunds for eligible cancellations go to the original payment method within five business days.",
    answer: "Customers can cancel an order within one hour of placing it. Eligible cancellations are refunded to the original payment method.",
    required: "After an order ships, it cannot be cancelled\nRefunds arrive within five business days",
  },
};

const form = document.querySelector("#check-form");
const referenceInput = document.querySelector("#reference");
const answerInput = document.querySelector("#answer");
const requiredInput = document.querySelector("#required-facts");
const button = document.querySelector("#check-button");
const results = document.querySelector("#results");
const errorBox = document.querySelector("#form-error");
const verdictLabels = {
  supported: "Supported",
  partially_supported: "Partially supported",
  unsupported: "Unsupported",
  contradicted: "Contradicted",
  off_topic: "Off topic",
};

function updateCount(input, output, max) {
  output.textContent = `${input.value.length.toLocaleString()} / ${max.toLocaleString()}`;
}

referenceInput.addEventListener("input", () => updateCount(referenceInput, document.querySelector("#reference-count"), 50000));
answerInput.addEventListener("input", () => updateCount(answerInput, document.querySelector("#answer-count"), 10000));

document.querySelector("#example-select").addEventListener("change", (event) => {
  const example = examples[event.target.value];
  if (!example) return;
  referenceInput.value = example.reference;
  answerInput.value = example.answer;
  requiredInput.value = example.required;
  updateCount(referenceInput, document.querySelector("#reference-count"), 50000);
  updateCount(answerInput, document.querySelector("#answer-count"), 10000);
  errorBox.hidden = true;
});

function makeVerdictBadge(verdict) {
  const badge = document.createElement("span");
  badge.className = `verdict-pill ${verdict === "partially_supported" ? "partial" : verdict.replaceAll("_", "-")}`;
  badge.textContent = verdictLabels[verdict] || verdict;
  return badge;
}

function renderClaim(claim, index) {
  const card = document.createElement("article");
  card.className = "claim-card";
  const top = document.createElement("div");
  top.className = "claim-top";
  const text = document.createElement("p");
  text.className = "claim-text";
  text.textContent = `${index + 1}. ${claim.claim}`;
  top.append(text, makeVerdictBadge(claim.verdict));
  card.append(top);

  const coverage = document.createElement("div");
  coverage.className = "coverage-row";
  const label = document.createElement("span");
  label.className = "coverage-label";
  label.textContent = "Term coverage";
  const track = document.createElement("span");
  track.className = "coverage-track";
  const fill = document.createElement("span");
  fill.className = "coverage-fill";
  fill.style.width = `${Math.round(claim.coverage * 100)}%`;
  track.append(fill);
  const value = document.createElement("span");
  value.className = "coverage-value";
  value.textContent = `${Math.round(claim.coverage * 100)}%`;
  coverage.append(label, track, value);
  card.append(coverage);

  const explanation = document.createElement("p");
  explanation.className = "claim-explanation";
  explanation.textContent = claim.explanation;
  card.append(explanation);

  const evidence = document.createElement("blockquote");
  evidence.className = "evidence";
  const evidenceLabel = document.createElement("span");
  evidenceLabel.className = "evidence-label";
  evidenceLabel.textContent = "MATCHING REFERENCE";
  evidence.append(evidenceLabel);
  if (claim.evidence.length) {
    evidence.append(document.createTextNode(claim.evidence.join(" ")));
  } else {
    const noEvidence = document.createElement("span");
    noEvidence.className = "no-evidence";
    noEvidence.textContent = "No matching reference sentence found.";
    evidence.append(noEvidence);
  }
  card.append(evidence);
  return card;
}

function renderReport(report) {
  const overall = document.querySelector("#overall-badge");
  overall.className = `overall-badge ${report.overall_verdict}`;
  overall.textContent = `Overall: ${verdictLabels[report.overall_verdict] || report.overall_verdict}`;

  const counts = Object.fromEntries(Object.keys(verdictLabels).map((key) => [key, 0]));
  report.claims.forEach((claim) => { counts[claim.verdict] = (counts[claim.verdict] || 0) + 1; });
  const summary = document.querySelector("#summary");
  summary.replaceChildren();
  [
    ["supported", "Supported"],
    ["partially_supported", "Partial"],
    ["unsupported", "Unsupported"],
    ["contradicted", "Contradicted"],
    ["off_topic", "Off topic"],
  ].forEach(([key, label]) => {
    const item = document.createElement("div");
    item.className = "summary-item";
    const number = document.createElement("strong");
    number.className = `s-${key.replaceAll("_", "-")}`;
    number.textContent = counts[key] || 0;
    const caption = document.createElement("span");
    caption.textContent = label;
    item.append(number, caption);
    summary.append(item);
  });

  const missingPanel = document.querySelector("#missing-panel");
  missingPanel.replaceChildren();
  if (report.missing_required_facts.length) {
    const heading = document.createElement("h3");
    heading.textContent = "Required facts that may be missing";
    const list = document.createElement("ul");
    report.missing_required_facts.forEach((fact) => {
      const item = document.createElement("li");
      item.textContent = fact;
      list.append(item);
    });
    missingPanel.append(heading, list);
    missingPanel.hidden = false;
  } else if (requiredInput.value.trim()) {
    const ok = document.createElement("p");
    ok.className = "missing-ok";
    ok.textContent = "All listed required facts appear to be mentioned. This checks word presence, not whether the fact is stated correctly.";
    missingPanel.append(ok);
    missingPanel.hidden = false;
  } else {
    missingPanel.hidden = true;
  }

  document.querySelector("#claim-count").textContent = `${report.claim_count} ${report.claim_count === 1 ? "claim" : "claims"}`;
  const list = document.querySelector("#claim-list");
  list.replaceChildren(...report.claims.map(renderClaim));
  results.hidden = false;
  results.scrollIntoView({ behavior: "smooth", block: "start" });
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  errorBox.hidden = true;
  button.disabled = true;
  button.querySelector(".button-label").textContent = "Checking…";
  const requiredFacts = requiredInput.value.split(/\n+/).map((fact) => fact.trim()).filter(Boolean);
  try {
    const response = await fetch("/check", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ reference: referenceInput.value, answer: answerInput.value, required_facts: requiredFacts }),
    });
    const body = await response.json();
    if (!response.ok) {
      const detail = Array.isArray(body.detail) ? body.detail.map((item) => item.msg).join("; ") : body.detail;
      throw new Error(detail || "The request could not be checked.");
    }
    renderReport(body);
  } catch (error) {
    errorBox.textContent = error.message || "Could not reach the checker. Make sure the local server is running and try again.";
    errorBox.hidden = false;
  } finally {
    button.disabled = false;
    button.querySelector(".button-label").textContent = "Check answer";
  }
});

document.querySelector("#example-select").dispatchEvent(new Event("change"));
