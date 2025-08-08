/**
 * TradeSuite Sourcing Form JavaScript
 * Handles dynamic form behavior, image uploads, and form submission
 */

document.addEventListener('DOMContentLoaded', function() {
    initSourcingForm();
});

function initSourcingForm() {
    setupDynamicTable();
    setupFormHandlers();
    setupImageUpload();
}

function setupImageUpload() {
    // Delegate event handling for image upload containers
    document.addEventListener('click', function(e) {
        if (e.target.closest('.tradesuite-image-upload-container')) {
            const container = e.target.closest('.tradesuite-image-upload-container');
            if (!container.classList.contains('has-images')) {
                handleImageUpload(container);
            }
        }
    });

    // Handle image removal
    document.addEventListener('click', function(e) {
        if (e.target.classList.contains('remove-image')) {
            e.preventDefault();
            e.stopPropagation();
            removeImage(e.target);
        }
    });
}

function handleImageUpload(container) {
    const input = document.createElement('input');
    input.type = 'file';
    input.multiple = true;
    input.accept = 'image/*';
    
    input.onchange = function(e) {
        const files = Array.from(e.target.files);
        handleMultipleImageUpload(container, files);
    };
    
    input.click();
}

function handleMultipleImageUpload(container, files) {
    const validFiles = files.filter(file => validateImageFile(file));
    
    if (validFiles.length === 0) {
        showMessage('Please select valid image files (JPG, PNG, GIF, WebP)', 'error');
        return;
    }
    
    // Convert files to base64 and display
    validFiles.forEach(file => {
        convertFileToBase64(file).then(base64Data => {
            addImageToContainer(container, base64Data, file.name);
        });
    });
}

function validateImageFile(file) {
    const validTypes = ['image/jpeg', 'image/jpg', 'image/png', 'image/gif', 'image/webp'];
    const maxSize = 5 * 1024 * 1024; // 5MB
    
    if (!validTypes.includes(file.type)) {
        showMessage(`Invalid file type: ${file.name}. Please use JPG, PNG, GIF, or WebP.`, 'error');
        return false;
    }
    
    if (file.size > maxSize) {
        showMessage(`File too large: ${file.name}. Maximum size is 5MB.`, 'error');
        return false;
    }
    
    return true;
}

function addImageToContainer(container, base64Data, fileName) {
    // Create image grid if it doesn't exist
    let imageGrid = container.querySelector('.tradesuite-uploaded-images');
    if (!imageGrid) {
        imageGrid = document.createElement('div');
        imageGrid.className = 'tradesuite-uploaded-images';
        container.innerHTML = '';
        container.appendChild(imageGrid);
        container.classList.add('has-images');
    }
    
    // Create image item
    const imageItem = document.createElement('div');
    imageItem.className = 'tradesuite-image-item';
    
    const img = document.createElement('img');
    img.src = base64Data;
    img.alt = fileName;
    
    const removeBtn = document.createElement('button');
    removeBtn.className = 'remove-image';
    removeBtn.innerHTML = '×';
    removeBtn.title = 'Remove image';
    
    imageItem.appendChild(img);
    imageItem.appendChild(removeBtn);
    
    // Add to grid
    imageGrid.appendChild(imageItem);
    
    // Update grid layout based on number of images
    updateImageGridLayout(imageGrid);
    
    // Store image data
    if (!container.imageData) {
        container.imageData = [];
    }
    container.imageData.push({
        fileData: base64Data,
        fileName: fileName
    });
}

function updateImageGridLayout(imageGrid) {
    const imageCount = imageGrid.children.length;
    
    if (imageCount > 4) {
        imageGrid.classList.add('has-many');
        // Add overlay for additional images
        if (imageCount > 9) {
            const overlay = imageGrid.querySelector('.tradesuite-image-overlay');
            if (!overlay) {
                const newOverlay = document.createElement('div');
                newOverlay.className = 'tradesuite-image-overlay';
                newOverlay.textContent = `+${imageCount - 9}`;
                imageGrid.appendChild(newOverlay);
            } else {
                overlay.textContent = `+${imageCount - 9}`;
            }
        }
    } else {
        imageGrid.classList.remove('has-many');
        const overlay = imageGrid.querySelector('.tradesuite-image-overlay');
        if (overlay) {
            overlay.remove();
        }
    }
}

