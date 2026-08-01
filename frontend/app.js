// StudyTrack dashboard - single-process run mode: relative paths hit the
// same FastAPI server that serves this page. (Two-process mode would set
// API_BASE = "http://localhost:8000" instead.)
const API_BASE = "";

// ---------------------------------------------------------------------------
// Error banner helpers (visible on-page message, never just console/alert)
// ---------------------------------------------------------------------------
function showError(message) {
  const banner = document.getElementById("error-banner");
  banner.textContent = message;
  banner.classList.add("visible");
}

function clearError() {
  const banner = document.getElementById("error-banner");
  banner.textContent = "";
  banner.classList.remove("visible");
}

// ---------------------------------------------------------------------------
// Student card factory - built with document.createElement, not innerHTML
// ---------------------------------------------------------------------------
function createStudentCard(student) {
  const card = document.createElement("article");
  card.className = "student-card";
  card.dataset.id = student.id;

  const name = document.createElement("h3");
  name.textContent = student.name;

  const email = document.createElement("p");
  email.textContent = student.email;

  const ageText = document.createElement("p");
  ageText.className = "age-text";
  ageText.textContent = `Age: ${student.age}`;

  const ageInput = document.createElement("input");
  ageInput.type = "number";
  ageInput.min = "1";
  ageInput.value = student.age;
  ageInput.className = "age-input";

  const saveButton = document.createElement("button");
  saveButton.type = "button";
  saveButton.className = "save-age-btn";
  saveButton.textContent = "Save Age";

  const deleteButton = document.createElement("button");
  deleteButton.type = "button";
  deleteButton.className = "delete-btn";
  deleteButton.textContent = "Delete";

  const coursesHeading = document.createElement("p");
  coursesHeading.className = "courses-heading";
  coursesHeading.textContent = "Courses:";

  const courseList = document.createElement("ul");
  courseList.className = "course-list";

  card.append(name, email, ageText, ageInput, saveButton, deleteButton, coursesHeading, courseList);
  return card;
}

// ---------------------------------------------------------------------------
// Course enrollments - grouped client-side from GET /courses/, rendered
// into each student card's .course-list (populated after the roster loads).
// ---------------------------------------------------------------------------
let coursesByStudentId = {};

function groupCoursesByStudent(courses) {
  const grouped = {};
  for (const course of courses) {
    if (!grouped[course.student_id]) {
      grouped[course.student_id] = [];
    }
    grouped[course.student_id].push(course);
  }
  return grouped;
}

function renderCourseList(card, studentId) {
  const courseList = card.querySelector(".course-list");
  courseList.replaceChildren();
  const courses = coursesByStudentId[studentId] || [];

  if (courses.length === 0) {
    const empty = document.createElement("li");
    empty.className = "no-courses";
    empty.textContent = "No courses enrolled";
    courseList.appendChild(empty);
    return;
  }

  for (const course of courses) {
    const item = document.createElement("li");
    item.dataset.courseId = course.id;

    const label = document.createElement("span");
    label.textContent = `${course.course_name} (${course.credits} credits)`;

    const removeButton = document.createElement("button");
    removeButton.type = "button";
    removeButton.className = "delete-course-btn";
    removeButton.textContent = "Remove";

    item.append(label, removeButton);
    courseList.appendChild(item);
  }
}

async function loadCourses() {
  try {
    const response = await fetch(`${API_BASE}/courses/`);
    if (!response.ok) {
      throw new Error(`Backend responded with status ${response.status}`);
    }
    const courses = await response.json();
    coursesByStudentId = groupCoursesByStudent(courses);
    document.querySelectorAll(".student-card").forEach((card) => {
      renderCourseList(card, Number(card.dataset.id));
    });
    clearError();
  } catch (error) {
    showError("Could not load course enrollments. Is the StudyTrack backend running?");
  }
}

