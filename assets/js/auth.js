
// ==========================================
// POTHOLESENSE - AUTHENTICATION
// ==========================================

async function sendRequest(url, data) {
    const response = await fetch(url, {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
            "Accept": "application/json"
        },
        credentials: "same-origin",
        body: JSON.stringify(data)
    });

    const contentType = response.headers.get("content-type") || "";

    let result;

    if (contentType.includes("application/json")) {
        result = await response.json();
    } else {
        const text = await response.text();

        console.error("Non-JSON server response:", text);

        throw new Error(
            `Server returned HTML instead of JSON (HTTP ${response.status}). Check Flask terminal.`
        );
    }

    if (!response.ok) {
        throw new Error(result.message || "Something went wrong.");
    }

    return result;
}

function getField(form, name) {
    return (
        form.querySelector(`[name="${name}"]`) ||
        form.querySelector(`#${name}`) ||
        document.getElementById(name)
    );
}


// ==========================================
// LOGIN
// ==========================================

const loginForm = document.getElementById("loginForm");

if (loginForm) {

    loginForm.addEventListener("submit", async function (event) {

        event.preventDefault();

        const email = getField(loginForm, "email")?.value.trim();
        const password = getField(loginForm, "password")?.value;
        const role = getField(loginForm, "role")?.value || "user";

        if (!email || !password) {
            alert("Please enter your email and password.");
            return;
        }

        const submitButton = loginForm.querySelector(
            'button[type="submit"]'
        );

        if (submitButton) {
            submitButton.disabled = true;
            submitButton.textContent = "Logging in...";
        }

        try {

            const result = await sendRequest("/api/login", {
                email,
                password,
                role
            });

            alert(result.message || "Login successful!");

            if (result.destination) {
                window.location.href = result.destination;
            } else {
                window.location.href =
                    role === "admin"
                        ? "/admin-dashboard"
                        : "/user-dashboard";
            }

        } catch (error) {

            console.error("Login error:", error);

            alert(error.message);

        } finally {

            if (submitButton) {
                submitButton.disabled = false;
                submitButton.textContent = "Login";
            }
        }
    });
}


// ==========================================
// REGISTRATION
// ==========================================

const registerForm = document.getElementById("registerForm");

if (registerForm) {

    registerForm.addEventListener("submit", async function (event) {

        event.preventDefault();

        const name = getField(registerForm, "name")?.value.trim();
        const email = getField(registerForm, "email")?.value.trim();
        const phone = getField(registerForm, "phone")?.value.trim();
        const password = getField(registerForm, "password")?.value;
        const confirmPassword =
            getField(registerForm, "confirmPassword")?.value;

        if (!name || !email || !phone || !password) {
            alert("Please fill in all required fields.");
            return;
        }

        if (!/^\d{10}$/.test(phone)) {
            alert("Enter a valid 10-digit phone number.");
            return;
        }

        if (password.length < 8) {
            alert("Password must contain at least 8 characters.");
            return;
        }

        if (
            confirmPassword !== undefined &&
            password !== confirmPassword
        ) {
            alert("Passwords do not match.");
            return;
        }

        const submitButton = registerForm.querySelector(
            'button[type="submit"]'
        );

        if (submitButton) {
            submitButton.disabled = true;
            submitButton.textContent = "Creating account...";
        }

        try {

            const result = await sendRequest("/api/register", {
                name,
                email,
                phone,
                password
            });

            alert(result.message || "Account created successfully!");

            window.location.href = "/login";

        } catch (error) {

            console.error("Registration error:", error);

            alert(error.message);

        } finally {

            if (submitButton) {
                submitButton.disabled = false;
                submitButton.textContent = "Create Account";
            }
        }
    });
}
