// workbench.js — the only script in the workbench. It does six small jobs.
// Everything else on a page is plain HTML sent by the server.
//
//   Job 1   a dropdown that sends its form as soon as it changes
//   Job 2   a dropdown that shows one block out of several
//   Job 3   Golden set: list the sections ticked in the reader
//   Job 4   Question helper: a tick box that ticks a whole group
//   Job 5   Question helper: say how much text the ticked sections come to
//   Job 6   a button that says it is busy while the server works


// ─── Job 1: a dropdown marked data-submit-on-change sends its form at once ───
// Used by the project dropdown, the question picker, "Copy settings from"
// and the two run pickers on the Compare screen.

document.querySelectorAll("[data-submit-on-change]").forEach(function (dropdown) {
  dropdown.addEventListener("change", function () {
    dropdown.form.submit();
  });
});


// ─── Job 2: a dropdown marked data-shows="x" shows one block of group "x" ────
// Every block of the group is already on the page, hidden. The block whose
// data-name equals the dropdown's value is un-hidden.
//
//   <select data-shows="documents"> ... </select>
//   <article data-group="documents" data-name="hr-leave-policy" hidden> ... </article>
//
// Used by the document readers, and by the Run screen to show the settings of
// the method chosen for each stage.

function showChosenBlock(dropdown) {
  const blocks = document.querySelectorAll('[data-group="' + dropdown.dataset.shows + '"]');
  blocks.forEach(function (block) {
    block.hidden = block.dataset.name !== dropdown.value;
  });
}

document.querySelectorAll("[data-shows]").forEach(function (dropdown) {
  dropdown.addEventListener("change", function () {
    showChosenBlock(dropdown);
  });
  showChosenBlock(dropdown);
});


// ─── Job 3 (Golden set screen): list the sections ticked in the reader ───────
// "Where the answer lives" shows one small button per ticked section.
// Pressing it opens that section in the reader.

const tickedList = document.getElementById("ticked-sections");
const documentPicker = document.getElementById("document-picker");
const tickBoxes = document.querySelectorAll('input[name="sources"]');

function openDocument(docId) {
  documentPicker.value = docId;
  showChosenBlock(documentPicker);
}

function listTickedSections() {
  tickedList.replaceChildren();

  tickBoxes.forEach(function (box) {
    if (!box.checked) {
      return;
    }
    const chip = document.createElement("button");
    chip.type = "button";
    chip.className = "chip";
    chip.textContent = box.dataset.label;
    chip.addEventListener("click", function () {
      openDocument(box.dataset.doc);
      box.closest(".passage").scrollIntoView({ block: "nearest" });
    });
    tickedList.append(chip);
  });
}

// Only the Golden set screen has the list, so only there is this job set up.
if (tickedList) {
  tickBoxes.forEach(function (box) {
    box.addEventListener("change", listTickedSections);
  });

  // When the page opens: show the document of the first ticked section, if there is one.
  const firstTicked = document.querySelector('input[name="sources"]:checked');
  if (firstTicked) {
    openDocument(firstTicked.dataset.doc);
  }
  listTickedSections();
}


// ─── Job 4 (Question helper): a tick box that ticks a whole group ────────────
// A box marked data-ticks-group ticks, or unticks, every box inside the nearest
// element marked data-tick-group around it.
//
//   <details data-tick-group>
//     <input type="checkbox" data-ticks-group>             the document's box
//     <input type="checkbox" name="sections" value="…">    one box per section
//   </details>
//
// Groups can sit inside each other: "All documents" holds every document.
// Only the section boxes are sent with the form.

const groupBoxes = document.querySelectorAll("[data-ticks-group]");
const sectionBoxes = document.querySelectorAll('input[name="sections"]');

function sectionBoxesOf(groupBox) {
  const group = groupBox.closest("[data-tick-group]");
  return Array.from(group.querySelectorAll('input[name="sections"]'));
}

// A group box is ticked when all of its sections are, and half-ticked when some are.
function showGroupBox(groupBox) {
  const boxes = sectionBoxesOf(groupBox);
  const ticked = boxes.filter(function (box) { return box.checked; }).length;

  groupBox.checked = boxes.length > 0 && ticked === boxes.length;
  groupBox.indeterminate = ticked > 0 && ticked < boxes.length;
}

function afterTicking() {
  groupBoxes.forEach(showGroupBox);
  showSendEstimate();
}

groupBoxes.forEach(function (groupBox) {
  groupBox.addEventListener("change", function () {
    sectionBoxesOf(groupBox).forEach(function (box) {
      box.checked = groupBox.checked;
    });
    afterTicking();
  });
});

sectionBoxes.forEach(function (box) {
  box.addEventListener("change", afterTicking);
});


// ─── Job 5 (Question helper): how much text do the ticked sections come to ───
// Each section box carries its number of words (data-words). Each model in the
// dropdown carries its price for a million tokens sent (data-price-in).
// The sections are sent once for each difficulty ticked (see draft_live() in
// src/eval/question_helper.py), so the cost is counted that many times.

const sendEstimate = document.getElementById("send-estimate");
const modelPicker = document.getElementById("model");
const difficultyBoxes = document.querySelectorAll('input[name="difficulties"]');
const WORDS_PER_TOKEN = 0.75;      // a common rule of thumb for English text

function showSendEstimate() {
  let words = 0;
  sectionBoxes.forEach(function (box) {
    if (box.checked) {
      words += Number(box.dataset.words);
    }
  });

  let requests = 0;
  difficultyBoxes.forEach(function (box) {
    if (box.checked) {
      requests += 1;
    }
  });

  const tokens = Math.round(words / WORDS_PER_TOKEN) * requests;
  const pricePerMillion = Number(modelPicker.selectedOptions[0].dataset.priceIn);
  const dollars = tokens * pricePerMillion / 1000000;

  if (words === 0) {
    sendEstimate.textContent = "Nothing ticked yet.";
  } else if (pricePerMillion === 0) {
    sendEstimate.textContent = words.toLocaleString() + " words ticked.";
  } else {
    sendEstimate.textContent =
      words.toLocaleString() + " words, sent once for each difficulty ticked: roughly " +
      tokens.toLocaleString() + " tokens, $" + dollars.toFixed(4) +
      " with this model, plus the replies.";
  }
}

// Only the Question helper screen has the estimate line, so only there is this set up.
if (sendEstimate) {
  modelPicker.addEventListener("change", showSendEstimate);
  difficultyBoxes.forEach(function (box) {
    box.addEventListener("change", showSendEstimate);
  });
  afterTicking();
}


// ─── Job 6: a button marked data-busy says so while the server works ─────────
// Asking a model can take half a minute. The button shows its data-busy text
// and cannot be pressed twice, so one request is not sent, and paid for, twice.

document.querySelectorAll("button[data-busy]").forEach(function (button) {
  button.form.addEventListener("submit", function () {
    button.disabled = true;
    button.textContent = button.dataset.busy;
  });
});
