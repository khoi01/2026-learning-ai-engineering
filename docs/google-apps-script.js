/**
 * Bound this script to the class spreadsheet.
 * 1. Create tabs named Users, Progress and Lessons, or let setup() create them.
 * 2. Project Settings → Script properties → add SHEETS_SECRET.
 * 3. Deploy → New deployment → Web app.
 *    Execute as: Me
 *    Who has access: Anyone
 * 4. Put the web app URL and the same secret in the local .env file.
 * After editing this script, use Deploy → Manage deployments → Edit → New version.
 */

const USERS = "Users";
const PROGRESS = "Progress";
const LESSONS = "Lessons";
const USER_HEADERS = ["username", "role", "last_activity", "updated_at"];
const PROGRESS_HEADERS = [
  "username", "completed", "total", "exercises_passed", "percent",
  "current_lesson", "last_activity", "updated_at",
];
const LESSON_HEADERS = [
  "username", "slug", "is_completed", "completed_at", "exercise_passed", "last_visited_at",
];

function doPost(e) {
  const body = JSON.parse((e.postData && e.postData.contents) || "{}");
  const secret = PropertiesService.getScriptProperties().getProperty("SHEETS_SECRET");
  if (!secret || body.secret !== secret) {
    return json_({ ok: false, error: "unauthorized" });
  }
  setup_();
  if (body.action === "roster") {
    return json_({ ok: true, users: read_(USERS), progress: read_(PROGRESS) });
  }
  if (body.action === "progress") {
    const username = String(body.username || "").trim();
    if (!username) {
      return json_({ ok: false, error: "missing username" });
    }
    return json_({ ok: true, lessons: lessonsFor_(username) });
  }
  if (body.action === "upsert") {
    if (!body.user || !body.progress || !body.user.username) {
      return json_({ ok: false, error: "missing user progress" });
    }
    upsert_(USERS, USER_HEADERS, body.user);
    upsert_(PROGRESS, PROGRESS_HEADERS, body.progress);
    replaceLessons_(body.user.username, body.lessons || []);
    return json_({ ok: true });
  }
  return json_({ ok: false, error: "unknown action" });
}

function setup_() {
  const book = SpreadsheetApp.getActiveSpreadsheet();
  ensureSheet_(book, USERS, USER_HEADERS);
  ensureSheet_(book, PROGRESS, PROGRESS_HEADERS);
  ensureSheet_(book, LESSONS, LESSON_HEADERS);
}

function ensureSheet_(book, name, headers) {
  const sheet = book.getSheetByName(name) || book.insertSheet(name);
  const first = sheet.getRange(1, 1, 1, headers.length).getValues()[0];
  if (first.join("") === "") {
    sheet.getRange(1, 1, 1, headers.length).setValues([headers]);
    sheet.setFrozenRows(1);
  }
}

function read_(name) {
  const sheet = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(name);
  const values = sheet.getDataRange().getValues();
  if (values.length < 2) return [];
  const headers = values[0].map(String);
  return values.slice(1).filter(function (row) {
    return String(row[0] || "").trim() !== "";
  }).map(function (row) {
    const item = {};
    headers.forEach(function (header, index) {
      item[header] = row[index];
    });
    return item;
  });
}

function lessonsFor_(username) {
  const key = String(username || "").trim().toLowerCase();
  return read_(LESSONS).filter(function (row) {
    return String(row.username || "").trim().toLowerCase() === key;
  });
}

function upsert_(name, headers, record) {
  const sheet = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(name);
  const values = sheet.getDataRange().getValues();
  const username = String(record.username || "").trim().toLowerCase();
  let rowIndex = -1;
  for (let i = 1; i < values.length; i++) {
    if (String(values[i][0] || "").trim().toLowerCase() === username) {
      rowIndex = i + 1;
      break;
    }
  }
  const row = headers.map(function (header) {
    return record[header] == null ? "" : record[header];
  });
  if (rowIndex === -1) {
    sheet.appendRow(row);
  } else {
    sheet.getRange(rowIndex, 1, 1, headers.length).setValues([row]);
  }
}

function replaceLessons_(username, lessons) {
  const sheet = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(LESSONS);
  const values = sheet.getDataRange().getValues();
  const key = String(username || "").trim().toLowerCase();
  const kept = [];
  for (let i = 1; i < values.length; i++) {
    if (String(values[i][0] || "").trim().toLowerCase() !== key) {
      kept.push(values[i]);
    }
  }
  const added = (lessons || []).map(function (lesson) {
    return LESSON_HEADERS.map(function (header) {
      if (header === "username") return username;
      return lesson[header] == null ? "" : lesson[header];
    });
  });
  const next = kept.concat(added);
  const width = LESSON_HEADERS.length;
  if (sheet.getLastRow() > 1) {
    sheet.getRange(2, 1, sheet.getLastRow() - 1, width).clearContent();
  }
  if (next.length) {
    sheet.getRange(2, 1, next.length, width).setValues(next);
  }
}

function json_(payload) {
  return ContentService.createTextOutput(JSON.stringify(payload)).setMimeType(
    ContentService.MimeType.JSON
  );
}
