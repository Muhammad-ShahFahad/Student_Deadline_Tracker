"use strict";

const googleAuth = document.querySelector("#google-auth");
const googleButton = document.querySelector("#google-signin-button");
const googleMessageBox = document.querySelector("#form-message");
const GOOGLE_API_URL = window.APP_CONFIG.API_BASE_URL;

function showGoogleMessage(message, type = "error") {
    googleMessageBox.textContent = message;
    googleMessageBox.className = `form-message visible ${type}`;
}

function loadGoogleIdentityServices() {
    return new Promise((resolve, reject) => {
        const script = document.createElement("script");
        script.src = "https://accounts.google.com/gsi/client";
        script.async = true;
        script.onload = resolve;
        script.onerror = () => reject(new Error("Google sign-in could not be loaded."));
        document.head.append(script);
    });
}

async function handleGoogleCredential(googleResponse) {
    if (!googleResponse.credential) {
        showGoogleMessage("Google did not return a sign-in credential. Please try again.");
        return;
    }

    googleAuth.setAttribute("aria-busy", "true");

    try {
        const response = await fetch(`${GOOGLE_API_URL}/api/auth/google`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ credential: googleResponse.credential }),
        });
        const result = await response.json();

        if (!response.ok) {
            showGoogleMessage(result.detail || "Could not continue with Google.");
            return;
        }

        sessionStorage.setItem("access_token", result.access_token);

        const profileResponse = await fetch(`${GOOGLE_API_URL}/api/auth/me`, {
            headers: { Authorization: `Bearer ${result.access_token}` },
        });

        if (!profileResponse.ok) {
            sessionStorage.removeItem("access_token");
            showGoogleMessage("Google authentication succeeded, but we couldn’t load your profile. Try again.");
            return;
        }

        const profile = await profileResponse.json();
        sessionStorage.setItem("welcome_name", profile.full_name);
        window.location.href = "welcome.html";
    } catch (error) {
        showGoogleMessage("Could not complete Google sign-in. Check your connection and try again.");
    } finally {
        googleAuth.removeAttribute("aria-busy");
    }
}

async function initializeGoogleSignIn() {
    try {
        const configResponse = await fetch(`${GOOGLE_API_URL}/api/auth/google/config`);
        if (!configResponse.ok) {
            throw new Error("Could not load Google sign-in configuration.");
        }

        const config = await configResponse.json();
        if (!config.client_id) {
            return;
        }

        await loadGoogleIdentityServices();
        window.google.accounts.id.initialize({
            client_id: config.client_id,
            callback: handleGoogleCredential,
        });

        googleAuth.hidden = false;
        window.google.accounts.id.renderButton(googleButton, {
            theme: "outline",
            size: "large",
            text: "continue_with",
            shape: "rectangular",
            logo_alignment: "center",
            width: Math.min(400, googleButton.clientWidth),
        });
    } catch (error) {
        googleAuth.hidden = false;
        googleButton.textContent = "Google sign-in is currently unavailable.";
        googleButton.classList.add("google-auth-unavailable");
    }
}

initializeGoogleSignIn();
