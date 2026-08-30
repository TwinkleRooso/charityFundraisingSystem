// to enter only letters
function allowOnlyLetters(input) {
    // 1. Remove anything that is NOT a letter or a space (removes numbers/symbols)
    input.value = input.value.replace(/[^A-Za-z\s]/g, '');

    const value = input.value.trim();
    const errorMsg = input.parentElement.querySelector(".error-msg");
    const validMsg = input.parentElement.querySelector(".valid-msg");

    // 2. Length Validation Logic
    if (value.length === 0) {
        // Field is empty
        errorMsg.innerText = "NGO Name is required";
        errorMsg.style.display = "block";
        validMsg.style.display = "none";
        input.classList.add("is-invalid");
        input.classList.remove("is-valid");
    } else if (value.length < 3) {
        // Too short
        errorMsg.innerText = "Name must be at least 3 letters";
        errorMsg.style.display = "block";
        validMsg.style.display = "none";
        input.classList.add("is-invalid");
        input.classList.remove("is-valid");
    } else {
        // Valid
        errorMsg.style.display = "none";
        validMsg.style.display = "block";
        input.classList.remove("is-invalid");
        input.classList.add("is-valid");
    }
}
function validateDate(input) {
    const errorMsg = input.parentElement.querySelector(".error-msg");
    const validMsg = input.parentElement.querySelector(".valid-msg");
    
    // Get the selected date and today's date for comparison
    const selectedDate = new Date(input.value);
    const today = new Date();
    today.setHours(0, 0, 0, 0); // Reset time to compare only dates

    if (!input.value) {
        // Field is empty
        input.classList.add("is-invalid");
        input.classList.remove("is-valid");
        errorMsg.innerText = "Registration date is required";
        errorMsg.style.display = "block";
        validMsg.style.display = "none";
    } else if (selectedDate > today) {
        // Date is in the future
        input.classList.add("is-invalid");
        input.classList.remove("is-valid");
        errorMsg.innerText = "Date cannot be in the future";
        errorMsg.style.display = "block";
        validMsg.style.display = "none";
    } else {
        // VALID: This removes the block for the "Next" button
        input.classList.remove("is-invalid");
        input.classList.add("is-valid");
        errorMsg.style.display = "none";
        validMsg.style.display = "block";
    }
}

function validateAddress(input) {
    const errorMsg = input.parentElement.querySelector(".error-msg");
    const validMsg = input.parentElement.querySelector(".valid-msg");
    const value = input.value.trim();

    if (value.length === 0) {
        // Empty Field
        input.classList.add("is-invalid");
        input.classList.remove("is-valid");
        errorMsg.innerText = "Address is required.";
        errorMsg.style.display = "block";
        validMsg.style.display = "none";
    } 
    else if (value.length < 10) {
        // Too Short
        input.classList.add("is-invalid");
        input.classList.remove("is-valid");
        errorMsg.innerText = `Please enter at least ${10 - value.length} more characters.`;
        errorMsg.style.display = "block";
        validMsg.style.display = "none";
    } 
    else {
        // VALID: This unlocks the "Next" button
        input.classList.remove("is-invalid");
        input.classList.add("is-valid");
        errorMsg.style.display = "none";
        validMsg.style.display = "block";
    }
}
// ================= USERNAME VALIDATION =================
function validateUsername(input) {
    const errorMsg = input.parentElement.querySelector(".error-msg");
    const validMsg = input.parentElement.querySelector(".valid-msg");
    const value = input.value.trim();

    if (value.length < 4) {
        input.classList.add("is-invalid");
        input.classList.remove("is-valid");
        errorMsg.innerText = "Username must be at least 4 characters";
        errorMsg.style.display = "block";
        validMsg.style.display = "none";
    } else {
        input.classList.remove("is-invalid"); // Unlocks Next Button
        input.classList.add("is-valid");
        errorMsg.style.display = "none";
        validMsg.style.display = "block";
    }
}