// ---------------------------------------------------------------------------
// Enroll-in-course student <select> - kept in sync with the roster.
// ---------------------------------------------------------------------------
function populateStudentSelect(students) {
  const select = document.getElementById("course-student-select");
  select.replaceChildren();

  const placeholder = document.createElement("option");
  placeholder.value = "";
  placeholder.disabled = true;
  placeholder.selected = true;
  placeholder.textContent = "Select a student...";
  select.appendChild(placeholder);

  for (const student of students) {
    const option = document.createElement("option");
    option.value = student.id;
    option.textContent = `${student.name} (ID ${student.id})`;
    select.appendChild(option);
  }
}

function addStudentOption(student) {
  const select = document.getElementById("course-student-select");
  const option = document.createElement("option");
  option.value = student.id;
  option.textContent = `${student.name} (ID ${student.id})`;
  select.appendChild(option);
}

function removeStudentOption(studentId) {
  const select = document.getElementById("course-student-select");
  const option = select.querySelector(`option[value="${studentId}"]`);
  if (option) option.remove();
}

// ---------------------------------------------------------------------------
// Initial roster load
// ---------------------------------------------------------------------------
async function loadRoster() {
  try {
    const response = await fetch(`${API_BASE}/students/`);
    if (!response.ok) {
      throw new Error(`Backend responded with status ${response.status}`);
    }
    const students = await response.json();
    const list = document.getElementById("roster-list");
    list.replaceChildren();
    for (const student of students) {
      list.appendChild(createStudentCard(student));
    }
    populateStudentSelect(students);
    clearError();
    await loadCourses(); // cards now exist, so course lists can be filled in
  } catch (error) {
    showError("Could not reach the StudyTrack backend. Is the server running?");
  }
}

