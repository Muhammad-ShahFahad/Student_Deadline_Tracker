"use strict";

const API_URL = window.APP_CONFIG.API_BASE_URL;
const loginForm = document.querySelector("#login-form");
const messageBox = document.querySelector("#form-message");
const passwordInput = document.querySelector("#password");
const showPasswordButton = document.querySelector(".show-password");

function showMessage(message, type = "info") {
    messageBox.textContent = message;
    messageBox.className = `form-message visible ${type}`;
}

showPasswordButton.addEventListener("click", () => {
    const shouldShow = passwordInput.type === "password";

    passwordInput.type = shouldShow ? "text" : "password";
    showPasswordButton.textContent = shouldShow ? "Hide" : "Show";
    showPasswordButton.setAttribute(
        "aria-label",
        `${shouldShow ? "Hide" : "Show"} password`,
    );
});

loginForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    const email = loginForm.elements.email.value.trim();
    const password = passwordInput.value;
    const submitButton = loginForm.querySelector(".submit-button");

    submitButton.disabled = true;
    submitButton.textContent = "Logging in…";

    try {
        const response = await fetch(`${API_URL}/api/auth/login`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ email, password }),
        });

        const result = await response.json();

        if (!response.ok) {
            showMessage(result.detail || "Could not log in.", "error");
            return;
        }

        sessionStorage.setItem("access_token", result.access_token);

        const profileResponse = await fetch(`${API_URL}/api/auth/me`, {
            headers: {
                Authorization: `Bearer ${result.access_token}`,
            },
        });

        if (!profileResponse.ok) {
            sessionStorage.removeItem("access_token");
            showMessage("Login worked, but we couldn’t load your profile. Try again.", "error");
            return;
        }

        const profile = await profileResponse.json();
        sessionStorage.setItem("welcome_name", profile.full_name);

        // Navigate in this same tab so sessionStorage is available to the dashboard.
        window.location.href = "welcome.html";
    } catch (error) {
        showMessage(
            "Could not reach the API. Make sure the backend is running, then try again.",
            "error",
        );
    } finally {
        submitButton.disabled = false;
        submitButton.innerHTML = 'Log in <span aria-hidden="true">↗</span>';
    }
});