// ================= PASSWORD VALIDATION =================
function validatePassword() {
    const passInput = document.getElementById("ngoPassword");
    const errorMsg = passInput.parentElement.querySelector(".error-msg");
    const validMsg = passInput.parentElement.querySelector(".valid-msg");
    
    // Pattern: 6+ chars, 1 letter, 1 number
    const regex = /^(?=.*[A-Za-z])(?=.*\d).{6,}$/;

    if (!regex.test(passInput.value)) {
        passInput.classList.add("is-invalid");
        passInput.classList.remove("is-valid");
        errorMsg.innerText = "Must be 6+ chars with letters & numbers";
        errorMsg.style.display = "block";
        validMsg.style.display = "none";
    } else {
        passInput.classList.remove("is-invalid"); // Unlocks Next Button
        passInput.classList.add("is-valid");
        errorMsg.style.display = "none";
        validMsg.style.display = "block";
    }
    
    // Always re-check confirm password if main password changes
    validateConfirmPassword();
}

// ================= CONFIRM PASSWORD =================
function validateConfirmPassword() {
    const passInput = document.getElementById("ngoPassword");
    const confirmInput = document.getElementById("ngoConfirmPassword");
    const errorMsg = confirmInput.parentElement.querySelector(".error-msg");
    const validMsg = confirmInput.parentElement.querySelector(".valid-msg");

    if (confirmInput.value === "") {
        confirmInput.classList.add("is-invalid");
        errorMsg.innerText = "Please confirm your password";
        errorMsg.style.display = "block";
        validMsg.style.display = "none";
    } else if (confirmInput.value !== passInput.value) {
        confirmInput.classList.add("is-invalid");
        confirmInput.classList.remove("is-valid");
        errorMsg.innerText = "Passwords do not match";
        errorMsg.style.display = "block";
        validMsg.style.display = "none";
    } else {
        confirmInput.classList.remove("is-invalid"); // Unlocks Next Button
        confirmInput.classList.add("is-valid");
        errorMsg.style.display = "none";
        validMsg.style.display = "block";
    }
}
// to validateTrustReg number
function validateTrustReg(input) {
    // 1. Force Uppercase
    input.value = input.value.toUpperCase();
    
    const value = input.value.trim();
    const errorMsg = input.parentElement.querySelector(".error-msg");
    const validMsg = input.parentElement.querySelector(".valid-msg");

    /**
     * REGEX BREAKDOWN: ^REG\/[A-Z]{2}\/[A-Z]{2,4}\/\d{1,6}\/\d{4}$
     * ^REG\/      -> Must start with "REG/"
     * [A-Z]{2}\/  -> Followed by exactly 2 letters (State code) and "/"
     * [A-Z]{2,4}\/-> Followed by 2 to 4 letters (District code) and "/"
     * \d{1,6}\/   -> Followed by 1 to 6 digits (Serial number) and "/"
     * \d{4}$      -> Ends with exactly 4 digits (Year)
     */
    const regex = /^REG\/[A-Z]{2}\/[A-Z]{2,4}\/\d{1,6}\/\d{4}$/;

    if (value === "") {
        errorMsg.innerText = "Registration number is required";
        errorMsg.style.display = "block";
        validMsg.style.display = "none";
        input.classList.add("is-invalid");
        input.classList.remove("is-valid");
    } else if (!regex.test(value)) {
        errorMsg.innerText = "Required format: REG/KE/TVM/1234/2017";
        errorMsg.style.display = "block";
        validMsg.style.display = "none";
        input.classList.add("is-invalid");
        input.classList.remove("is-valid");
    } else {
        // Pattern matches perfectly
        errorMsg.style.display = "none";
        validMsg.style.display = "block";
        input.classList.remove("is-invalid");
        input.classList.add("is-valid");
    }
}

