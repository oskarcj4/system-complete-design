const CLIENT_ID = "210697658592-bs6299p5v2213o35ol6i4c7i1h7uh1cq.apps.googleusercontent.com";
const REDIRECT_URI = `${window.location.origin}${window.location.pathname}`;
const SCOPE = "https://www.googleapis.com/auth/drive.appdata";
const TOKEN_KEY = "sd-gdrive-token";

let accessToken = null;
let expiresAt = 0;

function base64UrlEncode(buffer) {
  const bytes = new Uint8Array(buffer);
  let binary = "";
  for (const b of bytes) binary += String.fromCharCode(b);
  return btoa(binary).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

function randomVerifier(length = 64) {
  const chars = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~";
  const arr = new Uint8Array(length);
  crypto.getRandomValues(arr);
  return Array.from(arr, (n) => chars[n % chars.length]).join("");
}

async function createCodeChallenge(verifier) {
  const data = new TextEncoder().encode(verifier);
  const digest = await crypto.subtle.digest("SHA-256", data);
  return base64UrlEncode(digest);
}

/* El token vive en memoria y, para no pedir el login en cada recarga, también en
   sessionStorage hasta que vence (se borra al cerrar la pestaña). Su alcance es solo
   drive.appdata: la carpeta oculta de esta aplicación, no el resto del Drive. */
function storeToken(token, expiresInSeconds) {
  accessToken = token;
  // Un minuto de margen para no usar un token a punto de vencer.
  expiresAt = Date.now() + Math.max(0, (Number(expiresInSeconds) || 3600) - 60) * 1000;
  try {
    sessionStorage.setItem(TOKEN_KEY, JSON.stringify({ token, expiresAt }));
  } catch (e) { /* sin almacenamiento: queda en memoria */ }
}

function loadStoredToken() {
  try {
    const raw = sessionStorage.getItem(TOKEN_KEY);
    if (!raw) return;
    const data = JSON.parse(raw);
    if (data && data.token && data.expiresAt > Date.now()) {
      accessToken = data.token;
      expiresAt = data.expiresAt;
    } else {
      sessionStorage.removeItem(TOKEN_KEY);
    }
  } catch (e) { /* sin almacenamiento */ }
}

export async function startGoogleLogin() {
  const verifier = randomVerifier();
  const challenge = await createCodeChallenge(verifier);
  sessionStorage.setItem("pkce_verifier", verifier);

  const params = new URLSearchParams({
    client_id: CLIENT_ID,
    redirect_uri: REDIRECT_URI,
    response_type: "code",
    scope: SCOPE,
    code_challenge: challenge,
    code_challenge_method: "S256",
    access_type: "online",
  });

  window.location.assign(`https://accounts.google.com/o/oauth2/v2/auth?${params.toString()}`);
}

/* true si la URL actual es la vuelta de Google (con code o con error). */
export function isOAuthCallback() {
  const params = new URLSearchParams(window.location.search);
  return params.has("code") || params.has("error");
}

export async function completeGoogleLoginIfCallback() {
  const params = new URLSearchParams(window.location.search);
  const code = params.get("code");
  const verifier = sessionStorage.getItem("pkce_verifier");

  if (params.has("error")) {
    sessionStorage.removeItem("pkce_verifier");
    window.history.replaceState({}, document.title, window.location.pathname);
    throw new Error(`Google rechazó el login: ${params.get("error")}`);
  }

  if (!code || !verifier) return null;

  const body = new URLSearchParams({
    client_id: CLIENT_ID,
    grant_type: "authorization_code",
    code,
    redirect_uri: REDIRECT_URI,
    code_verifier: verifier,
  });

  const res = await fetch("https://oauth2.googleapis.com/token", {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: body.toString(),
  });

  sessionStorage.removeItem("pkce_verifier");
  window.history.replaceState({}, document.title, window.location.pathname);

  if (!res.ok) throw new Error("No se pudo intercambiar el code por access_token");

  const data = await res.json();
  storeToken(data.access_token, data.expires_in);
  return accessToken;
}

export function getAccessToken() {
  if (!accessToken) loadStoredToken();
  if (accessToken && expiresAt <= Date.now()) clearAccessToken();
  return accessToken;
}

export function clearAccessToken() {
  accessToken = null;
  expiresAt = 0;
  try { sessionStorage.removeItem(TOKEN_KEY); } catch (e) { /* sin almacenamiento */ }
}
