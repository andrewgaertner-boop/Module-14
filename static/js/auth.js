/* register + login forms – client checks, then POST JSON, store JWT */

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const MIN_PASSWORD_LENGTH = 8;
const TOKEN_KEY = "jwt_token";

function showMessage(el, text, type) {
  el.textContent = text;
  el.className = "message show " + type;
}

function clearMessage(el) {
  el.textContent = "";
  el.className = "message";
}

function storeToken(token) {
  localStorage.setItem(TOKEN_KEY, token);
}

function getStoredToken() {
  return localStorage.getItem(TOKEN_KEY);
}

function validateEmail(email) {
  if (!email || !email.trim()) return "Email is required.";
  if (!EMAIL_RE.test(email.trim())) return "Please enter a valid email address.";
  return null;
}

function validatePassword(password) {
  if (!password) return "Password is required.";
  if (password.length < MIN_PASSWORD_LENGTH) {
    return "Password must be at least " + MIN_PASSWORD_LENGTH + " characters.";
  }
  return null;
}

function parseErrorDetail(data) {
  if (!data) return "Something went wrong.";
  if (typeof data.error === "string") return data.error;
  if (typeof data.detail === "string") return data.detail;
  if (Array.isArray(data.detail)) {
    return data.detail.map(function (item) {
      return item.msg || JSON.stringify(item);
    }).join("; ");
  }
  return "Something went wrong.";
}

async function postJson(url, body) {
  const response = await fetch(url, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Accept: "application/json",
    },
    body: JSON.stringify(body),
  });

  let data = {};
  try {
    data = await response.json();
  } catch (err) {
    data = {};
  }
  return { response: response, data: data };
}

function initRegisterForm() {
  const form = document.getElementById("register-form");
  const message = document.getElementById("message");
  if (!form || !message) return;

  form.addEventListener("submit", async function (event) {
    event.preventDefault();
    clearMessage(message);

    const email = document.getElementById("email").value.trim();
    const password = document.getElementById("password").value;
    const confirmEl = document.getElementById("confirm-password");
    const confirm = confirmEl ? confirmEl.value : undefined;

    const emailError = validateEmail(email);
    if (emailError) {
      showMessage(message, emailError, "error");
      return;
    }

    const passwordError = validatePassword(password);
    if (passwordError) {
      showMessage(message, passwordError, "error");
      return;
    }

    if (confirm !== undefined && password !== confirm) {
      showMessage(message, "Passwords do not match.", "error");
      return;
    }

    const submitBtn = form.querySelector('button[type="submit"]');
    submitBtn.disabled = true;

    try {
      const result = await postJson("/register", {
        email: email,
        password: password,
      });

      if (result.response.status === 201 || result.response.status === 200) {
        if (result.data.access_token) {
          storeToken(result.data.access_token);
        }
        showMessage(
          message,
          result.data.message || "Registration successful.",
          "success"
        );
        window.location.href = "/app";
        return;
      } else {
        showMessage(message, parseErrorDetail(result.data), "error");
      }
    } catch (err) {
      showMessage(message, "Could not reach the server: " + err.message, "error");
    } finally {
      submitBtn.disabled = false;
    }
  });
}

function initLoginForm() {
  const form = document.getElementById("login-form");
  const message = document.getElementById("message");
  if (!form || !message) return;

  form.addEventListener("submit", async function (event) {
    event.preventDefault();
    clearMessage(message);

    const email = document.getElementById("email").value.trim();
    const password = document.getElementById("password").value;

    const emailError = validateEmail(email);
    if (emailError) {
      showMessage(message, emailError, "error");
      return;
    }

    if (!password) {
      showMessage(message, "Password is required.", "error");
      return;
    }

    const submitBtn = form.querySelector('button[type="submit"]');
    submitBtn.disabled = true;

    try {
      const result = await postJson("/login", {
        email: email,
        password: password,
      });

      if (result.response.ok && result.data.access_token) {
        storeToken(result.data.access_token);
        showMessage(
          message,
          result.data.message || "Login successful.",
          "success"
        );
        window.location.href = "/app";
        return;
      } else if (result.response.status === 401) {
        showMessage(message, "Invalid credentials.", "error");
      } else {
        showMessage(message, parseErrorDetail(result.data), "error");
      }
    } catch (err) {
      showMessage(message, "Could not reach the server: " + err.message, "error");
    } finally {
      submitBtn.disabled = false;
    }
  });
}

document.addEventListener("DOMContentLoaded", function () {
  initRegisterForm();
  initLoginForm();
});

window.AuthApp = {
  getStoredToken: getStoredToken,
  TOKEN_KEY: TOKEN_KEY,
  MIN_PASSWORD_LENGTH: MIN_PASSWORD_LENGTH,
};
