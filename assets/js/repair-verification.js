
document.addEventListener("DOMContentLoaded", () => {

    const beforeInput = document.getElementById("beforeImage");
    const afterInput = document.getElementById("afterImage");

    const beforePreview = document.getElementById("beforePreview");
    const afterPreview = document.getElementById("afterPreview");

    const compareButton = document.getElementById("compareButton");
    const resultSection = document.getElementById("resultSection");
    const errorMessage = document.getElementById("errorMessage");

    const MAX_IMAGE_SIZE = 5 * 1024 * 1024;
    const MAX_TOTAL_SIZE = 10 * 1024 * 1024;

    let beforeObjectURL = null;
    let afterObjectURL = null;


    // =====================================
    // OPEN FILE PICKERS
    // =====================================

    document.getElementById("chooseBeforeButton")
        .addEventListener("click", () => {
            beforeInput.click();
        });

    document.getElementById("chooseAfterButton")
        .addEventListener("click", () => {
            afterInput.click();
        });


    // =====================================
    // ERROR HANDLING
    // =====================================

    function showError(message) {
        errorMessage.textContent = message;
        errorMessage.style.display = "block";
    }

    function clearError() {
        errorMessage.textContent = "";
        errorMessage.style.display = "none";
    }


    // =====================================
    // IMAGE VALIDATION
    // =====================================

    function isValidImage(file) {
        return ["image/jpeg", "image/png"].includes(file.type);
    }


    // =====================================
    // IMAGE PREVIEW
    // =====================================

    function handleImageSelection(input, type) {

        input.addEventListener("change", () => {

            const file = input.files[0];

            if (!file) return;

            if (!isValidImage(file)) {
                showError("Please select a JPG or PNG image.");
                input.value = "";
                return;
            }

            if (file.size > MAX_IMAGE_SIZE) {
                showError("Each image must be smaller than 5 MB.");
                input.value = "";
                return;
            }

            clearError();
            resultSection.style.display = "none";

            const isBefore = type === "before";

            const preview = isBefore ? beforePreview : afterPreview;

            const placeholder = document.getElementById(
                isBefore ? "beforePlaceholder" : "afterPlaceholder"
            );

            const fileDetails = document.getElementById(
                isBefore ? "beforeFileDetails" : "afterFileDetails"
            );

            const fileName = document.getElementById(
                isBefore ? "beforeFileName" : "afterFileName"
            );

            // Release previous preview URL
            if (isBefore && beforeObjectURL) {
                URL.revokeObjectURL(beforeObjectURL);
            }

            if (!isBefore && afterObjectURL) {
                URL.revokeObjectURL(afterObjectURL);
            }

            const objectURL = URL.createObjectURL(file);

            if (isBefore) {
                beforeObjectURL = objectURL;
            } else {
                afterObjectURL = objectURL;
            }

            preview.src = objectURL;
            preview.style.display = "block";

            placeholder.style.display = "none";
            fileDetails.style.display = "flex";

            fileName.textContent = file.name;

            // Clear previous comparison results
            document.getElementById("verificationStatus").textContent = "";

        });
    }

    handleImageSelection(beforeInput, "before");
    handleImageSelection(afterInput, "after");


    // =====================================
    // REMOVE IMAGE
    // =====================================

    function removeImage(type) {

        const isBefore = type === "before";

        const input = isBefore ? beforeInput : afterInput;
        const preview = isBefore ? beforePreview : afterPreview;

        const placeholder = document.getElementById(
            isBefore ? "beforePlaceholder" : "afterPlaceholder"
        );

        const fileDetails = document.getElementById(
            isBefore ? "beforeFileDetails" : "afterFileDetails"
        );

        if (isBefore && beforeObjectURL) {
            URL.revokeObjectURL(beforeObjectURL);
            beforeObjectURL = null;
        }

        if (!isBefore && afterObjectURL) {
            URL.revokeObjectURL(afterObjectURL);
            afterObjectURL = null;
        }

        input.value = "";
        preview.removeAttribute("src");
        preview.style.display = "none";

        placeholder.style.display = "flex";
        fileDetails.style.display = "none";

        resultSection.style.display = "none";
        clearError();
    }

    document.getElementById("removeBefore")
        .addEventListener("click", () => {
            removeImage("before");
        });

    document.getElementById("removeAfter")
        .addEventListener("click", () => {
            removeImage("after");
        });


    // =====================================
    // AI REPAIR VERIFICATION
    // =====================================

    compareButton.addEventListener("click", async () => {

        clearError();

        const beforeFile = beforeInput.files[0];
        const afterFile = afterInput.files[0];

        if (!beforeFile || !afterFile) {
            showError(
                "Please upload both before-repair and after-repair images."
            );
            return;
        }

        if (!isValidImage(beforeFile) || !isValidImage(afterFile)) {
            showError("Please select valid JPG or PNG images.");
            return;
        }

        if (
            beforeFile.size > MAX_IMAGE_SIZE ||
            afterFile.size > MAX_IMAGE_SIZE
        ) {
            showError("Each image must be smaller than 5 MB.");
            return;
        }

        if (beforeFile.size + afterFile.size > MAX_TOTAL_SIZE) {
            showError("The combined image size must be below 10 MB.");
            return;
        }


        // PREPARE FORM DATA

        const formData = new FormData();

        formData.append("before_image", beforeFile);
        formData.append("after_image", afterFile);


        compareButton.disabled = true;
        compareButton.textContent = "Analyzing Images...";

        resultSection.style.display = "none";


        try {

            const response = await fetch("/api/repair/verify", {
                method: "POST",
                body: formData,
                credentials: "same-origin"
            });


            // CHECK RESPONSE TYPE

            const contentType =
                response.headers.get("content-type") || "";

            if (!contentType.includes("application/json")) {

                if (response.status === 401 || response.redirected) {
                    window.location.href = "/login";
                    return;
                }

                throw new Error(
                    "Unexpected server response. Please check Flask."
                );
            }


            const data = await response.json();


            // CHECK LOGIN

            if (response.status === 401) {
                window.location.href = "/login";
                return;
            }


            // CHECK API ERROR

            if (!response.ok) {
                throw new Error(
                    data.message || "AI verification failed."
                );
            }


            // DISPLAY BEFORE RESULT

            document.getElementById("beforeResult").textContent =
                data.before_result ?? "-";

            document.getElementById("beforeConfidence").textContent =
                data.before_confidence != null
                    ? data.before_confidence + "%"
                    : "-";


            // DISPLAY AFTER RESULT

            document.getElementById("afterResult").textContent =
                data.after_result ?? "-";

            document.getElementById("afterConfidence").textContent =
                data.after_confidence != null
                    ? data.after_confidence + "%"
                    : "-";


            // DISPLAY VERIFICATION STATUS

            document.getElementById("verificationStatus").textContent =
                data.verification_result || "Comparison completed";


            // SHOW RESULTS

            resultSection.style.display = "block";

            resultSection.scrollIntoView({
                behavior: "smooth",
                block: "start"
            });

        } catch (error) {

            console.error("Repair verification error:", error);

            showError(error.message || "Something went wrong.");

        } finally {

            compareButton.disabled = false;

            compareButton.textContent =
                "✨ Compare Images Using AI";

        }

    });

});