function removeImage(removeBtn) {
    const imageItem = removeBtn.closest('.tradesuite-image-item');
    const imageGrid = imageItem.closest('.tradesuite-uploaded-images');
    const container = imageGrid.closest('.tradesuite-image-upload-container');
    
    // Remove from DOM
    imageItem.remove();
    
    // Update container state
    if (imageGrid.children.length === 0) {
        container.classList.remove('has-images');
        container.innerHTML = `
            <div class="tradesuite-image-upload-icon">
                <i class="fa fa-camera"></i>
            </div>
            <div class="tradesuite-image-upload-text">Click to upload images</div>
            <div class="tradesuite-image-upload-hint">Supports JPG, PNG, GIF, WebP</div>
        `;
        container.imageData = [];
    } else {
        updateImageGridLayout(imageGrid);
        
        // Remove from stored data
        const img = imageItem.querySelector('img');
        const index = container.imageData.findIndex(data => data.fileData === img.src);
        if (index > -1) {
            container.imageData.splice(index, 1);
        }
    }
}

function setupDynamicTable() {
    const addButton = document.getElementById('add-product-row');
    const tbody = document.getElementById('product-tbody');
    const template = document.getElementById('product-row-template');
    
    if (!addButton || !tbody || !template) return;
    
    addButton.addEventListener('click', function() {
        const newRow = template.content.cloneNode(true);
        const row = newRow.querySelector('.tradesuite-product-row');
        
        // Set unique names for form fields
        const rowIndex = tbody.children.length;
        row.querySelectorAll('input, select, textarea').forEach(field => {
            if (field.name) {
                field.name = field.name.replace(/\[\]/, `[${rowIndex}]`);
            }
        });
        
        tbody.appendChild(newRow);
        
        // Setup image upload for new row
        const imageContainer = row.querySelector('.tradesuite-image-upload-container');
        if (imageContainer) {
            imageContainer.addEventListener('click', function() {
                if (!this.classList.contains('has-images')) {
                    handleImageUpload(this);
                }
            });
        }
        
        // Setup remove button
        const removeBtn = row.querySelector('.remove-row');
        removeBtn.addEventListener('click', function() {
            row.remove();
            updateRowIndices();
        });
    });
}

function updateRowIndices() {
    const tbody = document.getElementById('product-tbody');
    const rows = tbody.querySelectorAll('.tradesuite-product-row');
    
    rows.forEach((row, index) => {
        row.querySelectorAll('input, select, textarea').forEach(field => {
            if (field.name) {
                const baseName = field.name.replace(/\[\d+\]/, '');
                field.name = `${baseName}[${index}]`;
            }
        });
    });
}

function setupFormHandlers() {
    const form = document.querySelector('.form');
    if (!form) return;
    
    form.addEventListener('submit', handleFormSubmit);
}

function handleFormSubmit(e) {
    e.preventDefault();
    
    const form = e.target; // Get the form from the event target
    
    if (!validateForm()) {
        return;
    }
    
    showLoading();
    
    const formData = collectFormData();
    
    // Submit form
    fetch(form.action, {
        method: 'POST',
        body: formData,
        headers: {
            'X-Requested-With': 'XMLHttpRequest'
        }
    })
    .then(response => response.text())
    .then(html => {
        // Replace current page content with response
        document.documentElement.innerHTML = html;
    })
    .catch(error => {
        console.error('Submission error:', error);
        showMessage('An error occurred while submitting the form. Please try again.', 'error');
        hideLoading();
    });
}

function validateForm() {
    let isValid = true;
    const requiredFields = document.querySelectorAll('[required]');
    
    requiredFields.forEach(field => {
        if (!field.value.trim()) {
            field.classList.add('is-invalid');
            isValid = false;
        } else {
            field.classList.remove('is-invalid');
        }
    });
    
    // Check if at least one product row exists
    const productRows = document.querySelectorAll('.tradesuite-product-row');
    if (productRows.length === 0) {
        showMessage('Please add at least one product row.', 'error');
        isValid = false;
    }
    
    return isValid;
}