function validatePassword() {
    const passInput = document.getElementById("ngoPassword");
    const errorMsg = passInput.parentElement.querySelector(".error-msg");
    
    // Pattern: At least 6 characters, must contain at least one letter and one number
    const regex = /^(?=.*[A-Za-z])(?=.*\d).{6,}$/;

    if (!regex.test(passInput.value)) {
        passInput.classList.add("is-invalid");
        passInput.classList.remove("is-valid");
        errorMsg.innerText = "Must be 6+ chars with letters and numbers";
        errorMsg.style.display = "block";
    } else {
        passInput.classList.remove("is-invalid");
        passInput.classList.add("is-valid");
        errorMsg.style.display = "none";
    }
    
    // Trigger confirm check in case user edited main password after typing confirm
    validateConfirmPassword();
}

function validateConfirmPassword() {
    const passInput = document.getElementById("ngoPassword");
    const confirmInput = document.getElementById("ngoConfirmPassword");
    const errorMsg = confirmInput.parentElement.querySelector(".error-msg");

    if (confirmInput.value === "") {
        confirmInput.classList.remove("is-invalid", "is-valid");
        errorMsg.style.display = "none";
    } else if (confirmInput.value !== passInput.value) {
        confirmInput.classList.add("is-invalid");
        confirmInput.classList.remove("is-valid");
        errorMsg.innerText = "Passwords do not match";
        errorMsg.style.display = "block";
    } else {
        confirmInput.classList.remove("is-invalid");
        confirmInput.classList.add("is-valid");
        errorMsg.style.display = "none";
    }
}

// ================= ACCOUNT NUMBER =================
function validateAccountNumber(input) {
    // 1. Remove any non-digit characters immediately
    input.value = input.value.replace(/\D/g, "");

    const errorMsg = input.parentElement.querySelector(".error-msg");
    const validMsg = input.parentElement.querySelector(".valid-msg");

    // 2. Length check (most Indian banks use 9 to 18 digits)
    if (input.value.length < 9 || input.value.length > 18) {
        input.classList.add("is-invalid");
        input.classList.remove("is-valid");
        errorMsg.innerText = "Enter 9 to 18 digits";
        errorMsg.style.display = "block";
        validMsg.style.display = "none";
    } else {
        input.classList.remove("is-invalid");
        input.classList.add("is-valid");
        errorMsg.style.display = "none";
        validMsg.style.display = "block";
    }
}

// ================= IFSC CODE =================
function validateIFSC(input) {
    // 1. Convert to uppercase automatically
    input.value = input.value.toUpperCase();

    const errorMsg = input.parentElement.querySelector(".error-msg");
    const validMsg = input.parentElement.querySelector(".valid-msg");

    /**
     * REGEX: ^[A-Z]{4}0[A-Z0-9]{6}$
     * [A-Z]{4}   -> First 4 characters must be letters (Bank code)
     * 0          -> 5th character is always zero
     * [A-Z0-9]{6}-> Last 6 characters are alphanumeric (Branch code)
     */
    const ifscRegex = /^[A-Z]{4}0[A-Z0-9]{6}$/;

    if (!ifscRegex.test(input.value)) {
        input.classList.add("is-invalid");
        input.classList.remove("is-valid");
        errorMsg.innerText = "Format: 4 letters, 0, then 6 letters/numbers";
        errorMsg.style.display = "block";
        validMsg.style.display = "none";
    } else {
        input.classList.remove("is-invalid");
        input.classList.add("is-valid");
        errorMsg.style.display = "none";
        validMsg.style.display = "block";
    }
}
// ================= PHONE VALIDATION =================
function validatePhone(input) {
    // 1. Remove non-digits and limit to 10 characters
    input.value = input.value.replace(/\D/g, "").substring(0, 10);

    const errorMsg = input.parentElement.querySelector(".error-msg");
    const validMsg = input.parentElement.querySelector(".valid-msg");

    /**
     * REGEX: ^[6-9]\d{9}$
     * [6-9] -> Must start with 6, 7, 8, or 9
     * \d{9} -> Followed by exactly 9 other digits
     */
    const phoneRegex = /^[6-9]\d{9}$/;

    if (input.value.length === 0) {
        errorMsg.innerText = "Phone number is required";
        errorMsg.style.display = "block";
        validMsg.style.display = "none";
        input.classList.add("is-invalid");
    } else if (!phoneRegex.test(input.value)) {
        errorMsg.innerText = "Enter a valid 10-digit number (starts with 6-9)";
        errorMsg.style.display = "block";
        validMsg.style.display = "none";
        input.classList.add("is-invalid");
        input.classList.remove("is-valid");
    } else {
        errorMsg.style.display = "none";
        validMsg.style.display = "block";
        input.classList.remove("is-invalid");
        input.classList.add("is-valid");
    }
}

