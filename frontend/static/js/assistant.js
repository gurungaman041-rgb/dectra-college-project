/**
 * DECTRA AI — Responsive Floating Assistant Client
 * Uses safe DOM rendering (textContent) — zero unsafe innerHTML injection.
 * Never exposes API keys; communicates exclusively with authenticated Flask endpoints.
 */
(function () {
    'use strict';

    const root = document.getElementById('dectraAiWidget');
    if (!root) return;

    const csrfToken = root.dataset.csrf || '';
    const pageEndpoint = root.dataset.endpoint || '';
    const pagePath = window.location.pathname || '';

    const fab = document.getElementById('dectraAiFab');
    const panel = document.getElementById('dectraAiPanel');
    const closeBtn = document.getElementById('dectraAiClose');
    const newBtn = document.getElementById('dectraAiNew');
    const clearBtn = document.getElementById('dectraAiClear');
    const convSelect = document.getElementById('dectraAiConvSelect');
    const statusDot = document.getElementById('dectraStatusDot');
    const statusText = document.getElementById('dectraStatusText');
    const banner = document.getElementById('dectraAiBanner');
    const messagesEl = document.getElementById('dectraAiMessages');
    const suggestionsEl = document.getElementById('dectraAiSuggestions');
    const inputEl = document.getElementById('dectraAiInput');
    const sendBtn = document.getElementById('dectraAiSend');

    let activeConversationId = null;
    let persistenceEnabled = true;
    let sessionHistory = [];
    let lastFailedMessage = null;
    let currentPageName = 'this page';
    let initialized = false;
    let isSending = false;

    function headers() {
        return {
            'Content-Type': 'application/json',
            'X-CSRFToken': csrfToken,
        };
    }

    function formatTime(iso) {
        try {
            const d = iso ? new Date(iso) : new Date();
            return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
        } catch (e) {
            return '';
        }
    }

    function showBanner(text, isError) {
        banner.textContent = text;
        banner.className = 'dectra-ai-banner show' + (isError ? ' error' : '');
    }

    function hideBanner() {
        banner.className = 'dectra-ai-banner';
        banner.textContent = '';
    }

    function scrollToBottom() {
        messagesEl.scrollTop = messagesEl.scrollHeight;
    }

    function addTypingIndicator() {
        removeTypingIndicator();
        const el = document.createElement('div');
        el.id = 'dectraTypingRow';
        el.className = 'dectra-typing show';
        el.textContent = 'DECTRA AI is thinking...';
        messagesEl.appendChild(el);
        scrollToBottom();
    }

    function removeTypingIndicator() {
        const el = document.getElementById('dectraTypingRow');
        if (el) el.remove();
    }

    function appendMessage(role, content, metaLabel, timestampIso, isError, retryPayload) {
        const bubble = document.createElement('div');
        bubble.className = 'dectra-msg ' + (isError ? 'error' : role);

        const textNode = document.createElement('div');
        textNode.textContent = content;
        bubble.appendChild(textNode);

        if (isError && retryPayload) {
            const retryBtn = document.createElement('button');
            retryBtn.type = 'button';
            retryBtn.className = 'dectra-retry-btn';
            retryBtn.textContent = 'Retry';
            retryBtn.addEventListener('click', () => {
                if (isSending) return;
                retryBtn.disabled = true;
                retryBtn.textContent = 'Retrying...';
                sendMessage(retryPayload, true, bubble);
            });
            bubble.appendChild(retryBtn);
        }

        const meta = document.createElement('div');
        meta.className = 'dectra-msg-meta';
        const left = document.createElement('span');
        left.textContent = metaLabel || (role === 'user' ? 'You' : 'DECTRA AI');
        const right = document.createElement('span');
        right.textContent = formatTime(timestampIso);
        meta.appendChild(left);
        meta.appendChild(right);
        bubble.appendChild(meta);

        messagesEl.appendChild(bubble);
        scrollToBottom();
    }

    function renderWelcome(pageName) {
        messagesEl.innerHTML = '';
        appendMessage(
            'assistant',
            'Hello! I am DECTRA AI. I can guide you through ' + (pageName || 'this dashboard') +
            ', explain how each detection module works, or help interpret your scan results.',
            'DECTRA AI'
        );
    }

    function renderSuggestions(list) {
        suggestionsEl.innerHTML = '';
        (list || []).slice(0, 4).forEach((q) => {
            const chip = document.createElement('button');
            chip.type = 'button';
            chip.className = 'dectra-chip';
            chip.textContent = q;
            chip.addEventListener('click', () => {
                if (isSending) return;
                sendMessage(q, false);
            });
            suggestionsEl.appendChild(chip);
        });
    }

    async function loadStatus() {
        try {
            const qs = new URLSearchParams({ page_endpoint: pageEndpoint, page_path: pagePath });
            const resp = await fetch('/assistant/api/status?' + qs.toString(), { credentials: 'same-origin' });
            const data = await resp.json();
            if (!resp.ok || !data.success) throw new Error(data.error || 'Status unavailable');

            persistenceEnabled = Boolean(data.persistence_enabled);
            if (data.configured) {
                statusDot.className = 'dectra-status-dot online';
                statusText.textContent = data.provider.toUpperCase() + ' · ' + data.model;
                hideBanner();
            } else {
                statusDot.className = 'dectra-status-dot setup';
                statusText.textContent = 'Setup required';
                showBanner(
                    'API key missing for ' + data.provider_label + '. Set ' + data.env_var_hint +
                    ' in .env or the server environment and restart Flask. (No fake responses are used.)',
                    false
                );
            }

            currentPageName = (data.page && data.page.name) ? data.page.name : 'the dashboard';
            renderSuggestions(data.page ? data.page.suggestions : []);
            if (messagesEl.children.length === 0) {
                renderWelcome(currentPageName);
            }
        } catch (err) {
            statusDot.className = 'dectra-status-dot error';
            statusText.textContent = 'Connection error';
            showBanner('Could not reach DECTRA AI status endpoint. Please refresh or check server status.', true);
        }
    }

    async function loadConversations() {
        if (!persistenceEnabled) {
            convSelect.innerHTML = '';
            const opt = document.createElement('option');
            opt.value = '';
            opt.textContent = 'Session-only chat';
            convSelect.appendChild(opt);
            return;
        }
        try {
            const resp = await fetch('/assistant/api/conversations', { credentials: 'same-origin' });
            const data = await resp.json();
            if (!resp.ok || !data.success) return;

            convSelect.innerHTML = '';
            const newOpt = document.createElement('option');
            newOpt.value = '';
            newOpt.textContent = 'New conversation';
            convSelect.appendChild(newOpt);

            (data.conversations || []).forEach((c) => {
                const opt = document.createElement('option');
                opt.value = c.conversation_id;
                opt.textContent = c.title || c.conversation_id;
                if (c.conversation_id === activeConversationId) opt.selected = true;
                convSelect.appendChild(opt);
            });
        } catch (e) {
            // Non-fatal
        }
    }

    async function openConversation(convId) {
        lastFailedMessage = null;
        if (!convId) {
            activeConversationId = null;
            sessionHistory = [];
            renderWelcome(currentPageName);
            return;
        }
        try {
            const resp = await fetch('/assistant/api/conversations/' + encodeURIComponent(convId), { credentials: 'same-origin' });
            const data = await resp.json();
            if (!resp.ok || !data.success) {
                showBanner(data.error || 'Unable to load conversation.', true);
                return;
            }
            activeConversationId = data.conversation_id;
            sessionHistory = (data.messages || [])
                .filter((m) => m.status !== 'error')
                .map((m) => ({ role: m.role, content: m.content }))
                .slice(-16);
            messagesEl.innerHTML = '';
            if (!data.messages || data.messages.length === 0) {
                renderWelcome(currentPageName);
            } else {
                data.messages.forEach((m) => {
                    appendMessage(m.role, m.content, m.role === 'user' ? 'You' : ('DECTRA AI' + (m.model ? ' · ' + m.model : '')), m.created_at, m.status === 'error');
                });
            }
        } catch (e) {
            showBanner('Network error while loading conversation.', true);
        }
    }

    async function sendMessage(rawText, isRetry, errorBubbleEl) {
        const text = (rawText || '').trim();
        if (!text || isSending) return;

        isSending = true;
        sendBtn.disabled = true;
        if (!isRetry) {
            inputEl.value = '';
            inputEl.style.height = 'auto';
            appendMessage('user', text, 'You');
        }
        addTypingIndicator();

        try {
            const payload = {
                message: text,
                conversation_id: activeConversationId,
                page_endpoint: pageEndpoint,
                page_path: pagePath,
                history: persistenceEnabled ? undefined : sessionHistory,
            };
            const resp = await fetch('/assistant/api/chat', {
                method: 'POST',
                credentials: 'same-origin',
                headers: headers(),
                body: JSON.stringify(payload),
            });
            removeTypingIndicator();

            let data = {};
            try { data = await resp.json(); } catch (e) { data = {}; }

            if (!resp.ok || !data.success) {
                if (errorBubbleEl && errorBubbleEl.parentNode) {
                    errorBubbleEl.remove();
                }
                const errMsg = data.error || ('Request failed (HTTP ' + resp.status + ').');
                lastFailedMessage = text;
                appendMessage('assistant', errMsg, 'DECTRA AI · Error', null, true, text);
                if (data.code === 'api_key_missing') {
                    statusDot.className = 'dectra-status-dot setup';
                    statusText.textContent = 'Setup required';
                    showBanner(errMsg, false);
                } else if (data.code === 'invalid_api_key' || data.code === 'auth_error') {
                    statusDot.className = 'dectra-status-dot error';
                    statusText.textContent = 'Invalid API key';
                    showBanner(errMsg, true);
                } else if (data.code === 'quota_exceeded') {
                    statusDot.className = 'dectra-status-dot error';
                    statusText.textContent = 'Quota exceeded';
                } else if (data.code === 'model_unavailable') {
                    statusDot.className = 'dectra-status-dot error';
                    statusText.textContent = 'Model unavailable';
                }
            } else {
                if (errorBubbleEl && errorBubbleEl.parentNode) {
                    errorBubbleEl.remove();
                }
                activeConversationId = data.conversation_id || activeConversationId;
                lastFailedMessage = null;
                statusDot.className = 'dectra-status-dot online';
                statusText.textContent = (data.provider || '').toUpperCase() + (data.model ? ' · ' + data.model : '');
                hideBanner();

                sessionHistory.push({ role: 'user', content: text });
                sessionHistory.push({ role: 'assistant', content: data.reply });
                if (sessionHistory.length > 16) sessionHistory = sessionHistory.slice(-16);

                appendMessage(
                    'assistant',
                    data.reply,
                    'DECTRA AI · ' + (data.provider || '').toUpperCase(),
                    data.timestamp,
                    false
                );
                loadConversations();
            }
        } catch (err) {
            removeTypingIndicator();
            if (errorBubbleEl && errorBubbleEl.parentNode) {
                errorBubbleEl.remove();
            }
            lastFailedMessage = text;
            appendMessage(
                'assistant',
                'Connection error while contacting DECTRA AI. Please check your network and retry.',
                'DECTRA AI · Offline',
                null,
                true,
                text
            );
        } finally {
            isSending = false;
            sendBtn.disabled = false;
            inputEl.focus();
        }
    }

    function togglePanel(open) {
        const shouldOpen = open !== undefined ? open : !panel.classList.contains('open');
        panel.classList.toggle('open', shouldOpen);
        if (shouldOpen && !initialized) {
            initialized = true;
            loadStatus().then(loadConversations);
        }
        if (shouldOpen) inputEl.focus();
    }

    fab.addEventListener('click', () => togglePanel());
    closeBtn.addEventListener('click', () => togglePanel(false));

    newBtn.addEventListener('click', () => {
        activeConversationId = null;
        sessionHistory = [];
        lastFailedMessage = null;
        convSelect.value = '';
        renderWelcome(currentPageName);
    });

    clearBtn.addEventListener('click', async () => {
        if (!confirm('Clear all messages in the current conversation?')) return;
        if (persistenceEnabled && activeConversationId) {
            try {
                const resp = await fetch('/assistant/api/conversations/' + encodeURIComponent(activeConversationId) + '/clear', {
                    method: 'DELETE',
                    credentials: 'same-origin',
                    headers: headers(),
                });
                if (!resp.ok) {
                    showBanner('Could not clear conversation on server.', true);
                    return;
                }
                loadConversations();
            } catch (e) {
                showBanner('Network error while clearing conversation.', true);
                return;
            }
        }
        sessionHistory = [];
        lastFailedMessage = null;
        renderWelcome(currentPageName);
    });

    convSelect.addEventListener('change', (e) => {
        openConversation(e.target.value);
    });

    sendBtn.addEventListener('click', () => sendMessage(inputEl.value, false));

    inputEl.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage(inputEl.value, false);
        }
    });

    inputEl.addEventListener('input', () => {
        inputEl.style.height = 'auto';
        inputEl.style.height = Math.min(inputEl.scrollHeight, 110) + 'px';
    });
})();
