"use strict";

const signupForm = document.querySelector("#signup-form");
const messageBox = document.querySelector("#form-message");
const passwordInput = document.querySelector("#password");
const confirmPasswordInput = document.querySelector("#confirm-password");
const API_URL = window.APP_CONFIG.API_BASE_URL;

function showMessage(message, type = "info") {
    messageBox.textContent = message;
    messageBox.className = `form-message visible ${type}`;
}

function clearMessage() {
    messageBox.textContent = "";
    messageBox.className = "form-message";
}

document.querySelectorAll(".show-password").forEach((button) => {
    button.addEventListener("click", () => {
        const input = document.getElementById(button.dataset.target);
        const shouldShow = input.type === "password";

        input.type = shouldShow ? "text" : "password";
        button.textContent = shouldShow ? "Hide" : "Show";
        button.setAttribute(
            "aria-label",
            `${shouldShow ? "Hide" : "Show"} ${input.id === "password" ? "password" : "confirm password"}`,
        );
    });
});

signupForm.addEventListener("input", clearMessage);

signupForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    const fullName = signupForm.elements.fullName.value.trim();
    const email = signupForm.elements.email.value.trim();
    const password = passwordInput.value;
    const confirmPassword = confirmPasswordInput.value;

    if (password.length < 8) {
        showMessage("Use a password with at least 8 characters.", "error");
        passwordInput.focus();
        return;
    }

    if (password !== confirmPassword) {
        showMessage("The passwords don’t match. Please check them.", "error");
        confirmPasswordInput.focus();
        return;
    }

    const submitButton = signupForm.querySelector(".submit-button");
    submitButton.disabled = true;
    submitButton.textContent = "Creating your account…";

    try {
        const response = await fetch(`${API_URL}/api/auth/register`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify({
                full_name: fullName,
                email,
                password,
            }),
        });

        const result = await response.json();

        if (!response.ok) {
            const detail = Array.isArray(result.detail)
                ? result.detail.map((item) => item.msg).join(", ")
                : result.detail || "Could not create your account.";

            showMessage(detail, "error");
            return;
        }

        showMessage(
            `Account created for ${result.full_name}. Log in to continue.`,
            "info",
        );

        signupForm.reset();
    } catch (error) {
        showMessage(
            "Could not reach the API. Make sure the backend is running, then try again.",
            "error",
        );
    } finally {
        submitButton.disabled = false;
        submitButton.innerHTML = 'Create my account <span aria-hidden="true">↗</span>';
    }
});
