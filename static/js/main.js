/**
 * Atmiya E-Commerce Main JavaScript
 */

document.addEventListener("DOMContentLoaded", () => {
    // Back to top button
    const backToTopBtn = document.getElementById("backToTopBtn");
    if (backToTopBtn) {
        backToTopBtn.addEventListener("click", (e) => {
            e.preventDefault();
            window.scrollTo({ top: 0, behavior: "smooth" });
        });
    }

    // Auto dismiss flash alerts after 5 seconds
    const alerts = document.querySelectorAll(".alert-dismissible");
    alerts.forEach((alert) => {
        setTimeout(() => {
            const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
            if (bsAlert) {
                bsAlert.close();
            }
        }, 5000);
    });

    // Password Toggle Helper
    const togglePasswordBtns = document.querySelectorAll(".toggle-password-btn");
    togglePasswordBtns.forEach((btn) => {
        btn.addEventListener("click", function() {
            const targetInputId = this.getAttribute("data-target");
            const targetInput = document.getElementById(targetInputId);
            if (targetInput) {
                if (targetInput.type === "password") {
                    targetInput.type = "text";
                    this.innerHTML = '<i class="bi bi-eye-slash"></i>';
                } else {
                    targetInput.type = "password";
                    this.innerHTML = '<i class="bi bi-eye"></i>';
                }
            }
        });
    });

    // Live Search Autocomplete
    const searchInput = document.getElementById("globalSearchInput");
    const dropdown = document.getElementById("autocompleteDropdown");
    let debounceTimer;

    if (searchInput && dropdown) {
        searchInput.addEventListener("input", function () {
            clearTimeout(debounceTimer);
            const query = this.value.trim();

            if (query.length < 2) {
                dropdown.classList.add("d-none");
                dropdown.innerHTML = "";
                return;
            }

            debounceTimer = setTimeout(() => {
                fetch(`/s/api/autocomplete/?q=${encodeURIComponent(query)}`)
                    .then(res => res.json())
                    .then(data => {
                        let html = "";
                        
                        if (data.categories && data.categories.length > 0) {
                            html += '<div class="p-2 border-bottom bg-light small fw-bold text-muted">CATEGORIES</div>';
                            data.categories.forEach(c => {
                                html += `<a href="/s/?category=${c.slug}" class="dropdown-item py-2 small d-flex align-items-center"><i class="bi bi-tag text-muted me-2"></i> ${c.name}</a>`;
                            });
                        }

                        if (data.products && data.products.length > 0) {
                            html += '<div class="p-2 border-bottom bg-light small fw-bold text-muted">PRODUCTS</div>';
                            data.products.forEach(p => {
                                html += `
                                    <a href="/product/${p.slug}/" class="dropdown-item py-2 d-flex align-items-center gap-2">
                                        <img src="${p.image || 'https://placehold.co/40x40/f8f9fa/6c757d?text=P'}" style="width: 36px; height: 36px; object-fit: contain;" class="rounded border">
                                        <div class="text-truncate">
                                            <div class="small fw-semibold text-dark text-truncate">${p.name}</div>
                                            <div class="small text-danger fw-bold">₹${p.price}</div>
                                        </div>
                                    </a>
                                `;
                            });
                        }

                        if (!html) {
                            html = `<div class="p-3 text-center small text-muted">No instant suggestions for "${query}"</div>`;
                        }

                        dropdown.innerHTML = html;
                        dropdown.classList.remove("d-none");
                    })
                    .catch(() => {
                        dropdown.classList.add("d-none");
                    });
            }, 250);
        });

        // Hide dropdown when clicking outside
        document.addEventListener("click", (e) => {
            if (!searchInput.contains(e.target) && !dropdown.contains(e.target)) {
                dropdown.classList.add("d-none");
            }
        });
    }
});