// ================= EMAIL VALIDATION =================
function validateEmail(input) {
    const errorMsg = input.parentElement.querySelector(".error-msg");
    const validMsg = input.parentElement.querySelector(".valid-msg");
    
    // Standard Email Regex
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

    if (input.value.trim() === "") {
        errorMsg.innerText = "Email is required";
        errorMsg.style.display = "block";
        validMsg.style.display = "none";
        input.classList.add("is-invalid");
    } else if (!emailRegex.test(input.value)) {
        errorMsg.innerText = "Enter a valid email address (e.g. name@ngo.org)";
        errorMsg.style.display = "block";
        validMsg.style.display = "none";
        input.classList.add("is-invalid");
        input.classList.remove("is-valid");
    } else {
        errorMsg.style.display = "none";
        validMsg.style.display = "block";
        input.classList.remove("is-invalid");
        input.classList.add("is-valid");
    }
}
function validateDescription(input) {
    const errorMsg = input.parentElement.querySelector('.error-msg');
    const validMsg = input.parentElement.querySelector('.valid-msg');

    if (input.value.length === 0) {
        errorMsg.textContent = "Description is required.";
        validMsg.style.display = "none";
        input.classList.add('is-invalid');
    } 
    else if (input.value.length < 20) {
        errorMsg.textContent = `Please enter at least ${20 - input.value.length} more characters.`;
        validMsg.style.display = "none";
        input.classList.add('is-invalid');
    } 
    else {
        errorMsg.textContent = "";
        validMsg.style.display = "block";
        input.classList.remove('is-invalid');
        input.classList.add('is-valid');
    }
}
function accountholdervalidation(input) {
    const errorMsg = input.parentElement.querySelector('.error-msg');
    const validMsg = input.parentElement.querySelector('.valid-msg');
    
    const originalValue = input.value;
    // 1. Remove numbers and special characters instantly
    input.value = input.value.replace(/[^a-zA-Z\s]/g, '');

    const value = input.value.trim();

    // 2. Handle invalid characters typed
    if (originalValue !== input.value && value.length === 0) {
        input.classList.add("is-invalid");
        input.classList.remove("is-valid");
        errorMsg.textContent = "Only letters and spaces are allowed.";
        errorMsg.style.display = "block";
        validMsg.style.display = "none";
    } 
    // 3. Handle length requirement
    else if (value.length < 3) {
        input.classList.add("is-invalid"); // This keeps the Next button locked
        input.classList.remove("is-valid");
        errorMsg.textContent = "Name must be at least 3 letters.";
        errorMsg.style.display = "block";
        validMsg.style.display = "none";
    } 
    // 4. SUCCESS: Unlocks the Next button
    else {
        input.classList.remove("is-invalid"); // CRITICAL: This allows the Next button to work
        input.classList.add("is-valid");
        errorMsg.textContent = "";
        errorMsg.style.display = "none";
        validMsg.style.display = "block";
    }
}

function validateFinalForm() {
    const step5 = document.getElementById("ngoStep5");
    const fileInputs = step5.querySelectorAll('input[type="file"]');
    let isStep5Valid = true;

    fileInputs.forEach(input => {
        if (input.hasAttribute('required') && input.files.length === 0) {
            showError(input, "Please upload this document");
            isStep5Valid = false;
        } else {
            clearError(input);
        }
    });

    if (!isStep5Valid) {
        return false; // Blocks the form submission
    }

    return true; // Allows the form to submit
}