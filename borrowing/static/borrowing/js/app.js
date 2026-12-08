(function () {
    'use strict';

    function getCookie(name) {
        const value = `; ${document.cookie}`;
        const parts = value.split(`; ${name}=`);
        if (parts.length === 2) {
            return decodeURIComponent(parts.pop().split(';').shift());
        }
        return '';
    }

    function escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text ?? '';
        return div.innerHTML;
    }

    function renderConditionBadge(condition) {
        if (condition === 'Good') {
            return '<span class="badge-pill-soft badge-soft-success"><i class="bi bi-check-circle-fill"></i>Good</span>';
        }
        if (condition === 'Fair') {
            return '<span class="badge-pill-soft badge-soft-warning"><i class="bi bi-dash-circle-fill"></i>Fair</span>';
        }
        return '<span class="badge-pill-soft badge-soft-danger"><i class="bi bi-wrench-adjustable"></i>Needs Repair</span>';
    }

    function renderEquipmentRows(items) {
        const tbody = document.getElementById('equipment-table-body');
        if (!tbody) return;

        if (!items || items.length === 0) {
            tbody.innerHTML = `
                <tr>
                    <td colspan="7">
                        <div class="empty-state">
                            <div class="empty-state-icon"><i class="bi bi-box-seam"></i></div>
                            <div class="fw-semibold text-dark">No equipment items found</div>
                            <div class="small">Try adjusting your search or add a new equipment item.</div>
                        </div>
                    </td>
                </tr>
            `;
            return;
        }

        tbody.innerHTML = items.map((item) => {
            const availClass = item.available_quantity === 0 ? 'text-danger' : 'text-success';
            return `
                <tr id="equipment-row-${item.id}">
                    <td><code class="fw-semibold text-dark">${escapeHtml(item.item_code)}</code></td>
                    <td class="fw-semibold">${escapeHtml(item.name)}</td>
                    <td><span class="badge-pill-soft badge-soft-neutral">${escapeHtml(item.category)}</span></td>
                    <td>
                        <span class="fw-bold ${availClass}">${item.available_quantity}</span>
                        <span class="text-muted small">/ ${item.total_quantity}</span>
                    </td>
                    <td>${renderConditionBadge(item.condition)}</td>
                    <td class="text-muted small">${escapeHtml(item.location)}</td>
                    <td class="text-end">
                        <div class="btn-group btn-group-sm" role="group" aria-label="Equipment actions">
                            <a href="${escapeHtml(item.update_url)}" id="btn-edit-equipment-${item.id}" class="btn btn-outline-primary">
                                <i class="bi bi-pencil me-1"></i>Edit
                            </a>
                            <a href="${escapeHtml(item.delete_url)}" id="btn-delete-equipment-${item.id}" class="btn btn-outline-danger">
                                <i class="bi bi-trash me-1"></i>Delete
                            </a>
                        </div>
                    </td>
                </tr>
            `;
        }).join('');
    }

    function showPageAlert(message, type = 'success') {
        const container = document.getElementById('alert-container');
        if (!container) return;
        const wrapper = document.createElement('div');
        wrapper.className = `alert alert-${type} alert-dismissible fade show`;
        wrapper.setAttribute('role', 'alert');
        wrapper.innerHTML = `
            ${escapeHtml(message)}
            <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
        `;
        container.prepend(wrapper);
    }

    document.addEventListener('DOMContentLoaded', () => {
        document.querySelectorAll('.category-progress-bar[data-pct]').forEach((bar) => {
            const pct = Number(bar.dataset.pct);
            if (!Number.isNaN(pct)) {
                bar.style.width = `${Math.max(0, Math.min(100, pct))}%`;
            }
        });

        const searchInput = document.getElementById('equipment-search');
        const categorySelect = document.getElementById('equipment-category-filter');
        const resetBtn = document.getElementById('btn-reset-filters');
        const quickAddForm = document.getElementById('quick-add-equipment-form');

        let debounceTimer = null;

        async function fetchEquipment() {
            if (!searchInput) return;
            const apiUrl = searchInput.dataset.apiUrl;
            const params = new URLSearchParams();
            const q = searchInput.value.trim();
            const category = categorySelect ? categorySelect.value.trim() : '';

            if (q) params.set('q', q);
            if (category) params.set('category', category);

            const url = params.toString() ? `${apiUrl}?${params.toString()}` : apiUrl;
            try {
                const response = await fetch(url, {
                    headers: { 'Accept': 'application/json' },
                });
                if (!response.ok) {
                    showPageAlert('Unable to load equipment list. Please refresh or sign in again.', 'danger');
                    return;
                }
                const data = await response.json();
                renderEquipmentRows(data.items);
            } catch (err) {
                showPageAlert('Network error while filtering equipment.', 'danger');
            }
        }

        if (searchInput) {
            searchInput.addEventListener('input', () => {
                clearTimeout(debounceTimer);
                debounceTimer = setTimeout(fetchEquipment, 200);
            });
        }

        if (categorySelect) {
            categorySelect.addEventListener('change', fetchEquipment);
        }

        if (resetBtn) {
            resetBtn.addEventListener('click', () => {
                if (searchInput) searchInput.value = '';
                if (categorySelect) categorySelect.value = '';
                fetchEquipment();
            });
        }

        if (quickAddForm) {
            quickAddForm.addEventListener('submit', async (event) => {
                event.preventDefault();
                const errorBox = document.getElementById('quick-add-errors');
                if (errorBox) {
                    errorBox.classList.add('d-none');
                    errorBox.textContent = '';
                }

                const payload = {
                    item_code: quickAddForm.item_code.value.trim(),
                    name: quickAddForm.name.value.trim(),
                    category: quickAddForm.category.value.trim(),
                    total_quantity: Number(quickAddForm.total_quantity.value),
                    available_quantity: Number(quickAddForm.available_quantity.value),
                    condition: quickAddForm.condition.value,
                    location: quickAddForm.location.value.trim(),
                };

                try {
                    const response = await fetch(quickAddForm.dataset.apiUrl, {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json',
                            'X-CSRFToken': getCookie('csrftoken'),
                            'Accept': 'application/json',
                        },
                        body: JSON.stringify(payload),
                    });

                    const data = await response.json();
                    if (!response.ok) {
                        const errorMessages = data.errors
                            ? Object.entries(data.errors).map(([field, errs]) => `${field}: ${errs.join(', ')}`).join(' | ')
                            : (data.error || 'Failed to create equipment.');
                        if (errorBox) {
                            errorBox.textContent = errorMessages;
                            errorBox.classList.remove('d-none');
                        }
                        return;
                    }

                    quickAddForm.reset();
                    const modalEl = document.getElementById('quickAddEquipmentModal');
                    if (modalEl && window.bootstrap) {
                        const modalInstance = window.bootstrap.Modal.getInstance(modalEl);
                        if (modalInstance) modalInstance.hide();
                    }

                    if (categorySelect && payload.category) {
                        const exists = Array.from(categorySelect.options).some(
                            (opt) => opt.value.toLowerCase() === payload.category.toLowerCase()
                        );
                        if (!exists) {
                            const opt = document.createElement('option');
                            opt.value = payload.category;
                            opt.textContent = payload.category;
                            categorySelect.appendChild(opt);
                        }
                    }

                    showPageAlert(`Equipment "${data.item.name}" added via API.`, 'success');
                    await fetchEquipment();
                } catch (err) {
                    if (errorBox) {
                        errorBox.textContent = 'Network error while saving equipment.';
                        errorBox.classList.remove('d-none');
                    }
                }
            });
        }
    });
})();

