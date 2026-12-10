/* BREAD UI for /calculations – needs jwt_token in localStorage */

const OPS = ["add", "subtract", "multiply", "divide"];

function authHeaders() {
  const token = getStoredToken();
  return {
    "Content-Type": "application/json",
    Accept: "application/json",
    Authorization: "Bearer " + token,
  };
}

function requireAuth() {
  if (!getStoredToken()) {
    window.location.replace("/login");
    return false;
  }
  return true;
}

function clearToken() {
  localStorage.removeItem(TOKEN_KEY);
}

async function api(method, url, body) {
  const opts = { method: method, headers: authHeaders() };
  if (body !== undefined) {
    opts.body = JSON.stringify(body);
  }
  const response = await fetch(url, opts);
  let data = {};
  try {
    data = await response.json();
  } catch (err) {
    data = {};
  }
  return { response: response, data: data };
}

function validateCalcInput(operation, aRaw, bRaw) {
  if (!OPS.includes(operation)) {
    return "Pick a valid operation.";
  }
  if (aRaw === "" || bRaw === "") {
    return "Both numbers are required.";
  }
  const a = Number(aRaw);
  const b = Number(bRaw);
  if (!Number.isFinite(a) || !Number.isFinite(b)) {
    return "A and B must be numbers.";
  }
  if (operation === "divide" && b === 0) {
    return "Cannot divide by zero.";
  }
  return null;
}

function resetForm() {
  document.getElementById("calc-id").value = "";
  document.getElementById("operation").value = "add";
  document.getElementById("operand-a").value = "";
  document.getElementById("operand-b").value = "";
  document.getElementById("form-title").textContent = "Add";
  document.getElementById("calc-submit").textContent = "Add";
  document.getElementById("cancel-edit").hidden = true;
}

function fillEditForm(calc) {
  document.getElementById("calc-id").value = String(calc.id);
  document.getElementById("operation").value = calc.operation;
  document.getElementById("operand-a").value = String(calc.a);
  document.getElementById("operand-b").value = String(calc.b);
  document.getElementById("form-title").textContent = "Edit #" + calc.id;
  document.getElementById("calc-submit").textContent = "Save";
  document.getElementById("cancel-edit").hidden = false;
}

function showDetail(calc) {
  const panel = document.getElementById("detail-panel");
  const dl = document.getElementById("calc-detail");
  panel.hidden = false;
  dl.innerHTML =
    "<dt>ID</dt><dd id=\"detail-id\">" + calc.id + "</dd>" +
    "<dt>Operation</dt><dd>" + calc.operation + "</dd>" +
    "<dt>A</dt><dd>" + calc.a + "</dd>" +
    "<dt>B</dt><dd>" + calc.b + "</dd>" +
    "<dt>Result</dt><dd id=\"detail-result\">" + calc.result + "</dd>";
}

function renderRows(items) {
  const tbody = document.getElementById("calc-tbody");
  if (!items.length) {
    tbody.innerHTML = '<tr><td colspan="6" class="empty">No calculations yet.</td></tr>';
    return;
  }

  tbody.innerHTML = items
    .map(function (c) {
      return (
        "<tr data-id=\"" + c.id + "\">" +
        "<td>" + c.id + "</td>" +
        "<td>" + c.operation + "</td>" +
        "<td>" + c.a + "</td>" +
        "<td>" + c.b + "</td>" +
        "<td>" + c.result + "</td>" +
        "<td><div class=\"row-actions\">" +
        "<button type=\"button\" class=\"btn-read\" data-action=\"read\" data-id=\"" + c.id + "\">Read</button>" +
        "<button type=\"button\" class=\"btn-edit\" data-action=\"edit\" data-id=\"" + c.id + "\">Edit</button>" +
        "<button type=\"button\" class=\"btn-delete\" data-action=\"delete\" data-id=\"" + c.id + "\">Delete</button>" +
        "</div></td>" +
        "</tr>"
      );
    })
    .join("");
}

