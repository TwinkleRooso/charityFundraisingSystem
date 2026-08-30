function allowOnlyLetters(input) {
    // Remove numbers & special characters
    input.value = input.value.replace(/[^A-Za-z\s]/g, '');

    const value = input.value.trim();
    const errorMsg = input.parentElement.querySelector(".error-msg");
    const validMsg = input.parentElement.querySelector(".valid-msg");

    let minLength = 2; // default for fname

    // If last name → allow 1 letter
    if (input.name === 'lname') {
        minLength = 1;
    }

    // Validation
    if (value.length === 0) {
        showError(input, "This field is required");
        if (validMsg) validMsg.style.display = "none";

    } else if (value.length < minLength) {
        showError(input, `Must be at least ${minLength} letter${minLength > 1 ? 's' : ''}`);
        if (validMsg) validMsg.style.display = "none";

    } else {
        clearError(input);
        if (validMsg) validMsg.style.display = "block";
    }
}

// ================= USERNAME VALIDATION =================
function validateUsername(input) {
    // Allows letters, numbers, and underscores (no spaces/special chars)
    input.value = input.value.replace(/[^A-Za-z0-9@.+_-]/g, '');
    
    const errorMsg = input.parentElement.querySelector(".error-msg");
    const validMsg = input.parentElement.querySelector(".valid-msg");

    if (input.value.length < 4) {
        showError(input, "Username must be at least 4 characters");
        if(validMsg) validMsg.style.display = "none";
    } else {
        clearError(input);
        if(validMsg) validMsg.style.display = "block";
    }
}

// ================= EMAIL VALIDATION =================
function validateEmail(input) {
    const errorMsg = input.parentElement.querySelector(".error-msg");
    const validMsg = input.parentElement.querySelector(".valid-msg");
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

    if (!emailRegex.test(input.value)) {
        showError(input, "Enter a valid email (e.g., user@mail.com)");
        if(validMsg) validMsg.style.display = "none";
    } else {
        clearError(input);
        if(validMsg) validMsg.style.display = "block";
    }
}

// ================= PHONE VALIDATION =================
function validatePhone(input) {
    // 1. Remove non-digits and limit to 10
    input.value = input.value.replace(/\D/g, "").substring(0, 10);

    const errorMsg = input.parentElement.querySelector(".error-msg");
    const validMsg = input.parentElement.querySelector(".valid-msg");
    // Indian standard: starts with 6-9 and has 10 digits
    const phoneRegex = /^[6-9]\d{9}$/;

    if (!phoneRegex.test(input.value)) {
        showError(input, "Enter a valid 10-digit number (starts with 6-9)");
        if(validMsg) validMsg.style.display = "none";
    } else {
        clearError(input);
        if(validMsg) validMsg.style.display = "block";
    }
}

// Helper functions (if not already in your file)
function showError(input, message) {
    const group = input.closest('.form-group');
    const error = group.querySelector(".error-msg");
    if(error) { error.innerText = message; error.style.display = "block"; }
    input.classList.add("is-invalid");
    input.classList.remove("is-valid");
}

function clearError(input) {
    const group = input.closest('.form-group');
    const error = group.querySelector(".error-msg");
    if(error) error.style.display = "none";
    input.classList.remove("is-invalid");
    input.classList.add("is-valid");
}

// ================= ADDRESS VALIDATION =================
function validateAddress(input) {
    const value = input.value.trim();
    const validMsg = input.parentElement.querySelector(".valid-msg");

    // Check if address is at least 10 characters long to be meaningful
    if (value.length < 10) {
        showError(input, "Please enter a more detailed address");
        if(validMsg) validMsg.style.display = "none";
    } else {
        clearError(input);
        if(validMsg) validMsg.style.display = "block";
    }
}

// ================= PASSWORD VALIDATION =================
function validateDonorPassword() {
    const passInput = document.getElementById("donorPassword");
    // Regex: Minimum 6 chars, at least one letter and one number
    const regex = /^(?=.*[A-Za-z])(?=.*\d).{6,}$/;

    if (!regex.test(passInput.value)) {
        showError(passInput, "Must be 6+ chars with 1 letter & 1 number");
    } else {
        clearError(passInput);
    }
    // Re-check confirm field if user changes main password
    validateDonorConfirm();
}

// ================= CONFIRM PASSWORD =================
function validateDonorConfirm() {
    const passInput = document.getElementById("donorPassword");
    const confirmInput = document.getElementById("donorConfirmPassword");

    if (confirmInput.value === "") {
        confirmInput.classList.remove("is-invalid", "is-valid");
    } else if (confirmInput.value !== passInput.value) {
        showError(confirmInput, "Passwords do not match");
    } else {
        clearError(confirmInput);
    }
}