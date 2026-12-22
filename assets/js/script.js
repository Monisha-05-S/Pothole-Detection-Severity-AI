
const input = document.getElementById("imageInput");

const dropZone = document.getElementById("dropZone");

const preview = document.getElementById("imagePreview");

const uploadContent = document.getElementById("uploadContent");

const analyzeBtn = document.getElementById("analyzeBtn");

const fileInfo = document.getElementById("fileInfo");

const fileName = document.getElementById("fileName");

const removeImage = document.getElementById("removeImage");

const resultEmpty = document.getElementById("resultEmpty");

const resultMessage = document.getElementById("resultMessage");

let selectedFile = null;

let previewUrl = null;


// IMAGE UPLOAD

function loadImage(file) {

    if (!file) {
        return;
    }

    if (!file.type.startsWith("image/")) {

        alert("Please select a valid image file.");

        return;

    }

    if (file.size > 10 * 1024 * 1024) {

        alert("Please select an image smaller than 10 MB.");

        return;

    }

    selectedFile = file;

    if (previewUrl) {

        URL.revokeObjectURL(previewUrl);

    }

    previewUrl = URL.createObjectURL(file);

    preview.src = previewUrl;

    preview.hidden = false;

    uploadContent.hidden = true;

    fileInfo.hidden = false;

    fileName.textContent = file.name;

    analyzeBtn.disabled = false;

    resultEmpty.hidden = true;

    resultMessage.hidden = true;

}


// FILE INPUT

input.addEventListener("change", function(event) {

    loadImage(event.target.files[0]);

});


// DRAG AND DROP

["dragenter", "dragover"].forEach(function(type) {

    dropZone.addEventListener(type, function(event) {

        event.preventDefault();

        dropZone.classList.add("dragover");

    });

});


["dragleave", "drop"].forEach(function(type) {

    dropZone.addEventListener(type, function(event) {

        event.preventDefault();

        dropZone.classList.remove("dragover");

    });

});


dropZone.addEventListener("drop", function(event) {

    loadImage(event.dataTransfer.files[0]);

});


// REMOVE IMAGE

removeImage.addEventListener("click", function() {

    selectedFile = null;

    input.value = "";

    preview.removeAttribute("src");

    preview.hidden = true;

    uploadContent.hidden = false;

    fileInfo.hidden = true;

    analyzeBtn.disabled = true;

    resultMessage.hidden = true;

    resultEmpty.hidden = false;

    if (previewUrl) {

        URL.revokeObjectURL(previewUrl);

    }

    previewUrl = null;

});


// ANALYZE BUTTON

analyzeBtn.addEventListener("click", function() {

    if (!selectedFile) {

        return;

    }

    resultEmpty.hidden = true;

    resultMessage.hidden = false;

});


// MOBILE NAVIGATION

document.getElementById("menuBtn").addEventListener("click", function() {

    document.getElementById("nav").classList.toggle("open");

});


document.querySelectorAll(".nav a").forEach(function(link) {

    link.addEventListener("click", function() {

        document.getElementById("nav").classList.remove("open");

    });

});
