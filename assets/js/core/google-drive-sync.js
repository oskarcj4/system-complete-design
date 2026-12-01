/* Guarda el progreso del curso en la carpeta oculta de la aplicación en Google Drive
   (appDataFolder). Un solo archivo, progreso.json, que se crea la primera vez y
   después se reemplaza. Solo lo ve esta aplicación: no aparece en el Drive del usuario. */

const FILE_NAME = "progreso.json";
const DRIVE = "https://www.googleapis.com/drive/v3/files";
const UPLOAD = "https://www.googleapis.com/upload/drive/v3/files";

/* Claves de localStorage que forman el progreso: módulos, quizzes y checkpoints
   (core/progress.js) y comprobaciones y repositorios de las guías (pages/project-state.js). */
const PROGRESS_KEYS = {
  course: "sd-course-v1",
  projects: "sd-projects-v1",
};

export class DriveAuthError extends Error {}

function readKey(key) {
  try {
    const raw = window.localStorage.getItem(key);
    return raw ? JSON.parse(raw) : null;
  } catch (e) {
    return null;
  }
}

/* Todo el progreso de este navegador, con la página desde la que se exportó. */
export function collectProgress() {
  const course = readKey(PROGRESS_KEYS.course) || (window.SD && SD.progress ? SD.progress.all() : null);
  return {
    v: 1,
    exportedAt: new Date().toISOString(),
    source: `${window.location.origin}${window.location.pathname}`,
    course,
    projects: readKey(PROGRESS_KEYS.projects) || {},
  };
}

async function driveFetch(token, url, options = {}) {
  const res = await fetch(url, {
    ...options,
    headers: { Authorization: `Bearer ${token}`, ...(options.headers || {}) },
  });
  if (res.status === 401) throw new DriveAuthError("El token de Google venció o fue revocado");
  if (!res.ok) {
    const detail = await res.text().catch(() => "");
    throw new Error(`Drive respondió ${res.status}: ${detail.slice(0, 200)}`);
  }
  return res;
}

async function findFileId(token) {
  const params = new URLSearchParams({
    spaces: "appDataFolder",
    q: `name = '${FILE_NAME}' and trashed = false`,
    fields: "files(id, modifiedTime)",
    orderBy: "modifiedTime desc",
    pageSize: "1",
  });
  const res = await driveFetch(token, `${DRIVE}?${params}`);
  const data = await res.json();
  return data.files && data.files.length ? data.files[0].id : null;
}

async function createFile(token, json) {
  const boundary = `sd-${crypto.getRandomValues(new Uint32Array(2)).join("")}`;
  const metadata = { name: FILE_NAME, parents: ["appDataFolder"], mimeType: "application/json" };
  const body =
    `--${boundary}\r\n` +
    "Content-Type: application/json; charset=UTF-8\r\n\r\n" +
    `${JSON.stringify(metadata)}\r\n` +
    `--${boundary}\r\n` +
    "Content-Type: application/json; charset=UTF-8\r\n\r\n" +
    `${json}\r\n` +
    `--${boundary}--`;
  const res = await driveFetch(token, `${UPLOAD}?uploadType=multipart&fields=id,modifiedTime`, {
    method: "POST",
    headers: { "Content-Type": `multipart/related; boundary=${boundary}` },
    body,
  });
  return res.json();
}

async function updateFile(token, id, json) {
  const res = await driveFetch(token, `${UPLOAD}/${encodeURIComponent(id)}?uploadType=media&fields=id,modifiedTime`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json; charset=UTF-8" },
    body: json,
  });
  return res.json();
}

/* Sube el progreso: actualiza progreso.json si ya existe, o lo crea. */
export async function saveProgressToDrive(token) {
  const json = JSON.stringify(collectProgress());
  const id = await findFileId(token);
  return id ? updateFile(token, id, json) : createFile(token, json);
}
