
document.addEventListener("DOMContentLoaded", () => {

    // ==========================================
    // POTHOLESENSE - USER DASHBOARD
    // ==========================================

    const roadImage = document.getElementById("roadImage");
    const uploadArea = document.getElementById("uploadArea");
    const browseBtn = document.getElementById("browseBtn");
    const previewContainer = document.getElementById("previewContainer");
    const imagePreview = document.getElementById("imagePreview");
    const fileName = document.getElementById("fileName");
    const removeImage = document.getElementById("removeImage");
    const analyzeBtn = document.getElementById("analyzeBtn");

    const totalAnalyses = document.getElementById("totalAnalyses");
    const potholeCount = document.getElementById("potholeCount");
    const normalCount = document.getElementById("normalCount");

    const resultCard = document.getElementById("resultCard");
    const historyTable = document.getElementById("historyTable");

    let selectedImage = null;
    let previewURL = null;

    // User location
    let userLocation = null;

    const MAX_FILE_SIZE = 10 * 1024 * 1024;
    const ALLOWED_TYPES = ["image/jpeg", "image/png"];


    // ==========================================
    // API HELPER
    // ==========================================

    async function apiRequest(url, options = {}) {

        const response = await fetch(url, {
            credentials: "same-origin",
            ...options
        });

        if (response.status === 401 || response.status === 403) {
            window.location.href = "/login";
            throw new Error("Please log in again.");
        }

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.message || "Request failed.");
        }

        return data;
    }


    // ==========================================
    // ESCAPE HTML
    // ==========================================

    function escapeHTML(value) {

        return String(value ?? "").replace(/[&<>"']/g, character => ({

            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#039;"

        })[character]);

    }


    // ==========================================
    // VERIFY LOGIN
    // ==========================================

    async function verifyLogin() {

        try {

            const user = await apiRequest("/api/me");

            if (user.role !== "user") {
                window.location.href = "/login";
                return false;
            }

            const welcomeName = document.getElementById("welcomeName");
            const profileName = document.getElementById("profileName");
            const profileEmail = document.getElementById("profileEmail");

            if (welcomeName) welcomeName.textContent = user.name;
            if (profileName) profileName.textContent = user.name;
            if (profileEmail) profileEmail.textContent = user.email;

            const userAvatar = document.getElementById("userAvatar");
            const profileAvatar = document.getElementById("profileAvatar");

            const initial = user.name
                ? user.name.trim().charAt(0).toUpperCase()
                : "U";

            if (userAvatar) userAvatar.textContent = initial;
            if (profileAvatar) profileAvatar.textContent = initial;

            return true;

        } catch (error) {

            console.error("Login verification error:", error);
            return false;

        }
    }


    // ==========================================
    // LOCATION CAPTURE UI
    // ==========================================

    const locationContainer = document.createElement("div");

    locationContainer.id = "locationContainer";

    locationContainer.style.cssText = `
        margin: 15px 0;
        padding: 16px;
        border: 1px solid #dce5dc;
        border-radius: 10px;
        background: #f8fbf7;
    `;

    locationContainer.innerHTML = `
        <h3 style="margin:0 0 8px;">Road Location</h3>

        <p style="margin:0 0 12px;font-size:13px;color:#68776d;">
            Share your current location so the administration
            can identify where the road issue was reported.
        </p>

        <button
            type="button"
            id="getLocationBtn"
            style="
                padding:10px 16px;
                border:0;
                border-radius:7px;
                background:#173d30;
                color:white;
                cursor:pointer;
            "
        >
            Get My Location
        </button>

        <p
            id="locationMessage"
            style="margin:10px 0 0;font-size:13px;"
            aria-live="polite"
        >
            Location not shared yet.
        </p>
    `;

    if (analyzeBtn && analyzeBtn.parentElement) {
        analyzeBtn.parentElement.insertBefore(
            locationContainer,
            analyzeBtn
        );
    }

    const getLocationBtn = document.getElementById("getLocationBtn");
    const locationMessage = document.getElementById("locationMessage");


    // ==========================================
    // GET USER GPS LOCATION
    // ==========================================

    if (getLocationBtn) {

        getLocationBtn.addEventListener("click", () => {

            if (!navigator.geolocation) {
                locationMessage.textContent =
                    "Location services are not supported by this browser.";
                return;
            }

            getLocationBtn.disabled = true;
            getLocationBtn.textContent = "Getting Location...";

            locationMessage.textContent =
                "Please allow location access in your browser.";

            navigator.geolocation.getCurrentPosition(

                (position) => {

                    const latitude = position.coords.latitude;
                    const longitude = position.coords.longitude;

                    userLocation = {
                        latitude: latitude,
                        longitude: longitude,
                        location: `Latitude: ${latitude.toFixed(6)}, Longitude: ${longitude.toFixed(6)}`
                    };

                    locationMessage.textContent =
                        "Location captured successfully: " +
                        userLocation.location;

                    locationMessage.style.color = "#18743a";

                    getLocationBtn.textContent = "Update My Location";
                    getLocationBtn.disabled = false;

                },

                (error) => {

                    userLocation = null;

                    let message = "Unable to get your location.";

                    if (error.code === error.PERMISSION_DENIED) {
                        message =
                            "Location permission denied. Allow location access in browser settings.";
                    } else if (error.code === error.POSITION_UNAVAILABLE) {
                        message =
                            "Your current location is unavailable.";
                    } else if (error.code === error.TIMEOUT) {
                        message =
                            "Location request timed out. Please try again.";
                    }

                    locationMessage.textContent = message;
                    locationMessage.style.color = "#b42318";

                    getLocationBtn.textContent = "Try Again";
                    getLocationBtn.disabled = false;

                },

                {
                    enableHighAccuracy: true,
                    timeout: 15000,
                    maximumAge: 0
                }

            );

        });

    }


    // ==========================================
    // IMAGE PREVIEW
    // ==========================================

    function showPreview(file) {

        if (!file) return;

        if (!ALLOWED_TYPES.includes(file.type)) {
            alert("Please upload a JPG, JPEG or PNG image.");
            return;
        }

        if (file.size > MAX_FILE_SIZE) {
            alert("Image size must not exceed 10 MB.");
            return;
        }

        selectedImage = file;

        if (previewURL) {
            URL.revokeObjectURL(previewURL);
        }

        previewURL = URL.createObjectURL(file);

        if (imagePreview) imagePreview.src = previewURL;
        if (fileName) fileName.textContent = file.name;

        if (previewContainer) {
            previewContainer.style.display = "block";
        }

        if (uploadArea) {
            uploadArea.style.display = "none";
        }

        if (analyzeBtn) {
            analyzeBtn.disabled = false;
            analyzeBtn.textContent = "Analyze Image";
        }

        if (resultCard) {
            resultCard.style.display = "none";
        }
    }


    // ==========================================
    // REMOVE IMAGE
    // ==========================================

    function clearImage() {

        selectedImage = null;

        if (previewURL) {
            URL.revokeObjectURL(previewURL);
            previewURL = null;
        }

        if (roadImage) roadImage.value = "";
        if (imagePreview) imagePreview.src = "";
        if (fileName) fileName.textContent = "";

        if (previewContainer) {
            previewContainer.style.display = "none";
        }

        if (uploadArea) {
            uploadArea.style.display = "";
            uploadArea.classList.remove("drag-over");
        }

        if (analyzeBtn) {
            analyzeBtn.disabled = true;
            analyzeBtn.textContent = "Analyze Image";
        }

        if (resultCard) {
            resultCard.style.display = "none";
        }
    }


    // ==========================================
    // UPLOAD EVENTS
    // ==========================================

    if (browseBtn && roadImage) {

        browseBtn.addEventListener("click", (event) => {
            event.stopPropagation();
            roadImage.click();
        });

    }

    if (uploadArea && roadImage) {

        uploadArea.addEventListener("click", (event) => {

            if (
                event.target === uploadArea ||
                event.target.closest(".upload-content")
            ) {
                roadImage.click();
            }

        });

    }

    if (roadImage) {

        roadImage.addEventListener("change", () => {

            if (roadImage.files.length > 0) {
                showPreview(roadImage.files[0]);
            }

        });

    }

    if (removeImage) {
        removeImage.addEventListener("click", clearImage);
    }


    // ==========================================
    // DRAG AND DROP
    // ==========================================

    if (uploadArea) {

        uploadArea.addEventListener("dragover", (event) => {
            event.preventDefault();
            uploadArea.classList.add("drag-over");
        });

        uploadArea.addEventListener("dragleave", () => {
            uploadArea.classList.remove("drag-over");
        });

        uploadArea.addEventListener("drop", (event) => {

            event.preventDefault();
            uploadArea.classList.remove("drag-over");

            const file = event.dataTransfer.files[0];

            if (file) showPreview(file);

        });

    }


    // ==========================================
    // SEVERITY BADGE HELPER
    // ==========================================

    function getSeverityStyle(severity) {

        const styles = {
            Normal: {
                background: "#dcfce7",
                color: "#166534"
            },

            Low: {
                background: "#dbeafe",
                color: "#1d4ed8"
            },

            Medium: {
                background: "#fef3c7",
                color: "#92400e"
            },

            High: {
                background: "#fee2e2",
                color: "#b91c1c"
            }
        };

        return styles[severity] || {
            background: "#e5e7eb",
            color: "#374151"
        };
    }


    // ==========================================
    // DISPLAY ANALYSIS RESULT
    // ==========================================

    function displayResult(data) {

        if (!resultCard) return;

        const result = String(data.result || "");
        const confidence = Number(data.confidence);

        const severity = String(
            data.severity || "Not Available"
        );

        const priority = String(
            data.priority || "Not Available"
        );

        const isPothole =
            result.toLowerCase() === "pothole";

        const hasSeverity =
            severity !== "Not Available";

        const safeSeverity = escapeHTML(severity);
        const safePriority = escapeHTML(priority);

        const severityStyle = getSeverityStyle(severity);

        const safeConfidence = Number.isFinite(confidence)
            ? Math.max(0, Math.min(100, confidence))
            : 0;

        resultCard.style.display = "block";

        resultCard.innerHTML = `

            <div class="analysis-result">

                <h3>AI Analysis Result</h3>

                <div class="result-status">

                    <span class="result-label">
                        Classification
                    </span>

                    <strong class="${isPothole ? "pothole-result" : "normal-result"}">
                        ${isPothole ? "Pothole Detected" : "Normal Road"}
                    </strong>

                </div>

                <div style="
                    display:grid;
                    grid-template-columns:repeat(auto-fit,minmax(150px,1fr));
                    gap:14px;
                    margin:20px 0;
                ">

                    <div style="
                        background:#f8fafc;
                        border:1px solid #e2e8f0;
                        padding:16px;
                        border-radius:10px;
                    ">

                        <span style="
                            color:#64748b;
                            font-size:13px;
                        ">
                            Pothole Severity
                        </span>

                        <div style="margin-top:10px;">

                            <span style="
                                display:inline-block;
                                padding:7px 14px;
                                border-radius:20px;
                                font-weight:700;
                                font-size:14px;
                                background:${severityStyle.background};
                                color:${severityStyle.color};
                            ">
                                ${safeSeverity}
                            </span>

                        </div>

                    </div>

                    <div style="
                        background:#f8fafc;
                        border:1px solid #e2e8f0;
                        padding:16px;
                        border-radius:10px;
                    ">

                        <span style="
                            color:#64748b;
                            font-size:13px;
                        ">
                            Repair Priority
                        </span>

                        <h3 style="
                            margin:10px 0 0;
                            color:#1e293b;
                            font-size:17px;
                        ">
                            ${safePriority}
                        </h3>

                    </div>

                </div>

                <div class="confidence-section">

                    <div class="confidence-heading">

                        <span>Model Confidence</span>

                        <strong>
                            ${
                                Number.isFinite(confidence)
                                ? confidence.toFixed(2)
                                : "N/A"
                            }%
                        </strong>

                    </div>

                    <div class="confidence-track">

                        <div
                            class="confidence-fill"
                            style="width:${safeConfidence}%"
                        ></div>

                    </div>

                </div>

                <p class="result-note">
                    ${
                        hasSeverity
                        ? "Prediction generated using the trained PotholeSense four-class YOLOv8 severity classification model."
                        : "Severity information is not available for this older analysis."
                    }
                </p>

                <p>
                    Complaint Status:
                    <strong>
                        ${escapeHTML(data.status || "Submitted")}
                    </strong>
                </p>

                ${
                    isPothole
                    ? `
                        <p style="
                            color:#64748b;
                            font-size:12px;
                            margin-top:12px;
                            line-height:1.6;
                        ">
                            Note: Severity is an AI-based visual estimate.
                            It does not measure the actual physical depth
                            of the pothole.
                        </p>
                    `
                    : ""
                }

            </div>

        `;
    }


    // ==========================================
    // ANALYZE IMAGE + SUBMIT LOCATION
    // ==========================================

    if (analyzeBtn) {

        analyzeBtn.addEventListener("click", async () => {

            if (!selectedImage) {
                alert("Please select an image first.");
                return;
            }

            const formData = new FormData();

            formData.append("image", selectedImage);

            // Attach GPS location when user has shared it.
            if (userLocation) {

                formData.append(
                    "latitude",
                    userLocation.latitude
                );

                formData.append(
                    "longitude",
                    userLocation.longitude
                );

                formData.append(
                    "location",
                    userLocation.location
                );

            }

            analyzeBtn.disabled = true;
            analyzeBtn.textContent = "Analyzing...";

            try {

                const data = await apiRequest("/api/analyze", {
                    method: "POST",
                    body: formData
                });

                displayResult(data);

                alert(
                    userLocation
                        ? "Analysis completed and location submitted successfully!"
                        : "Analysis completed! No location was attached."
                );

                await loadStatistics();
                await loadHistory();

            } catch (error) {

                alert(error.message);
                console.error("Analysis error:", error);

            } finally {

                analyzeBtn.disabled = false;
                analyzeBtn.textContent = "Analyze Image";

            }

        });

    }


    // ==========================================
    // LOAD DASHBOARD STATISTICS
    // ==========================================

    async function loadStatistics() {

        try {

            const data = await apiRequest("/api/user/stats");

            if (totalAnalyses) {
                totalAnalyses.textContent = data.total ?? 0;
            }

            if (potholeCount) {
                potholeCount.textContent = data.potholes ?? 0;
            }

            if (normalCount) {
                normalCount.textContent = data.normal ?? 0;
            }

        } catch (error) {

            console.error("Statistics error:", error);

        }

    }


    // ==========================================
    // ADD STATUS HEADER TO HISTORY TABLE
    // ==========================================

    function prepareHistoryTable() {

        if (!historyTable) return;

        const headerRow = historyTable.querySelector("thead tr");

        if (headerRow && headerRow.children.length === 4) {

            const statusHeader = document.createElement("th");
            statusHeader.textContent = "Complaint Status";

            headerRow.appendChild(statusHeader);

        }

    }


    // ==========================================
    // LOAD USER COMPLAINT HISTORY
    // ==========================================

    async function loadHistory() {

        if (!historyTable) return;

        try {

            const records = await apiRequest("/api/user/history");

            const tableBody = historyTable.tagName === "TBODY"
                ? historyTable
                : historyTable.querySelector("tbody");

            if (!tableBody) {
                console.error("History table needs a tbody element.");
                return;
            }

            const columnCount = tableBody.closest("table")
                ?.querySelector("thead tr")
                ?.children.length || 5;

            if (!records.length) {

                tableBody.innerHTML = `
                    <tr>
                        <td colspan="${columnCount}">
                            No analysis history available.
                        </td>
                    </tr>
                `;

                return;
            }

            tableBody.innerHTML = records.map(item => {

                const date = item.created_at
                    ? new Date(item.created_at).toLocaleString()
                    : "Not available";

                const isPothole =
                    String(item.result).toLowerCase() === "pothole";

                const status = item.status || "Submitted";

                const location = item.location || "Not shared";

                const severity =
                    item.severity || "Not Available";

                const priority =
                    item.priority || "Not Available";

                const severityStyle = getSeverityStyle(severity);

                return `

                    <tr>

                        <td>
                            ${escapeHTML(item.id)}
                        </td>

                        <td>
                            ${escapeHTML(item.image_name)}
                        </td>

                        <td>

                            <span class="${
                                isPothole
                                ? "pothole-result"
                                : "normal-result"
                            }">
                                ${escapeHTML(item.result)}
                            </span>

                            <div style="margin-top:8px;">

                                <small style="
                                    display:block;
                                    color:#64748b;
                                    margin-bottom:5px;
                                ">
                                    Severity
                                </small>

                                <span style="
                                    display:inline-block;
                                    padding:4px 10px;
                                    border-radius:20px;
                                    font-size:12px;
                                    font-weight:700;
                                    background:${severityStyle.background};
                                    color:${severityStyle.color};
                                ">
                                    ${escapeHTML(severity)}
                                </span>

                            </div>

                            <small style="
                                display:block;
                                margin-top:7px;
                                color:#475569;
                            ">
                                Priority:
                                <strong>
                                    ${escapeHTML(priority)}
                                </strong>
                            </small>

                        </td>

                        <td>
                            ${escapeHTML(date)}
                        </td>

                        <td>

                            <strong>
                                ${escapeHTML(status)}
                            </strong>

                            <small style="
                                display:block;
                                color:#718078;
                                margin-top:5px;
                            ">
                                ${escapeHTML(location)}
                            </small>

                        </td>

                    </tr>

                `;

            }).join("");

        } catch (error) {

            console.error("History error:", error);

        }

    }


    // ==========================================
    // LOGOUT
    // ==========================================

    const logoutButtons = document.querySelectorAll(
        "#logoutBtn, .logout-btn"
    );

    logoutButtons.forEach(button => {

        button.addEventListener("click", async () => {

            try {

                await apiRequest("/api/logout", {
                    method: "POST"
                });

                window.location.href = "/login";

            } catch (error) {

                alert(error.message);

            }

        });

    });


    // ==========================================
    // INITIALIZE DASHBOARD
    // ==========================================

    async function initializeDashboard() {

        const authenticated = await verifyLogin();

        if (!authenticated) return;

        prepareHistoryTable();

        await loadStatistics();
        await loadHistory();

    }

    initializeDashboard();

});