// ---------------------------------------------------------------------------
// ONE delegated listener on #roster-list handles every Save Age / Delete
// ---------------------------------------------------------------------------
document.getElementById("roster-list").addEventListener("click", async (event) => {
  const card = event.target.closest(".student-card");
  if (!card) return;
  const studentId = card.dataset.id;

  if (event.target.classList.contains("save-age-btn")) {
    const newAge = Number(card.querySelector(".age-input").value);
    try {
      const response = await fetch(`${API_BASE}/students/${studentId}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ age: newAge }),
      });
      if (!response.ok) {
        throw new Error(`Backend responded with status ${response.status}`);
      }
      const updated = await response.json();
      card.querySelector(".age-text").textContent = `Age: ${updated.age}`;
      clearError();
    } catch (error) {
      showError("Could not save the new age. Check the value and that the backend is running.");
    }
  } else if (event.target.classList.contains("delete-btn")) {
    try {
      const response = await fetch(`${API_BASE}/students/${studentId}`, {
        method: "DELETE",
      });
      if (!response.ok) {
        throw new Error(`Backend responded with status ${response.status}`);
      }
      card.remove();
      removeStudentOption(studentId);
      delete coursesByStudentId[studentId];
      clearError();
    } catch (error) {
      showError("Could not delete this student. Is the StudyTrack backend running?");
    }
  } else if (event.target.classList.contains("delete-course-btn")) {
    const courseItem = event.target.closest("li");
    const courseId = courseItem.dataset.courseId;
    try {
      const response = await fetch(`${API_BASE}/courses/${courseId}`, {
        method: "DELETE",
      });
      if (!response.ok) {
        throw new Error(`Backend responded with status ${response.status}`);
      }
      coursesByStudentId[studentId] = (coursesByStudentId[studentId] || []).filter(
        (course) => String(course.id) !== String(courseId)
      );
      renderCourseList(card, Number(studentId));
      clearError();
    } catch (error) {
      showError("Could not remove this course. Is the StudyTrack backend running?");
    }
  }
});

// ---------------------------------------------------------------------------
// Add-student form: POST, then append the echoed record without a reload
// ---------------------------------------------------------------------------
document.getElementById("student-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const payload = {
    name: document.getElementById("name-input").value.trim(),
    email: document.getElementById("email-input").value.trim(),
    age: Number(document.getElementById("age-form-input").value),
  };
  try {
    const response = await fetch(`${API_BASE}/students/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!response.ok) {
      if (response.status === 409) {
        showError("A student with this email already exists.");
      } else if (response.status === 422) {
        showError("Invalid input: the email needs an '@' and age must be a positive number.");
      } else {
        showError(`Could not add the student (status ${response.status}).`);
      }
      return;
    }
    const created = await response.json();
    const newCard = createStudentCard(created);
    document.getElementById("roster-list").appendChild(newCard);
    coursesByStudentId[created.id] = [];
    renderCourseList(newCard, created.id);
    addStudentOption(created);
    event.target.reset();
    clearError();
  } catch (error) {
    showError("Could not reach the StudyTrack backend. Is the server running?");
  }
});

// ---------------------------------------------------------------------------
// Enroll-in-course form: POST /courses/, then update that student's card
// ---------------------------------------------------------------------------
document.getElementById("course-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const payload = {
    course_name: document.getElementById("course-name-input").value.trim(),
    credits: Number(document.getElementById("course-credits-input").value),
    student_id: Number(document.getElementById("course-student-select").value),
  };
  try {
    const response = await fetch(`${API_BASE}/courses/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!response.ok) {
      if (response.status === 422) {
        showError("Invalid course: credits must be between 1 and 6.");
      } else if (response.status === 404) {
        showError("Selected student no longer exists.");
      } else {
        showError(`Could not enroll in course (status ${response.status}).`);
      }
      return;
    }
    const created = await response.json();
    if (!coursesByStudentId[created.student_id]) {
      coursesByStudentId[created.student_id] = [];
    }
    coursesByStudentId[created.student_id].push(created);
    const card = document.querySelector(`.student-card[data-id="${created.student_id}"]`);
    if (card) {
      renderCourseList(card, created.student_id);
    }
    event.target.reset();
    clearError();
  } catch (error) {
    showError("Could not reach the StudyTrack backend. Is the server running?");
  }
});

// ---------------------------------------------------------------------------
// AI Helper - Summarize Notes
// ---------------------------------------------------------------------------
document.getElementById("summarize-btn").addEventListener("click", async () => {
  const text = document.getElementById("notes-input").value;
  try {
    const response = await fetch(`${API_BASE}/assistant/summarize`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: text }),
    });
    if (!response.ok) {
      throw new Error(`Backend responded with status ${response.status}`);
    }
    const summary = await response.json();

    const container = document.getElementById("summary-result");
    container.replaceChildren();

    const topic = document.createElement("p");
    topic.textContent = `Topic: ${summary.topic}`;

    const difficulty = document.createElement("p");
    difficulty.textContent = `Difficulty: ${summary.difficulty}`;

    const pointsTitle = document.createElement("p");
    pointsTitle.textContent = "Key points:";

    const pointsList = document.createElement("ul");
    for (const point of summary.key_points) {
      const item = document.createElement("li");
      item.textContent = point;
      pointsList.appendChild(item);
    }
    if (summary.key_points.length === 0) {
      const item = document.createElement("li");
      item.textContent = "(no sentences found in the input)";
      pointsList.appendChild(item);
    }

    container.append(topic, difficulty, pointsTitle, pointsList);
    clearError();
  } catch (error) {
    showError("Could not reach the StudyTrack AI assistant. Is the server running?");
  }
});

// ---------------------------------------------------------------------------
// AI Helper - My Notes (persistent notes, saved to the database)
// ---------------------------------------------------------------------------
function createNoteListItem(note) {
  const item = document.createElement("li");
  item.dataset.id = note.id;

  const text = document.createElement("span");
  text.textContent = note.text;

  const deleteButton = document.createElement("button");
  deleteButton.type = "button";
  deleteButton.className = "delete-note-btn";
  deleteButton.textContent = "Delete";

  item.append(text, deleteButton);
  return item;
}

async function loadNotes() {
  try {
    const response = await fetch(`${API_BASE}/notes/`);
    if (!response.ok) {
      throw new Error(`Backend responded with status ${response.status}`);
    }
    const savedNotes = await response.json();
    const list = document.getElementById("notes-list");
    list.replaceChildren();
    for (const note of savedNotes) {
      list.appendChild(createNoteListItem(note));
    }
    clearError();
  } catch (error) {
    showError("Could not load your saved notes. Is the StudyTrack backend running?");
  }
}

document.getElementById("save-note-btn").addEventListener("click", async () => {
  const textarea = document.getElementById("note-save-input");
  const text = textarea.value.trim();
  if (!text) {
    showError("Type something before saving a note.");
    return;
  }
  try {
    const response = await fetch(`${API_BASE}/notes/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text }),
    });
    if (!response.ok) {
      throw new Error(`Backend responded with status ${response.status}`);
    }
    const created = await response.json();
    document.getElementById("notes-list").appendChild(createNoteListItem(created));
    textarea.value = "";
    clearError();
  } catch (error) {
    showError("Could not save the note. Is the StudyTrack backend running?");
  }
});

