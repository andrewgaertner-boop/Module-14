"""Playwright E2E – calculation BREAD on /app."""

import os
import uuid

import pytest

BASE_URL = os.getenv("E2E_BASE_URL", "http://127.0.0.1:8000")


def _unique_email(prefix: str = "calc") -> str:
    return f"{prefix}_{uuid.uuid4().hex[:10]}@example.com"


def _register_and_open_app(page, email=None, password="ValidPass123"):
    email = email or _unique_email()
    reg = page.request.post(
        f"{BASE_URL}/register",
        data={"email": email, "password": password},
        headers={"Content-Type": "application/json"},
    )
    assert reg.status == 201
    token = reg.json()["access_token"]

    # Origin must be set before writing localStorage, then open /app with token present.
    page.goto(f"{BASE_URL}/login")
    page.evaluate("(t) => localStorage.setItem('jwt_token', t)", token)
    page.goto(f"{BASE_URL}/app")
    page.wait_for_selector("#calc-form")
    return email, password, token


@pytest.mark.e2e
def test_add_browse_read_edit_delete_calculation(page):
    _register_and_open_app(page)

    # Add
    page.select_option("#operation", "add")
    page.fill("#operand-a", "10")
    page.fill("#operand-b", "5")
    page.click("#calc-submit")

    message = page.locator("#message")
    message.wait_for(state="visible")
    assert "created" in message.inner_text().lower()
    assert "success" in (message.get_attribute("class") or "")

    # Browse – row appears with result 15
    row = page.locator("#calc-tbody tr").filter(has_text="add").first
    row.wait_for()
    assert "15" in row.inner_text()
    calc_id = row.get_attribute("data-id")
    assert calc_id

    # Read
    row.locator('button[data-action="read"]').click()
    page.locator("#detail-panel").wait_for(state="visible")
    assert page.locator("#detail-id").inner_text() == calc_id
    assert page.locator("#detail-result").inner_text() == "15"

    # Edit → multiply 10 * 5 = 50
    page.locator(f'#calc-tbody tr[data-id="{calc_id}"] button[data-action="edit"]').click()
    page.wait_for_function(
        "() => document.getElementById('calc-id').value !== ''"
    )
    page.select_option("#operation", "multiply")
    page.fill("#operand-a", "10")
    page.fill("#operand-b", "5")
    page.click("#calc-submit")
    page.wait_for_function(
        """(id) => {
            const row = document.querySelector('#calc-tbody tr[data-id=\"' + id + '\"]');
            return !!(row && row.innerText.includes('multiply') && row.innerText.includes('50'));
        }""",
        arg=calc_id,
    )
    assert "updated" in page.locator("#message").inner_text().lower()

    # Delete
    page.locator(f'#calc-tbody tr[data-id="{calc_id}"] button[data-action="delete"]').click()
    page.wait_for_function(
        """(id) => !document.querySelector('#calc-tbody tr[data-id=\"' + id + '\"]')""",
        arg=calc_id,
    )
    assert "deleted" in page.locator("#message").inner_text().lower()


@pytest.mark.e2e
def test_add_rejects_non_numeric_client_side(page):
    _register_and_open_app(page)

    page.select_option("#operation", "add")
    page.fill("#operand-a", "")
    page.fill("#operand-b", "2")
    page.click("#calc-submit")

    message = page.locator("#message")
    message.wait_for(state="visible")
    assert "error" in (message.get_attribute("class") or "")
    assert "required" in message.inner_text().lower() or "number" in message.inner_text().lower()


@pytest.mark.e2e
def test_add_rejects_divide_by_zero_client_side(page):
    _register_and_open_app(page)

    page.select_option("#operation", "divide")
    page.fill("#operand-a", "8")
    page.fill("#operand-b", "0")
    page.click("#calc-submit")

    message = page.locator("#message")
    message.wait_for(state="visible")
    assert "error" in (message.get_attribute("class") or "")
    assert "zero" in message.inner_text().lower()


@pytest.mark.e2e
def test_calculations_page_redirects_when_logged_out(page):
    page.goto(f"{BASE_URL}/app")
    page.evaluate("() => localStorage.removeItem('jwt_token')")
    page.reload()
    page.wait_for_url("**/login")


@pytest.mark.e2e
def test_api_unauthorized_without_token(page):
    resp = page.request.get(f"{BASE_URL}/calculations")
    assert resp.status == 401
