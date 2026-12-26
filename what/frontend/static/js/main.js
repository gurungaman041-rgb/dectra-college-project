/**
 * VARSA Shield AI — Core UI JavaScript Utilities
 */

document.addEventListener('DOMContentLoaded', () => {
    // 1. Mobile Sidebar Toggle
    const mobileBtn = document.getElementById('mobileToggleBtn');
    const sidebar = document.querySelector('.app-sidebar');

    if (mobileBtn && sidebar) {
        mobileBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            sidebar.classList.toggle('show');
        });

        document.addEventListener('click', (e) => {
            if (!sidebar.contains(e.target) && !mobileBtn.contains(e.target)) {
                sidebar.classList.remove('show');
            }
        });
    }

    // 2. Auto-dismiss flash alerts after 6 seconds
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(alert => {
        setTimeout(() => {
            alert.style.opacity = '0';
            alert.style.transition = 'opacity 0.5s ease';
            setTimeout(() => alert.remove(), 500);
        }, 6000);
    });

    // 3. Password Toggle Visibility
    const togglePwBtns = document.querySelectorAll('.toggle-password-btn');
    togglePwBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            const input = btn.closest('.password-wrapper')?.querySelector('input');
            if (input) {
                if (input.type === 'password') {
                    input.type = 'text';
                    btn.textContent = 'Hide';
                } else {
                    input.type = 'password';
                    btn.textContent = 'Show';
                }
            }
        });
    });

    // 4. Live Text Editor Word & Char Counter
    const textEditor = document.getElementById('pasted_text_editor');
    const wordCounter = document.getElementById('word_count_display');
    const charCounter = document.getElementById('char_count_display');

    if (textEditor && wordCounter && charCounter) {
        const updateCounters = () => {
            const val = textEditor.value.trim();
            const words = val.length ? val.split(/\s+/).length : 0;
            const chars = textEditor.value.length;
            wordCounter.textContent = words.toLocaleString();
            charCounter.textContent = chars.toLocaleString();
        };

        textEditor.addEventListener('input', updateCounters);
        updateCounters();
    }

    // 5. Clear Text Button
    const clearBtn = document.getElementById('clear_text_btn');
    if (clearBtn && textEditor) {
        clearBtn.addEventListener('click', () => {
            textEditor.value = '';
            if (wordCounter) wordCounter.textContent = '0';
            if (charCounter) charCounter.textContent = '0';
            textEditor.focus();
        });
    }

    // 6. Image File Drag and Drop & Preview
    const imageInput = document.getElementById('image_upload_input');
    const imagePreview = document.getElementById('image_preview_box');
    const imageInfo = document.getElementById('image_info_display');

    if (imageInput && imagePreview) {
        imageInput.addEventListener('change', function () {
            const file = this.files[0];
            if (file) {
                const reader = new FileReader();
                reader.onload = function (e) {
                    imagePreview.innerHTML = `<img src="${e.target.result}" style="max-height: 240px; max-width: 100%; border-radius: 8px; border: 1px solid var(--border-color); object-fit: contain;">`;
                    if (imageInfo) {
                        imageInfo.innerHTML = `<strong>File:</strong> ${file.name} | <strong>Size:</strong> ${(file.size / 1024).toFixed(1)} KB`;
                    }
                };
                reader.readAsDataURL(file);
            }
        });
    }
});
