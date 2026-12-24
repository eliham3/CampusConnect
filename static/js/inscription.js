
document.addEventListener("DOMContentLoaded", function () {
    const form = document.getElementById("register-form");

    if (!form) return;

    const steps = document.querySelectorAll(".register-step");
    const progressSteps = document.querySelectorAll(".progress-step");

    let currentStep = 1;

    function showStep(stepNumber) {
        currentStep = stepNumber;

        // Afficher uniquement l'étape demandée
        steps.forEach((step) => {
            step.classList.toggle(
                "active",
                Number(step.dataset.step) === stepNumber
            );
        });

        // Mettre à jour l'indicateur de progression
        progressSteps.forEach((step) => {
            const number = Number(step.dataset.step);

            step.classList.toggle("active", number === stepNumber);
            step.classList.toggle("completed", number < stepNumber);
        });

        // Revenir en haut de la carte
        form.closest(".register-card").scrollIntoView({
            behavior: "smooth",
            block: "start"
        });
    }

    // Boutons Continuer
    document.querySelectorAll(".next-step").forEach((button) => {
        button.addEventListener("click", function () {
            const currentSection = document.querySelector(
                `.register-step[data-step="${currentStep}"]`
            );

            // Vérifier les champs de l'étape actuelle
            const fields = currentSection.querySelectorAll(
                "input, select, textarea"
            );

            for (const field of fields) {
                if (!field.checkValidity()) {
                    field.reportValidity();
                    return;
                }
            }

            if (currentStep < 3) {
                showStep(currentStep + 1);
            }
        });
    });

    // Boutons Retour
    document.querySelectorAll(".previous-step").forEach((button) => {
        button.addEventListener("click", function () {
            if (currentStep > 1) {
                showStep(currentStep - 1);
            }
        });
    });

    // Afficher la première étape au chargement
    showStep(1);
});


// Vérification des critères du mot de passe
document.addEventListener("DOMContentLoaded", function () {
    const passwordInput = document.getElementById("id_password");

    if (!passwordInput) return;

    const checks = {
        length: document.getElementById("length-check"),
        uppercase: document.getElementById("uppercase-check"),
        lowercase: document.getElementById("lowercase-check"),
        number: document.getElementById("number-check")
    };

    passwordInput.addEventListener("input", function () {
        const password = passwordInput.value;

        const results = {
            length: password.length >= 8,
            uppercase: /[A-Z]/.test(password),
            lowercase: /[a-z]/.test(password),
            number: /[0-9]/.test(password)
        };

        for (const criterion in results) {
            checks[criterion].classList.toggle(
                "valid",
                results[criterion]
            );
        }
    });
});
