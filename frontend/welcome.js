"use strict";

const token = sessionStorage.getItem("access_token");

if (!token) {
    window.location.replace("login.html");
} else {
    window.setTimeout(() => {
        window.location.replace("app.html");
    }, 3200);
}