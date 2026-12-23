
document.addEventListener("DOMContentLoaded", function () {

    // EXPENSE FORM VALIDATION

    const expenseForm = document.getElementById("expenseForm");

    if (expenseForm) {

        expenseForm.addEventListener("submit", function (event) {

            const title = expenseForm.querySelector(
                '[name="title"]'
            ).value.trim();

            const amount = parseFloat(
                expenseForm.querySelector(
                    '[name="amount"]'
                ).value
            );

            const category = expenseForm.querySelector(
                '[name="category"]'
            ).value;

            const expenseDate = expenseForm.querySelector(
                '[name="expense_date"]'
            ).value;

            if (
                title === "" ||
                isNaN(amount) ||
                amount <= 0 ||
                category === "" ||
                expenseDate === ""
            ) {
                event.preventDefault();
                alert("Please enter all valid expense details.");
                return;
            }

        });

    }


    // DELETE CONFIRMATION

    const deleteForms = document.querySelectorAll(".delete-form");

    deleteForms.forEach(function (form) {

        form.addEventListener("submit", function (event) {

            const confirmed = confirm(
                "Are you sure you want to delete this expense?"
            );

            if (!confirmed) {
                event.preventDefault();
            }

        });

    });


    // EDIT FORM VALIDATION

    const editForm = document.getElementById("editForm");

    if (editForm) {

        editForm.addEventListener("submit", function (event) {

            const title = editForm.querySelector(
                '[name="title"]'
            ).value.trim();

            const amount = parseFloat(
                editForm.querySelector(
                    '[name="amount"]'
                ).value
            );

            if (title === "" || isNaN(amount) || amount <= 0) {
                event.preventDefault();
                alert("Please enter valid details.");
            }

        });

    }


    // CATEGORY-WISE PIE CHART

    const categoryCanvas = document.getElementById("categoryChart");

    if (categoryCanvas && typeof Chart !== "undefined") {

        new Chart(categoryCanvas, {

            type: "doughnut",

            data: {
                labels: categoryLabels,

                datasets: [{
                    data: categoryValues,
                    backgroundColor: [
                        "#3b82f6",
                        "#16a36a",
                        "#f59e0b",
                        "#8b5cf6",
                        "#ec4899",
                        "#06b6d4",
                        "#ef4444",
                        "#64748b"
                    ],
                    borderWidth: 2,
                    borderColor: "#ffffff"
                }]
            },

            options: {
                responsive: true,
                maintainAspectRatio: false,

                plugins: {
                    legend: {
                        position: "bottom"
                    }
                }
            }

        });

    }


    // MONTHLY EXPENSE BAR CHART

    const monthlyCanvas = document.getElementById("monthlyChart");

    if (monthlyCanvas && typeof Chart !== "undefined") {

        new Chart(monthlyCanvas, {

            type: "bar",

            data: {
                labels: monthlyLabels,

                datasets: [{
                    label: "Monthly Expenses (₹)",
                    data: monthlyValues,
                    backgroundColor: "#3b82f6",
                    borderRadius: 6,
                    maxBarThickness: 45
                }]
            },

            options: {
                responsive: true,
                maintainAspectRatio: false,

                scales: {
                    y: {
                        beginAtZero: true
                    }
                },

                plugins: {
                    legend: {
                        display: false
                    }
                }
            }

        });

    }

});
