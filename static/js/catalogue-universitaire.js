document.addEventListener("DOMContentLoaded", () => {
    const structure = document.querySelector('[data-catalogue="structure"]');
    const filiere = document.querySelector('[data-catalogue="filiere"]');
    const programme = document.querySelector('[data-catalogue="programme"]');
    const niveau = document.querySelector('[data-catalogue="niveau"]');
    if (!structure || !filiere || !programme || !niveau) return;

    const initialiser = (select, predicate, parentPresent) => {
        Array.from(select.options).forEach(option => {
            if (!option.value) { option.hidden = false; option.disabled = false; return; }
            const visible = !parentPresent || predicate(option);
            option.hidden = !visible;
            option.disabled = !visible;
        });
        if (select.selectedOptions.length && select.selectedOptions[0].disabled) select.value = "";
    };
    const filtrerFilieres = () => {
        initialiser(filiere, option => option.dataset.structure === structure.value, !!structure.value);
        filtrerProgrammes();
    };
    const filtrerProgrammes = () => {
        initialiser(programme, option => option.dataset.filiere === filiere.value, !!filiere.value);
        filtrerNiveaux();
    };
    const filtrerNiveaux = () => {
        const selectedProgram = programme.selectedOptions[0];
        const allowed = selectedProgram ? (selectedProgram.dataset.niveaux || "").split(",").filter(Boolean) : [];
        // Liste vide = ancien programme non encore paramétré : ne pas bloquer les niveaux existants.
        initialiser(niveau, option => allowed.length === 0 || allowed.includes(option.value), !!programme.value);
    };
    structure.addEventListener("change", filtrerFilieres);
    filiere.addEventListener("change", filtrerProgrammes);
    programme.addEventListener("change", filtrerNiveaux);
    filtrerFilieres();
});
