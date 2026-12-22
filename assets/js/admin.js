
document.addEventListener("DOMContentLoaded", () => {

    // ==========================================
    // POTHOLESENSE - ADMIN DASHBOARD
    // ==========================================

    const API = "";

    const statusOptions = [
        "Submitted",
        "Verified",
        "In Progress",
        "Resolved"
    ];


    // ==========================================
    // API HELPER
    // ==========================================

    async function apiRequest(url, options = {}) {

        const response = await fetch(API + url, {
            credentials: "include",
            ...options,
            headers: {
                "Content-Type": "application/json",
                ...(options.headers || {})
            }
        });

        if (response.status === 401 || response.status === 403) {
            window.location.href = "/login";
            throw new Error("Please log in as an administrator.");
        }

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.message || "Request failed.");
        }

        return data;
    }


    // ==========================================
    // HTML ESCAPE
    // ==========================================

    function safe(value) {

        return String(value ?? "")
            .replaceAll("&", "&amp;")
            .replaceAll("<", "&lt;")
            .replaceAll(">", "&gt;")
            .replaceAll('"', "&quot;")
            .replaceAll("'", "&#039;");
    }


    // ==========================================
    // SET TEXT
    // ==========================================

    function setText(id, value) {

        const element = document.getElementById(id);

        if (element) {
            element.textContent = value ?? 0;
        }
    }


    // ==========================================
    // SEVERITY STYLE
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
    // SEVERITY BADGE
    // ==========================================

    function renderSeverity(item) {

        const severity = String(
            item.severity || "Not Available"
        );

        const style = getSeverityStyle(severity);

        const hasConfidence =
            item.severity_confidence !== null &&
            item.severity_confidence !== undefined &&
            item.severity_confidence !== "" &&
            Number.isFinite(Number(item.severity_confidence));

        const confidenceText = hasConfidence
            ? `${Number(item.severity_confidence).toFixed(2)}% confidence`
            : "";

        return `
            <span style="
                display:inline-block;
                padding:6px 12px;
                border-radius:20px;
                font-size:12px;
                font-weight:700;
                background:${style.background};
                color:${style.color};
            ">
                ${safe(severity)}
            </span>

            ${
                confidenceText
                ? `
                    <small style="
                        display:block;
                        margin-top:6px;
                        color:#64748b;
                    ">
                        ${safe(confidenceText)}
                    </small>
                `
                : ""
            }
        `;
    }


    // ==========================================
    // REPAIR PRIORITY
    // ==========================================

    function renderPriority(item) {

        const priority = String(
            item.priority || "Not Available"
        );

        let color = "#64748b";
        let background = "#f1f5f9";

        if (priority === "High Priority") {
            color = "#b91c1c";
            background = "#fee2e2";
        }

        else if (priority === "Medium Priority") {
            color = "#92400e";
            background = "#fef3c7";
        }

        else if (priority === "Low Priority") {
            color = "#1d4ed8";
            background = "#dbeafe";
        }

        else if (priority === "No Repair Required") {
            color = "#166534";
            background = "#dcfce7";
        }

        return `
            <span style="
                display:inline-block;
                padding:6px 10px;
                border-radius:8px;
                font-size:12px;
                font-weight:700;
                color:${color};
                background:${background};
            ">
                ${safe(priority)}
            </span>
        `;
    }


    // ==========================================
    // LOAD ADMIN STATISTICS
    // ==========================================

    async function loadStatistics() {

        try {

            const data = await apiRequest("/api/admin/stats");

            const stats = data.stats || data;

            setText("adminUsers", stats.total_users);
            setText("adminAnalyses", stats.total_analyses);
            setText("adminPotholes", stats.potholes);
            setText("adminNormal", stats.normal_roads);

            setText(
                "potholePercentage",
                `${Number(stats.pothole_percentage || 0).toFixed(1)}%`
            );

        } catch (error) {

            console.error("Statistics error:", error);

        }
    }


    // ==========================================
    // RENDER SEVERITY DISTRIBUTION CHART
    // ==========================================

    function renderSeverityChart(severity) {

        const chart = document.getElementById(
            "severityChart"
        );

        const summary = document.getElementById(
            "severityChartSummary"
        );

        if (!chart) return;

        const classes = [
            {
                name: "Normal",
                count: severity.Normal,
                color: "#16a34a"
            },
            {
                name: "Low",
                count: severity.Low,
                color: "#3b82f6"
            },
            {
                name: "Medium",
                count: severity.Medium,
                color: "#f59e0b"
            },
            {
                name: "High",
                count: severity.High,
                color: "#dc2626"
            }
        ];

        const total = classes.reduce(
            (sum, item) => sum + item.count,
            0
        );

        if (total === 0) {

            chart.innerHTML = `
                <p style="
                    text-align:center;
                    padding:25px;
                    color:#718078;
                ">
                    No severity classifications available yet.
                </p>
            `;

            if (summary) {
                summary.textContent =
                    "Total severity classifications: 0";
            }

            return;
        }

        const maximum = Math.max(
            ...classes.map(item => item.count),
            1
        );

        chart.innerHTML = `
            <div class="severity-chart-list">

                ${classes.map(item => {

                    const width =
                        (item.count / maximum) * 100;

                    const percentage =
                        (item.count / total) * 100;

                    return `

                        <div class="severity-chart-row">

                            <div class="severity-chart-label">
                                ${item.name}
                            </div>

                            <div
                                class="severity-chart-track"
                                role="progressbar"
                                aria-valuenow="${item.count}"
                                aria-valuemin="0"
                                aria-valuemax="${maximum}"
                                aria-label="${item.name} severity count"
                            >

                                <div
                                    class="severity-chart-bar"
                                    style="
                                        width:${width}%;
                                        background:${item.color};
                                    "
                                ></div>

                            </div>

                            <div class="severity-chart-value">
                                ${item.count}
                                (${percentage.toFixed(1)}%)
                            </div>

                        </div>

                    `;

                }).join("")}

            </div>
        `;

        if (summary) {

            summary.textContent =
                `Total AI severity classifications: ${total}`;

        }
    }


    // ==========================================
    // LOAD AI SEVERITY STATISTICS
    // ==========================================

    async function loadSeverityStatistics() {

        try {

            const data = await apiRequest(
                "/api/admin/severity-stats"
            );

            const source = data.severity || {};

            const severity = {
                Normal: Math.max(0, Number(source.Normal) || 0),
                Low: Math.max(0, Number(source.Low) || 0),
                Medium: Math.max(0, Number(source.Medium) || 0),
                High: Math.max(0, Number(source.High) || 0)
            };

            // Update severity cards

            setText(
                "severityNormalCount",
                severity.Normal
            );

            setText(
                "severityLowCount",
                severity.Low
            );

            setText(
                "severityMediumCount",
                severity.Medium
            );

            setText(
                "severityHighCount",
                severity.High
            );

            // Update chart

            renderSeverityChart(severity);

        } catch (error) {

            console.error(
                "Severity statistics error:",
                error
            );

            const chart = document.getElementById(
                "severityChart"
            );

            if (chart) {
                chart.innerHTML = `
                    <p style="text-align:center;color:#b91c1c;padding:20px;">
                        Unable to load severity statistics.
                    </p>
                `;
            }
        }
    }


    // ==========================================
    // PREPARE ADMIN COMPLAINT TABLE
    // ==========================================

    function prepareTable() {

        const tbody = document.getElementById(
            "adminHistoryTable"
        );

        if (!tbody) return null;

        const table = tbody.closest("table");

        if (table) {

            let thead = table.querySelector("thead");

            if (!thead) {

                thead = document.createElement("thead");

                table.insertBefore(thead, tbody);
            }

            thead.innerHTML = `
                <tr>
                    <th>ID</th>
                    <th>User</th>
                    <th>Image File</th>
                    <th>AI Result</th>
                    <th>Severity</th>
                    <th>Repair Priority</th>
                    <th>Location</th>
                    <th>Status</th>
                    <th>Date</th>
                </tr>
            `;
        }

        return tbody;
    }


    // ==========================================
    // RENDER LOCATION
    // ==========================================

    function renderLocation(item) {

        if (
            item.latitude === null ||
            item.latitude === undefined ||
            item.longitude === null ||
            item.longitude === undefined
        ) {

            return "Location not shared";
        }

        const latitude = Number(item.latitude);
        const longitude = Number(item.longitude);

        if (
            !Number.isFinite(latitude) ||
            !Number.isFinite(longitude) ||
            latitude < -90 ||
            latitude > 90 ||
            longitude < -180 ||
            longitude > 180
        ) {

            return "Invalid location";
        }

        const url =
            `https://www.google.com/maps?q=${latitude},${longitude}`;

        return `
            <a
                href="${url}"
                target="_blank"
                rel="noopener noreferrer"
                style="
                    color:#2563eb;
                    font-weight:600;
                    text-decoration:none;
                "
            >
                View Map
            </a>

            <small style="
                display:block;
                margin-top:5px;
                color:#64748b;
            ">
                ${latitude.toFixed(5)}, ${longitude.toFixed(5)}
            </small>
        `;
    }


    // ==========================================
    // RENDER COMPLAINT STATUS
    // ==========================================

    function renderStatus(item) {

        const currentStatus = statusOptions.includes(item.status)
            ? item.status
            : "Submitted";

        return `
            <div class="admin-status-control">

                <select
                    class="status-select"
                    data-id="${safe(item.id)}"
                >

                    ${statusOptions.map(status => `
                        <option
                            value="${status}"
                            ${status === currentStatus ? "selected" : ""}
                        >
                            ${status}
                        </option>
                    `).join("")}

                </select>

                <button
                    class="status-update-btn"
                    data-id="${safe(item.id)}"
                    type="button"
                >
                    Update
                </button>

            </div>
        `;
    }


    // ==========================================
    // RENDER ADMIN COMPLAINT HISTORY
    // ==========================================

    function renderHistory(records) {

        const tbody = prepareTable();

        if (!tbody) return;

        if (!Array.isArray(records) || records.length === 0) {

            tbody.innerHTML = `
                <tr>
                    <td colspan="9">
                        No submissions available.
                    </td>
                </tr>
            `;

            return;
        }

        tbody.innerHTML = records.map(item => {

            const result = String(
                item.result || "Unknown"
            );

            const hasResultConfidence =
                item.confidence !== null &&
                item.confidence !== undefined &&
                Number.isFinite(Number(item.confidence));

            const confidenceText = hasResultConfidence
                ? `${Number(item.confidence).toFixed(2)}% confidence`
                : "Confidence unavailable";

            const isPothole =
                result.toLowerCase() === "pothole";

            return `
                <tr>

                    <td>
                        ${safe(item.id)}
                    </td>

                    <td>
                        <strong>
                            ${safe(item.user_name || "Unknown")}
                        </strong>

                        <small style="
                            display:block;
                            margin-top:4px;
                            color:#64748b;
                        ">
                            ${safe(item.user_email || "")}
                        </small>
                    </td>

                    <td>
                        ${safe(item.image_name || "Image")}
                    </td>

                    <td>

                        <strong class="${
                            isPothole
                                ? "pothole-result"
                                : "normal-result"
                        }">
                            ${safe(result)}
                        </strong>

                        <small style="
                            display:block;
                            margin-top:5px;
                            color:#64748b;
                        ">
                            ${safe(confidenceText)}
                        </small>

                    </td>

                    <td>
                        ${renderSeverity(item)}
                    </td>

                    <td>
                        ${renderPriority(item)}
                    </td>

                    <td>
                        ${renderLocation(item)}
                    </td>

                    <td>
                        ${renderStatus(item)}
                    </td>

                    <td>
                        ${safe(item.created_at || "Not available")}
                    </td>

                </tr>
            `;

        }).join("");
    }


    // ==========================================
    // LOAD ADMIN HISTORY
    // ==========================================

    async function loadHistory() {

        try {

            const data = await apiRequest(
                "/api/admin/history"
            );

            const records =
                Array.isArray(data) ? data :
                data.history || data.analyses || data.records || [];

            renderHistory(records);

        } catch (error) {

            console.error("History error:", error);

            const tbody = document.getElementById(
                "adminHistoryTable"
            );

            if (tbody) {

                tbody.innerHTML = `
                    <tr>
                        <td colspan="9">
                            ${safe(error.message)}
                        </td>
                    </tr>
                `;
            }
        }
    }


    // ==========================================
    // UPDATE COMPLAINT STATUS
    // ==========================================

    async function updateComplaintStatus(id, status, button) {

        try {

            if (button) {
                button.disabled = true;
                button.textContent = "Updating...";
            }

            await apiRequest(
                `/api/admin/complaint/${id}/status`,
                {
                    method: "PUT",
                    body: JSON.stringify({
                        status: status
                    })
                }
            );

            alert("Complaint status updated successfully!");

            await loadHistory();
            await loadStatistics();
            await loadSeverityStatistics();

        } catch (error) {

            alert(
                "Status update failed: " + error.message
            );

            if (button) {
                button.disabled = false;
                button.textContent = "Update";
            }
        }
    }


    // ==========================================
    // STATUS UPDATE BUTTON EVENT
    // ==========================================

    document.addEventListener("click", event => {

        const button = event.target.closest(
            ".status-update-btn"
        );

        if (!button) return;

        const id = button.dataset.id;

        const select = document.querySelector(
            `.status-select[data-id="${CSS.escape(id)}"]`
        );

        if (!select) return;

        updateComplaintStatus(
            id,
            select.value,
            button
        );
    });


    // ==========================================
    // REFRESH ADMIN RECORDS
    // ==========================================

    const refreshAdminButton = document.getElementById(
        "refreshAdmin"
    );

    if (refreshAdminButton) {

        refreshAdminButton.addEventListener("click", async () => {

            refreshAdminButton.disabled = true;
            refreshAdminButton.textContent = "Refreshing...";

            await loadStatistics();
            await loadSeverityStatistics();
            await loadHistory();

            refreshAdminButton.disabled = false;
            refreshAdminButton.textContent = "Refresh Records";

        });
    }


    // ==========================================
    // INITIALIZE ADMIN DASHBOARD
    // ==========================================

    async function initializeAdminDashboard() {

        await loadStatistics();
        await loadSeverityStatistics();
        await loadHistory();

    }

    initializeAdminDashboard();


    // ==========================================
    // AUTOMATIC DASHBOARD REFRESH
    // ==========================================

    setInterval(() => {

        loadStatistics();
        loadSeverityStatistics();
        loadHistory();

    }, 30000);

});
