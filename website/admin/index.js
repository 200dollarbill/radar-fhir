// Admin home: the shell only until project 2 adds the dashboard.
import { clearAuth } from "../src/auth.js";
import { renderNav } from "../src/nav.js";
import { enforceRole, LOGIN } from "../src/roles.js";

const auth = enforceRole(location, localStorage);
if (auth) {
  renderNav(document.getElementById("topnav"), {
    path: location.pathname, auth,
    onLogout: () => { clearAuth(localStorage); location.replace(LOGIN); },
  });
}

window.prataLoaded = true;
