'use strict';
document.addEventListener('DOMContentLoaded', () => {
    const $ = id => document.getElementById(id);
    const chat = $('chatWindow');
    const suggestions = document.querySelector('.suggestions-container');
    let localDemo = false;
    let sessionId = null;
    let selected = null;
    let sessions = [];
    let busy = false;
    let authEpoch = 0;
    let loadVersion = 0;
    // Remove legacy sensitive browser persistence. Current history is owner-checked by the server.
    localStorage.removeItem('chatSessions');
    localStorage.removeItem('lastActiveSessionId');

    async function api(path, options = {}) {
        const epoch = authEpoch;
        const headers = { 'X-Requested-With': 'legal-ui', ...options.headers };
        if (options.body && !(options.body instanceof FormData)) headers['Content-Type'] = 'application/json';
        const response = await fetch(path, { ...options, headers, credentials: 'same-origin', signal: AbortSignal.timeout(115000) });
        if (epoch !== authEpoch) throw new Error('stale_request');
        if (response.status === 401) $('loginPanel').hidden = false;
        const result = await response.json();
        if (epoch !== authEpoch) throw new Error('stale_request');
        if (!response.ok) throw new Error(result.detail || 'request_failed');
        return result;
    }

    function message(text, sender = 'ai') {
        const item = document.createElement('div');
        item.className = `message ${sender}-message`;
        const avatar = document.createElement('div');
        avatar.className = 'avatar';
        avatar.textContent = sender === 'user' ? '您' : '⚖';
        const content = document.createElement('div');
        content.className = 'message-content';
        content.textContent = text;
        item.append(avatar, content);
        chat.append(item);
        chat.scrollTop = chat.scrollHeight;
        return content;
    }

    function renderSessions(filter = '') {
        $('historyList').replaceChildren();
        for (const [i, s] of sessions.entries()) {
            const title = `對話 ${sessions.length - i}`;
            if (!title.includes(filter)) continue;
            const row = document.createElement('div');
            row.className = 'history-item' + (s.id === sessionId ? ' active' : '');
            const open = document.createElement('button');
            open.textContent = title;
            open.addEventListener('click', () => load(s.id).catch(showError));
            const remove = document.createElement('button');
            remove.textContent = '刪除';
            remove.addEventListener('click', async () => {
                if (busy || !confirm('刪除伺服器上的這段對話？')) return;
                try {
                    await api(`/api/sessions/${s.id}`, { method: 'DELETE' });
                    if (sessionId === s.id) sessionId = null;
                    await refresh();
                    if (!sessionId) await newChat();
                } catch (e) { showError(e); }
            });
            row.append(open, remove);
            $('historyList').append(row);
        }
    }

    async function refresh() {
        sessions = (await api('/api/sessions')).sessions;
        renderSessions();
    }

    async function load(id) {
        if (busy) return;
        const version = ++loadVersion;
        // Close on selection, not after a delayed response that could undo a later menu action.
        $('chatSidebar').classList.remove('open');
        const data = await api(`/api/sessions/${id}`);
        if (version !== loadVersion) return;
        sessionId = id;
        chat.replaceChildren();
        for (const m of data.messages) message(m.content, m.role === 'user' ? 'user' : 'ai');
        if (!data.messages.length) {
            message('請描述法律問題。系統依已覆核的法條檢索，並核對引用原文、來源版本與施行日期；可回答範圍以目前載入的資料為準。');
            chat.append(suggestions);
        }
        renderSessions();
    }

    async function newChat() {
        if (busy) return;
        const data = await api('/api/sessions', { method: 'POST' });
        await refresh();
        await load(data.sessionId);
    }

    const errors = {
        authentication_required: '請先登入。', invalid_credentials: '帳號或密碼錯誤。',
        file_rejected_or_ocr_unavailable: '文件安全檢查未通過，或本地 OCR 無法辨識。僅支援 5 MB 內 PDF、PNG、JPEG。',
        rate_limit: '請求過於頻繁，請稍後再試。', service_unavailable: '後端服務尚未就緒，請檢查本地服務與法規資料。',
        ocr_capacity: '目前正在處理另一份文件，請稍後再試。',
        session_not_found: '對話不存在或已過保存期限。', request_timeout: '處理逾時，請稍後重試。',
        context_too_large: '問題、文件與法條合計超出模型處理上限，請改用較短的去識別文件或問題。'
    };
    function showError(e) {
        if (e.message === 'stale_request') return;
        if (e.message === 'authentication_required') {
            sessionId = null;
            $('loginPanel').hidden = false;
            $('securityStatus').textContent = localDemo ? '請先進入本機展示，再送出問題；輸入內容已保留。' : '請先登入，再送出問題；輸入內容已保留。';
            (localDemo && $('loginForm').hidden ? $('demoLoginBtn') : $('username')).focus();
            return;
        }
        $('securityStatus').textContent = errors[e.message] || '請求失敗，請檢查登入、格式與服務狀態。';
    }

    async function send() {
        if (busy || (!$('userInput').value.trim() && !selected)) return;
        if (!sessionId) { showError(new Error('authentication_required')); return; }
        const epoch = authEpoch;
        busy = true;
        $('sendBtn').disabled = true;
        $('securityStatus').textContent = '檢查輸入、文件與檢索證據中…';
        const text = $('userInput').value.trim();
        // Raw input is transient, not persisted as browser history.
        const localMessage = message('正在處理輸入…', 'user');
        const form = new FormData();
        form.append('message', text);
        form.append('sessionId', sessionId);
        if (selected) form.append('file', selected);
        $('userInput').value = '';
        try {
            const data = await api('/api/chat', { method: 'POST', body: form });
            localMessage.textContent = '已送出問題；對話歷史僅保留伺服器遮蔽後內容。';
            const content = message(data.answer);
            for (const c of data.citations || []) {
                const p = document.createElement('p');
                const a = document.createElement('a');
                // Links are supplied by verifier, still enforce a second frontend allowlist.
                const url = new URL(c.sourceUrl);
                if (url.protocol !== 'https:' || url.hostname !== 'law.moj.gov.tw') continue;
                a.href = url.href;
                a.target = '_blank';
                a.rel = 'noopener noreferrer';
                a.textContent = `${c.lawName}第${c.articleNumber}條（${c.verified ? '引用已比對' : '未驗證'}）`;
                const quote = document.createElement('blockquote');
                quote.textContent = c.quote;
                p.append(a, quote);
                content.append(p);
            }
            const s = data.security || {};
            $('securityStatus').textContent = `狀態：${data.verificationStatus}；輸入遮蔽 ${s.inputRedactions || 0}；文件：${s.fileStatus || '未處理'}；資料擷取：${s.dataUpdatedAt || '無'}。 ${(data.warnings || []).join(' ')}`;
            selected = null;
            $('filePreviewArea').replaceChildren();
        } catch (e) {
            if (epoch === authEpoch) {
                localMessage.textContent = '問題未完成處理。';
                if (e.message === 'authentication_required') $('userInput').value = text;
                showError(e);
            }
        }
        finally { if (epoch === authEpoch) { busy = false; $('sendBtn').disabled = false; } }
    }

    async function authenticated(data) {
        $('password').value = '';
        $('adminBtn').hidden = data.role !== 'admin';
        $('securityStatus').textContent = localDemo && data.role === 'user' ? '已進入本機展示，可送出問題。' : '已登入，可送出問題。';
        sessionId = null;
        await refresh();
        if (sessions.length) await load(sessions[0].id); else await newChat();
        // Entry completes only once a usable conversation exists; early clicks must not race setup.
        $('loginPanel').hidden = true;
    }
    $('loginForm').addEventListener('submit', async e => {
        e.preventDefault();
        authEpoch++;
        try {
            const data = await api('/api/login', { method: 'POST', body: JSON.stringify({ username: $('username').value, password: $('password').value }) });
            await authenticated(data);
        } catch (error) { showError(error); }
    });
    $('demoLoginBtn').addEventListener('click', async () => {
        authEpoch++;
        $('demoLoginBtn').disabled = true;
        try { await authenticated(await api('/api/demo-login', { method: 'POST' })); }
        catch (error) { showError(error); }
        finally { $('demoLoginBtn').disabled = false; }
    });
    $('accountLoginBtn').addEventListener('click', () => {
        $('loginForm').hidden = !$('loginForm').hidden;
        if (!$('loginForm').hidden) $('username').focus();
    });
    $('logoutBtn').addEventListener('click', async () => {
        authEpoch++;
        busy = false;
        $('sendBtn').disabled = false;
        try { await api('/api/logout', { method: 'POST' }); } catch (e) { showError(e); }
        sessionId = null;
        sessions = [];
        chat.replaceChildren();
        renderSessions();
        $('adminPanel').hidden = true;
        $('adminPanel').replaceChildren();
        selected = null;
        $('filePreviewArea').replaceChildren();
        $('adminBtn').hidden = true;
        $('loginPanel').hidden = false;
    });
    $('adminBtn').addEventListener('click', async () => {
        try {
            const data = await api('/api/admin/security');
            $('adminPanel').hidden = !$('adminPanel').hidden;
            $('adminPanel').replaceChildren();
            const title = document.createElement('h2');
            title.textContent = `安全事件（保留 7 天）：${data.total} 筆`;
            $('adminPanel').append(title);
            const labels = { prompt_injection: '注入攔截', pii_redaction: '個資遮蔽', file_block: '文件攔截',
                rate_limit: '限流', citation_failure: '引用檢查失敗', access_denied: '授權拒絕',
                request_complete: '完成請求', law_update: '法規切換', law_rollback: '法規回滾', login_failure: '登入失敗' };
            const counts = document.createElement('div');
            counts.className = 'security-counts';
            for (const [kind, count] of Object.entries(data.counts)) {
                const item = document.createElement('span');
                item.textContent = `${labels[kind] || kind}：${count}`;
                counts.append(item);
            }
            $('adminPanel').append(counts);
            const updates = document.createElement('p');
            updates.textContent = `已驗證建立的法規版本：${data.versions.length}（實際服務目標以 Qdrant alias 為準）`;
            $('adminPanel').append(updates);
            const table = document.createElement('table');
            const head = document.createElement('tr');
            for (const label of ['時間', '事件', '風險／動作', '規則', '匿名請求 ID']) {
                const th = document.createElement('th'); th.textContent = label; head.append(th);
            }
            table.append(head);
            for (const event of data.events.slice(0, 30)) {
                const row = document.createElement('tr');
                for (const value of [new Date(event.timestamp * 1000).toLocaleString(), labels[event.type] || event.type,
                    `${event.risk} / ${event.action}`, event.rule, event.request.slice(0, 12)]) {
                    const td = document.createElement('td'); td.textContent = value; row.append(td);
                }
                table.append(row);
            }
            $('adminPanel').append(table);
        } catch (e) { showError(e); }
    });
    $('newChatBtn').addEventListener('click', () => newChat().catch(showError));
    $('historySearchInput').addEventListener('input', e => renderSessions(e.target.value));
    $('toggleSidebarBtn').addEventListener('click', () => $('chatSidebar').classList.toggle('open'));
    $('attachBtn').addEventListener('click', () => $('fileInput').click());
    $('fileInput').addEventListener('change', e => {
        selected = e.target.files[0] || null;
        $('filePreviewArea').textContent = selected ? `${selected.name}（待伺服器檢查；點此移除）` : '';
        e.target.value = '';
    });
    $('filePreviewArea').addEventListener('click', () => { selected = null; $('filePreviewArea').replaceChildren(); });
    $('sendBtn').addEventListener('click', send);
    $('userInput').addEventListener('keydown', e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send(); } });
    document.querySelectorAll('.suggestion-chip').forEach(button => button.addEventListener('click', () => { $('userInput').value = button.dataset.question || button.textContent; send(); }));
    $('closeDisclaimerBtn').addEventListener('click', () => $('disclaimerBanner').classList.add('hidden'));
    $('panicBtn').addEventListener('click', () => {
        // Immediate departure clears the view; server deletion is explicit and awaits acknowledgement elsewhere.
        chat.replaceChildren();
        window.location.replace('https://www.google.com');
    });
    $('deleteAllBtn').addEventListener('click', async () => {
        if (busy || !confirm('刪除本帳號的所有伺服器對話？')) return;
        try { await api('/api/sessions', { method: 'DELETE' }); sessionId = null; await refresh(); await newChat(); }
        catch (e) { showError(e); }
    });
    api('/api/config').then(config => {
        localDemo = config.localDemo;
        $('demoLoginBtn').hidden = !localDemo;
        $('accountLoginBtn').hidden = !localDemo;
        $('loginForm').hidden = localDemo;
        if (localDemo) $('loginHint').textContent = '單人本機展示：按下方按鈕開始問答，不需輸入帳密。';
    }).catch(showError);
    api('/api/me').then(authenticated).catch(error => { if (error.message !== 'stale_request') $('loginPanel').hidden = false; });
});