// ONE delegated listener on #notes-list handles every Delete button.
document.getElementById("notes-list").addEventListener("click", async (event) => {
  if (!event.target.classList.contains("delete-note-btn")) return;
  const item = event.target.closest("li");
  const noteId = item.dataset.id;
  try {
    const response = await fetch(`${API_BASE}/notes/${noteId}`, { method: "DELETE" });
    if (!response.ok) {
      throw new Error(`Backend responded with status ${response.status}`);
    }
    item.remove();
    clearError();
  } catch (error) {
    showError("Could not delete this note. Is the StudyTrack backend running?");
  }
});

// ---------------------------------------------------------------------------
// AI Helper - Search Notes. Assignment-spec endpoint: fixed 5-note demo
// list, mock word-vector matching, plain array response.
// ---------------------------------------------------------------------------
document.getElementById("search-notes-btn").addEventListener("click", async () => {
  const query = document.getElementById("note-query").value;
  try {
    const response = await fetch(
      `${API_BASE}/assistant/search?query=${encodeURIComponent(query)}`
    );
    if (!response.ok) {
      throw new Error(`Backend responded with status ${response.status}`);
    }
    const results = await response.json();

    const list = document.getElementById("search-results");
    list.replaceChildren();
    for (const result of results) {
      const item = document.createElement("li");
      const score = document.createElement("span");
      score.className = "score-badge";
      score.textContent = `[score ${result.score}] `;
      const text = document.createElement("span");
      text.textContent = result.text;
      item.append(score, text);
      list.appendChild(item);
    }
    clearError();
  } catch (error) {
    showError("Could not reach the StudyTrack AI assistant. Is the server running?");
  }
});

// ---------------------------------------------------------------------------
// AI Helper - Search My Notes. Real feature: persistent notes, backend
// picks the engine per request:
//   "semantic" -> real Gemini embeddings (catches meaning/synonyms)
//   "keyword"  -> hand-rolled TF-IDF fallback (no key configured, or Gemini
//                 call failed) - always works, never breaks the search box.
// ---------------------------------------------------------------------------
document.getElementById("search-my-notes-btn").addEventListener("click", async () => {
  const query = document.getElementById("my-notes-query").value;
  try {
    const response = await fetch(
      `${API_BASE}/notes/search?query=${encodeURIComponent(query)}`
    );
    if (!response.ok) {
      throw new Error(`Backend responded with status ${response.status}`);
    }
    const { mode, results } = await response.json();

    const list = document.getElementById("my-notes-search-results");
    list.replaceChildren();

    const modeLabel = document.getElementById("search-mode-label");
    modeLabel.textContent =
      mode === "semantic"
        ? "Semantic search (Gemini embeddings)"
        : "Keyword search (TF-IDF)";

    for (const result of results) {
      const item = document.createElement("li");
      const score = document.createElement("span");
      score.className = "score-badge";
      score.textContent = `[score ${result.score}] `;
      const text = document.createElement("span");
      text.textContent = result.text;
      item.append(score, text);
      list.appendChild(item);
    }
    clearError();
  } catch (error) {
    showError("Could not reach the StudyTrack AI assistant. Is the server running?");
  }
});

// Kick off the initial load.
loadRoster();
loadNotes();
