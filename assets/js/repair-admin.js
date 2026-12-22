
document.addEventListener("DOMContentLoaded", () => {

    const table = document.getElementById("verificationHistoryTable");

    const totalElement = document.getElementById("totalVerifications");
    const repairedElement = document.getElementById("potentiallyRepaired");
    const detectedElement = document.getElementById("stillDetected");

    const refreshButton = document.getElementById("refreshVerifications");

    // ----------------------------------------
    // HTML ESCAPING
    // ----------------------------------------

    function escapeHTML(value) {
        return String(value ?? "").replace(/[&<>"']/g, character => ({
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#039;"
        })[character]);
    }

    // ----------------------------------------
    // DATE FORMATTING
    // ----------------------------------------

    function formatDate(dateValue) {
        if (!dateValue) return "Not available";

        const date = new Date(dateValue.replace(" ", "T"));

        if (Number.isNaN(date.getTime())) {
            return escapeHTML(dateValue);
        }

        return date.toLocaleString();
    }

    // ----------------------------------------
    // PREDICTION DISPLAY
    // ----------------------------------------

    function predictionHTML(result) {
        const safeResult = escapeHTML(result);

        if (result === "Pothole") {
            return `<span class="prediction-pothole">${safeResult}</span>`;
        }

        if (result === "Normal") {
            return `<span class="prediction-normal">${safeResult}</span>`;
        }

        return safeResult;
    }

    // ----------------------------------------
    // VERIFICATION STATUS
    // ----------------------------------------

    function statusHTML(status) {
        let badgeClass = "verification-badge neutral";

        if (status === "Potentially Repaired") {
            badgeClass = "verification-badge";
        } else if (
            status === "Pothole Still Detected" ||
            status === "Pothole Detected in After Image"
        ) {
            badgeClass = "verification-badge warning";
        }

        return `
            <span class="${badgeClass}">
                ${escapeHTML(status)}
            </span>
        `;
    }

    // ----------------------------------------
    // IMAGE POPUP CREATION
    // ----------------------------------------

    const modal = document.createElement("div");

    modal.id = "repairImageModal";

    modal.innerHTML = `
        <div class="repair-modal-content">

            <button
                type="button"
                class="repair-modal-close"
                aria-label="Close image preview"
            >
                &times;
            </button>

            <h3 id="repairModalTitle">Image Preview</h3>

            <img
                id="repairModalImage"
                src=""
                alt="Full size repair verification image"
            >

            <p id="repairModalCaption"></p>

        </div>
    `;

    document.body.appendChild(modal);

    // ----------------------------------------
    // POPUP STYLES
    // ----------------------------------------

    const modalStyles = document.createElement("style");

    modalStyles.textContent = `
        #repairImageModal {
            display: none;
            position: fixed;
            inset: 0;
            z-index: 99999;
            background: rgba(10, 18, 30, 0.88);
            justify-content: center;
            align-items: center;
            padding: 20px;
        }

        #repairImageModal.active {
            display: flex;
        }

        .repair-modal-content {
            position: relative;
            background: #ffffff;
            width: 100%;
            max-width: 850px;
            max-height: 90vh;
            padding: 25px;
            border-radius: 16px;
            text-align: center;
            overflow: auto;
            box-shadow: 0 15px 50px rgba(0, 0, 0, 0.3);
        }

        .repair-modal-content h3 {
            margin: 0 40px 20px;
            color: #172b4d;
            font-size: 20px;
        }

        #repairModalImage {
            display: block;
            max-width: 100%;
            max-height: 68vh;
            width: auto;
            height: auto;
            object-fit: contain;
            margin: auto;
            border-radius: 10px;
        }

        #repairModalCaption {
            margin-top: 15px;
            color: #64748b;
            font-size: 14px;
        }

        .repair-modal-close {
            position: absolute;
            top: 12px;
            right: 16px;
            width: 38px;
            height: 38px;
            border: none;
            border-radius: 50%;
            background: #f1f5f9;
            color: #172b4d;
            font-size: 27px;
            cursor: pointer;
            line-height: 1;
        }

        .repair-modal-close:hover {
            background: #e2e8f0;
        }

        .repair-image-link {
            display: inline-block;
            cursor: pointer;
        }

        .repair-image-thumbnail {
            width: 100px;
            height: 75px;
            object-fit: cover;
            border-radius: 8px;
            border: 1px solid #dce4dc;
            cursor: pointer;
            transition: transform 0.2s, box-shadow 0.2s;
        }

        .repair-image-thumbnail:hover {
            transform: scale(1.06);
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.18);
        }

        @media (max-width: 600px) {
            .repair-modal-content {
                padding: 18px;
            }

            #repairModalImage {
                max-height: 60vh;
            }
        }
    `;

    document.head.appendChild(modalStyles);

    const modalImage = modal.querySelector("#repairModalImage");
    const modalTitle = modal.querySelector("#repairModalTitle");
    const modalCaption = modal.querySelector("#repairModalCaption");
    const closeButton = modal.querySelector(".repair-modal-close");

    // ----------------------------------------
    // OPEN IMAGE POPUP
    // ----------------------------------------

    function openImageModal(imageURL, label) {
        modalImage.src = imageURL;
        modalImage.alt = label;
        modalTitle.textContent = label;
        modalCaption.textContent = "Full-size " + label.toLowerCase();

        modal.classList.add("active");
        document.body.style.overflow = "hidden";
    }

    // ----------------------------------------
    // CLOSE IMAGE POPUP
    // ----------------------------------------

    function closeImageModal() {
        modal.classList.remove("active");
        modalImage.src = "";
        document.body.style.overflow = "";
    }

    closeButton.addEventListener("click", closeImageModal);

    modal.addEventListener("click", event => {
        if (event.target === modal) {
            closeImageModal();
        }
    });

    document.addEventListener("keydown", event => {
        if (event.key === "Escape" && modal.classList.contains("active")) {
            closeImageModal();
        }
    });

    // ----------------------------------------
    // IMAGE PREVIEW
    // ----------------------------------------

    function imagePreview(filename, label) {

        if (!filename) {
            return `<span>Image unavailable</span>`;
        }

        const imageURL =
            "/api/admin/repair-image/" +
            encodeURIComponent(filename);

        return `
            <a
                href="${imageURL}"
                class="repair-image-link"
                data-image-url="${imageURL}"
                data-image-label="${escapeHTML(label)}"
                title="Click to enlarge ${escapeHTML(label)}"
            >
                <img
                    src="${imageURL}"
                    alt="${escapeHTML(label)}"
                    loading="lazy"
                    class="repair-image-thumbnail"
                    onerror="this.style.display='none'; this.nextElementSibling.style.display='inline';"
                >

                <span style="display:none;">
                    Image unavailable
                </span>
            </a>
        `;
    }

    // ----------------------------------------
    // IMAGE CLICK HANDLER
    // ----------------------------------------

    table.addEventListener("click", event => {

        const imageLink = event.target.closest(".repair-image-link");

        if (!imageLink) return;

        event.preventDefault();

        const imageURL = imageLink.dataset.imageUrl;
        const label = imageLink.dataset.imageLabel || "Repair image";

        if (imageURL) {
            openImageModal(imageURL, label);
        }
    });

    // ----------------------------------------
    // LOAD VERIFICATION RECORDS
    // ----------------------------------------

    async function loadVerifications() {

        table.innerHTML = `
            <tr>
                <td colspan="10" class="verification-message">
                    Loading verification records...
                </td>
            </tr>
        `;

        try {

            const response = await fetch(
                "/api/admin/repair-verifications",
                {
                    method: "GET",
                    credentials: "include",
                    headers: {
                        "Accept": "application/json"
                    }
                }
            );

            if (response.status === 401 || response.status === 403) {
                window.location.href = "/login";
                return;
            }

            const data = await response.json();

            if (!response.ok || !data.success) {
                throw new Error(
                    data.message || "Unable to load verification records."
                );
            }

            const records = Array.isArray(data.verifications)
                ? data.verifications
                : [];

            const total = records.length;

            const repaired = records.filter(record =>
                record.verification_result === "Potentially Repaired"
            ).length;

            const stillDetected = records.filter(record =>
                record.verification_result === "Pothole Still Detected"
            ).length;

            totalElement.textContent = total;
            repairedElement.textContent = repaired;
            detectedElement.textContent = stillDetected;

            if (records.length === 0) {
                table.innerHTML = `
                    <tr>
                        <td colspan="10" class="verification-message">
                            No repair verification records found.
                        </td>
                    </tr>
                `;
                return;
            }

            table.innerHTML = records.map(record => `

                <tr>

                    <td>#${escapeHTML(record.id)}</td>

                    <td>
                        <strong>
                            ${escapeHTML(record.user_name || "Unknown")}
                        </strong>
                        <small>
                            ${escapeHTML(record.user_email || "")}
                        </small>
                    </td>

                    <td>
                        ${imagePreview(record.before_image, "Before image")}
                    </td>

                    <td>
                        ${predictionHTML(record.before_result)}
                    </td>

                    <td>
                        ${escapeHTML(record.before_confidence)}%
                    </td>

                    <td>
                        ${imagePreview(record.after_image, "After image")}
                    </td>

                    <td>
                        ${predictionHTML(record.after_result)}
                    </td>

                    <td>
                        ${escapeHTML(record.after_confidence)}%
                    </td>

                    <td>
                        ${statusHTML(record.verification_result)}
                    </td>

                    <td>
                        ${formatDate(record.created_at)}
                    </td>

                </tr>

            `).join("");

        } catch (error) {

            console.error("Verification loading error:", error);

            table.innerHTML = `
                <tr>
                    <td colspan="10" class="verification-message">
                        Unable to load repair verification records.
                        Please refresh.
                    </td>
                </tr>
            `;
        }
    }

    // ----------------------------------------
    // REFRESH BUTTON
    // ----------------------------------------

    refreshButton.addEventListener("click", loadVerifications);

    // Initial loading
    loadVerifications();

});