async function browseCalculations() {
  const message = document.getElementById("message");
  const result = await api("GET", "/calculations");
  if (result.response.status === 401) {
    clearToken();
    window.location.href = "/login";
    return;
  }
  if (!result.response.ok) {
    showMessage(message, parseErrorDetail(result.data), "error");
    return;
  }
  renderRows(result.data);
}

async function readCalculation(id) {
  const message = document.getElementById("message");
  const result = await api("GET", "/calculations/" + id);
  if (result.response.status === 401) {
    clearToken();
    window.location.href = "/login";
    return;
  }
  if (!result.response.ok) {
    showMessage(message, parseErrorDetail(result.data), "error");
    return;
  }
  showDetail(result.data);
  showMessage(message, "Loaded #" + result.data.id + ".", "success");
}

async function deleteCalculation(id) {
  const message = document.getElementById("message");
  const result = await api("DELETE", "/calculations/" + id);
  if (result.response.status === 401) {
    clearToken();
    window.location.href = "/login";
    return;
  }
  if (!(result.response.status === 204 || result.response.ok)) {
    showMessage(message, parseErrorDetail(result.data), "error");
    return;
  }
  document.getElementById("detail-panel").hidden = true;
  if (document.getElementById("calc-id").value === String(id)) {
    resetForm();
  }
  showMessage(message, "Deleted #" + id + ".", "success");
  await browseCalculations();
}

function initCalcPage() {
  if (!requireAuth()) return;

  const message = document.getElementById("message");
  const form = document.getElementById("calc-form");
  const tbody = document.getElementById("calc-tbody");

  document.getElementById("logout-btn").addEventListener("click", function () {
    clearToken();
    window.location.href = "/login";
  });

  document.getElementById("cancel-edit").addEventListener("click", function () {
    resetForm();
    clearMessage(message);
  });

  form.addEventListener("submit", async function (event) {
    event.preventDefault();
    clearMessage(message);

    const operation = document.getElementById("operation").value;
    const aRaw = document.getElementById("operand-a").value;
    const bRaw = document.getElementById("operand-b").value;
    const editId = document.getElementById("calc-id").value;

    const err = validateCalcInput(operation, aRaw, bRaw);
    if (err) {
      showMessage(message, err, "error");
      return;
    }

    const payload = {
      operation: operation,
      a: Number(aRaw),
      b: Number(bRaw),
    };

    const submitBtn = document.getElementById("calc-submit");
    submitBtn.disabled = true;

    try {
      let result;
      if (editId) {
        result = await api("PUT", "/calculations/" + editId, payload);
      } else {
        result = await api("POST", "/calculations", payload);
      }

      if (result.response.status === 401) {
        clearToken();
        window.location.href = "/login";
        return;
      }

      if (!result.response.ok) {
        showMessage(message, parseErrorDetail(result.data), "error");
        return;
      }

      showDetail(result.data);
      resetForm();
      await browseCalculations();
      showMessage(
        message,
        editId ? "Updated #" + result.data.id + "." : "Created #" + result.data.id + ".",
        "success"
      );
    } catch (e) {
      showMessage(message, "Could not reach the server.", "error");
    } finally {
      submitBtn.disabled = false;
    }
  });

  tbody.addEventListener("click", async function (event) {
    const btn = event.target.closest("button[data-action]");
    if (!btn) return;
    const id = btn.getAttribute("data-id");
    const action = btn.getAttribute("data-action");

    if (action === "read") {
      await readCalculation(id);
      return;
    }

    if (action === "edit") {
      const result = await api("GET", "/calculations/" + id);
      if (!result.response.ok) {
        showMessage(message, parseErrorDetail(result.data), "error");
        return;
      }
      fillEditForm(result.data);
      showDetail(result.data);
      return;
    }

    if (action === "delete") {
      await deleteCalculation(id);
    }
  });

  browseCalculations();
}

document.addEventListener("DOMContentLoaded", initCalcPage);
