// Login page (spec Goal 1): one form for every role, then the role's home.
import { login, saveAuth, loadAuth } from "./src/auth.js";
import { homeFor } from "./src/roles.js";

const $ = (id) => document.getElementById(id);

const already = loadAuth(localStorage);
if (already) location.replace(homeFor(already.role));

$("login-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  $("login-error").textContent = "";
  try {
    const auth = await login((...x) => fetch(...x), $("username").value, $("password").value);
    saveAuth(localStorage, auth);
    location.replace(homeFor(auth.role));
  } catch (err) {
    // auth.js words a 401 in English for the older pages
    $("login-error").textContent = /wrong username or password/.test(err.message)
      ? "Nama pengguna atau kata sandi salah."
      : err.message;
  }
});

window.prataLoaded = true;
