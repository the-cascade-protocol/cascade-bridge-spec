"use strict";
const ROLES = [
  ["input", "The input"],
  ["expectedGraph", "The graph expected"],
  ["expectedFindings", "The findings expected"],
];

function fill(body, testCase) {
  for (const [role, heading] of ROLES) {
    const file = testCase[role];
    if (!file) continue;
    const where = document.createElement("a");
    where.href = file.link;
    where.textContent = file.file;
    const title = document.createElement("h4");
    title.append(heading + " · ", where);
    const text = document.createElement("pre");
    text.textContent = file.text;
    body.append(title, text);
  }
}

for (const opened of document.querySelectorAll("details[data-case]")) {
  opened.addEventListener("toggle", () => {
    if (!opened.open || opened.dataset.read) return;
    opened.dataset.read = "1";
    fetch(opened.dataset.case)
      .then((response) => {
        if (!response.ok) throw new Error(response.statusText);
        return response.json();
      })
      .then((testCase) => fill(opened, testCase))
      .catch(() => {
        delete opened.dataset.read;
        opened.append("The test case could not be read.");
      });
  });
}
