
document.addEventListener("DOMContentLoaded", function () {
    const form = document.getElementById("register-form");

    if (!form) return;

    const steps = document.querySelectorAll(".register-step");
    const progressSteps = document.querySelectorAll(".progress-step");

    let currentStep = 1;

    // Afficher une étape
    function showStep(stepNumber) {
        currentStep = stepNumber;

        steps.forEach((step) => {
            const number = Number(step.dataset.step);

            step.classList.toggle("active", number === stepNumber);
        });

        progressSteps.forEach((step) => {
            const number = Number(step.dataset.step);

            step.classList.toggle("active", number === stepNumber);
            step.classList.toggle("completed", number < stepNumber);
        });

        const card = form.closest(".register-card");

        if (card) {
            card.scrollIntoView({
                behavior: "smooth",
                block: "start"
            });
        }
    }

    // Vérifier si une étape contient des erreurs Django
    function stepContainsErrors(step) {
        return Boolean(
            step.querySelector(
                ".errorlist, .form-errors, .field-error"
            )
        );
    }

    // Retrouver automatiquement l'étape qui contient une erreur
    function findStepWithErrors() {
        for (const step of steps) {
            if (stepContainsErrors(step)) {
                return Number(step.dataset.step);
            }
        }

        return 1;
    }

    // Vérification des champs avant de passer à l'étape suivante
    document.querySelectorAll(".next-step").forEach((button) => {
        button.addEventListener("click", function () {
            const currentSection = form.querySelector(
                `.register-step[data-step="${currentStep}"]`
            );

            if (!currentSection) return;

            const fields = currentSection.querySelectorAll(
                "input, select, textarea"
            );

            for (const field of fields) {
                if (!field.checkValidity()) {
                    field.reportValidity();
                    field.focus();
                    return;
                }
            }

            if (currentStep < steps.length) {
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

    // Vérification visuelle du mot de passe
    const passwordInput = document.getElementById("id_password");

    if (passwordInput) {
        const checks = {
            length: document.getElementById("length-check"),
            uppercase: document.getElementById("uppercase-check"),
            lowercase: document.getElementById("lowercase-check"),
            number: document.getElementById("number-check")
        };

        function validatePassword() {
            const password = passwordInput.value;

            const results = {
                length: password.length >= 8,
                uppercase: /[A-Z]/.test(password),
                lowercase: /[a-z]/.test(password),
                number: /[0-9]/.test(password)
            };

            for (const criterion in results) {
                if (checks[criterion]) {
                    checks[criterion].classList.toggle(
                        "valid",
                        results[criterion]
                    );
                }
            }
        }

        passwordInput.addEventListener("input", validatePassword);

        validatePassword();
    }

    // Au chargement : afficher l'étape contenant les erreurs Django
    const initialStep = findStepWithErrors();

    showStep(initialStep);
});
