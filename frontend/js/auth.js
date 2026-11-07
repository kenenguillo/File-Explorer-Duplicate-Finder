
// ==========================================
// FORM ELEMENTS
// ==========================================

const loginForm = document.getElementById("loginForm");
const signupForm = document.getElementById("signupForm");
const forgotPasswordForm = document.getElementById("forgotPasswordForm");
const resetPasswordForm = document.getElementById("resetPasswordForm");


// ==========================================
// PASSWORD SHOW / HIDE BUTTONS
// ==========================================

document.querySelectorAll(".toggle-password").forEach((button) => {
    button.addEventListener("click", () => {
        const input = document.getElementById(
            button.dataset.target
        );

        if (!input) return;

        const isPassword = input.type === "password";

        input.type = isPassword ? "text" : "password";
        button.textContent = isPassword ? "Hide" : "Show";
        button.setAttribute(
            "aria-label",
            isPassword ? "Hide password" : "Show password"
        );
    });
});


// ==========================================
// GENERAL API REQUEST
// ==========================================

async function sendRequest(endpoint, payload) {
    const response = await fetch(endpoint, {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        credentials: "same-origin",
        body: JSON.stringify(payload)
    });

    const result = await response.json();

    if (!response.ok || !result.success) {
        throw new Error(result.message || "Request failed.");
    }

    return result;
}


// ==========================================
// MESSAGE DISPLAY
// ==========================================

function showMessage(message, type = "error") {
    const messageElement = document.getElementById("message");

    if (!messageElement) return;

    messageElement.textContent = message;
    messageElement.className = `message ${type}`;
}


// ==========================================
// BUTTON LOADING STATE
// ==========================================

function setButtonLoading(button, loading, originalText) {
    if (!button) return;

    button.disabled = loading;
    button.textContent = loading ? "Please wait..." : originalText;
}


// ==========================================
// LOGIN
// ==========================================

if (loginForm) {
    loginForm.addEventListener("submit", async (event) => {
        event.preventDefault();

        const button = document.getElementById("submitButton");

        setButtonLoading(button, true, "Sign In");
        showMessage("");

        try {
            const result = await sendRequest("/api/auth/login", {
                email: document.getElementById("email").value,
                password: document.getElementById("password").value
            });

            showMessage(result.message, "success");
            window.location.href = "/";

        } catch (error) {
            showMessage(error.message);
            setButtonLoading(button, false, "Sign In");
        }
    });
}


// ==========================================
// SIGNUP
// ==========================================

if (signupForm) {
    signupForm.addEventListener("submit", async (event) => {
        event.preventDefault();

        const button = document.getElementById("submitButton");

        setButtonLoading(button, true, "Create Account");
        showMessage("");

        try {
            const result = await sendRequest("/api/auth/signup", {
                name: document.getElementById("name").value,
                email: document.getElementById("email").value,
                password: document.getElementById("password").value
            });

            showMessage(result.message, "success");
            window.location.href = "/";

        } catch (error) {
            showMessage(error.message);
            setButtonLoading(button, false, "Create Account");
        }
    });
}


// ==========================================
// FORGOT PASSWORD
// ==========================================

if (forgotPasswordForm) {
    forgotPasswordForm.addEventListener("submit", async (event) => {
        event.preventDefault();

        const button = document.getElementById("submitButton");

        setButtonLoading(button, true, "Send Reset Link");
        showMessage("");

        try {
            const result = await sendRequest(
                "/api/auth/forgot-password",
                {
                    email: document.getElementById("email").value
                }
            );

            showMessage(result.message, "success");
            forgotPasswordForm.reset();

        } catch (error) {
            showMessage(error.message);

        } finally {
            setButtonLoading(button, false, "Send Reset Link");
        }
    });
}


// ==========================================
// RESET PASSWORD
// ==========================================

if (resetPasswordForm) {
    const urlParams = new URLSearchParams(window.location.search);
    const resetToken = urlParams.get("token");

    resetPasswordForm.addEventListener("submit", async (event) => {
        event.preventDefault();

        const button = document.getElementById("submitButton");
        const password = document.getElementById("password").value;
        const confirmPassword = document.getElementById("confirmPassword").value;

        if (!resetToken) {
            showMessage("Invalid reset link. Please request a new one.");
            return;
        }

        if (password.length < 8) {
            showMessage("Password must contain at least 8 characters.");
            return;
        }

        if (password !== confirmPassword) {
            showMessage("Passwords do not match.");
            return;
        }

        setButtonLoading(button, true, "Reset Password");
        showMessage("");

        try {
            const result = await sendRequest(
                "/api/auth/reset-password",
                {
                    token: resetToken,
                    password: password
                }
            );

            showMessage(result.message, "success");
            resetPasswordForm.reset();

            setTimeout(() => {
                window.location.href = "/login";
            }, 2000);

        } catch (error) {
            showMessage(error.message);
            setButtonLoading(button, false, "Reset Password");
        }
    });
}