function collectFormData() {
    const formData = new FormData();
    
    // Collect basic form fields (non-product fields)
    const form = document.querySelector('.form');
    const basicFields = form.querySelectorAll('input, select, textarea');
    
    basicFields.forEach(field => {
        if (field.name && field.value && !field.name.includes('product_') && !field.name.includes('quantities') && !field.name.includes('uom_ids') && !field.name.includes('target_prices')) {
            formData.append(field.name, field.value);
        }
    });
    
    // Collect product data from all product rows
    const productRows = document.querySelectorAll('.tradesuite-product-row');
    console.log('Found product rows:', productRows.length);
    
    productRows.forEach((row, rowIndex) => {
        // Get product fields from this row
        const productName = row.querySelector('.product-name');
        const productSpecs = row.querySelector('.product-specs');
        const productQty = row.querySelector('.product-qty');
        const productUom = row.querySelector('.product-uom');
        const productPrice = row.querySelector('.product-price');
        
        console.log(`Row ${rowIndex}:`, {
            name: productName ? productName.value : 'null',
            specs: productSpecs ? productSpecs.value : 'null',
            qty: productQty ? productQty.value : 'null',
            uom: productUom ? productUom.value : 'null',
            price: productPrice ? productPrice.value : 'null'
        });
        
        if (productName && productName.value.trim()) {
            formData.append(`product_names[${rowIndex}]`, productName.value.trim());
            formData.append(`product_specifications[${rowIndex}]`, productSpecs ? productSpecs.value.trim() : '');
            formData.append(`quantities[${rowIndex}]`, productQty ? productQty.value : '1');
            formData.append(`uom_ids[${rowIndex}]`, productUom ? productUom.value : '1');
            formData.append(`target_prices[${rowIndex}]`, productPrice ? productPrice.value : '0');
        }
    });
    
    // Collect image data from all product rows
    const imageData = [];
    
    productRows.forEach((row, rowIndex) => {
        const imageContainer = row.querySelector('.tradesuite-image-upload-container');
        if (imageContainer && imageContainer.imageData && imageContainer.imageData.length > 0) {
            imageData.push({
                rowIndex: rowIndex,
                images: imageContainer.imageData
            });
        }
    });
    
    if (imageData.length > 0) {
        formData.append('image_data', JSON.stringify(imageData));
    }
    
    // Debug: Log all form data
    console.log('Form data entries:');
    for (let [key, value] of formData.entries()) {
        console.log(`${key}: ${value}`);
    }
    
    return formData;
}

function convertFileToBase64(file) {
    return new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(reader.result);
        reader.onerror = reject;
        reader.readAsDataURL(file);
    });
}

function showLoading() {
    const form = document.querySelector('.form');
    form.classList.add('tradesuite-loading');
    
    const submitBtn = form.querySelector('.tradesuite-btn-submit');
    if (submitBtn) {
        submitBtn.disabled = true;
        submitBtn.innerHTML = '<i class="fa fa-spinner fa-spin"></i> Submitting...';
    }
}

function hideLoading() {
    const form = document.querySelector('.form');
    form.classList.remove('tradesuite-loading');
    
    const submitBtn = form.querySelector('.tradesuite-btn-submit');
    if (submitBtn) {
        submitBtn.disabled = false;
        submitBtn.innerHTML = 'Submit Request &amp; Create Quotation';
    }
}

function showMessage(message, type = 'info') {
    // Create message element
    const messageDiv = document.createElement('div');
    messageDiv.className = `tradesuite-alert tradesuite-alert-${type === 'error' ? 'danger' : type}`;
    messageDiv.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        z-index: 9999;
        min-width: 300px;
        max-width: 400px;
    `;
    messageDiv.innerHTML = `
        <button type="button" class="close" data-dismiss="alert" aria-label="Close">
            <span aria-hidden="true">&times;</span>
        </button>
        ${message}
    `;
    
    // Add to page
    document.body.appendChild(messageDiv);
    
    // Auto-remove after 5 seconds
    setTimeout(() => {
        if (messageDiv.parentNode) {
            messageDiv.remove();
        }
    }, 5000);
    
    // Handle close button
    const closeBtn = messageDiv.querySelector('.close');
    if (closeBtn) {
        closeBtn.addEventListener('click', () => {
            messageDiv.remove();
        });
    }
} 