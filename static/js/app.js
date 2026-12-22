import { Eggy } from './eggy.js';

const FLASH_DURATION = 5000;
const FLASH_TYPE = { success: 'success', danger: 'error', error: 'error', warning: 'warning', info: 'info' };
const FLASH_TITLE = { success: 'انجام شد', danger: 'خطا', error: 'خطا', warning: 'توجه', info: 'اطلاع' };

function showFlash(el) {
    const category = el.dataset.type || 'info';
    const text = el.querySelector('.alert-text')?.textContent.trim() || el.textContent.trim();
    el.remove();
    if (!text || !window.EggyAvailable) return;
    Eggy({
        type: FLASH_TYPE[category] || 'info',
        title: FLASH_TITLE[category] || FLASH_TITLE.info,
        message: text,
        duration: FLASH_DURATION,
        position: 'bottom-right',
    });
}

function initFlash() {
    document.querySelectorAll('[data-flash]').forEach((el) => {
        if (el.closest('.eggy')) return;
        el.addEventListener('click', (event) => {
            if (event.target.closest('.alert-close')) el.remove();
        });
        showFlash(el);
    });
}

function initNav() {
    const toggle = document.getElementById('navToggle');
    const menu = document.getElementById('navMenu');
    if (!toggle || !menu) return;

    const setOpen = (open) => {
        menu.classList.toggle('active', open);
        toggle.classList.toggle('active', open);
        toggle.setAttribute('aria-expanded', String(open));
    };

    toggle.addEventListener('click', () => setOpen(!menu.classList.contains('active')));
    menu.querySelectorAll('a').forEach((link) => link.addEventListener('click', () => setOpen(false)));
    document.addEventListener('keydown', (event) => {
        if (event.key === 'Escape' && menu.classList.contains('active')) {
            setOpen(false);
            toggle.focus();
        }
    });
    document.addEventListener('click', (event) => {
        if (!menu.classList.contains('active')) return;
        if (!menu.contains(event.target) && !toggle.contains(event.target)) setOpen(false);
    });
}

function initCurrentLinks() {
    if (document.body.classList.contains('admin-body')) return;
    const path = window.location.pathname;
    document.querySelectorAll('#navMenu a').forEach((link) => {
        const href = link.getAttribute('href');
        let current = false;
        if (!href || href === '/') {
            current = path === '/';
        } else if (href.length > 1 && (path === href || path.startsWith(href + '/'))) {
            current = true;
        }
        link.classList.toggle('is-current', current);
        if (current) link.setAttribute('aria-current', 'page');
    });
}

function initUsernameHint() {
    document.querySelectorAll('.username-hint').forEach((hint) => {
        const group = hint.closest('.form-group');
        const input = group ? group.querySelector('input[name="username"]') : null;
        const text = hint.querySelector('.username-hint-text');
        if (!input || !text) return;
        const ignoreId = hint.getAttribute('data-ignore');
        let timer = null;
        let seq = 0;

        const setState = (state, message) => {
            hint.classList.remove('is-available', 'is-taken', 'is-checking');
            if (state) hint.classList.add(state);
            text.textContent = message || '';
        };

        const check = () => {
            const value = input.value.trim();
            if (value.length < 3) {
                setState(null, '');
                return;
            }
            const current = ++seq;
            setState('is-checking', 'در حال بررسی...');
            let url = '/api/username-available?username=' + encodeURIComponent(value);
            if (ignoreId) url += '&ignore_id=' + encodeURIComponent(ignoreId);
            fetch(url, { headers: { 'X-Requested-With': 'XMLHttpRequest' } })
                .then((response) => response.text())
                .then((html) => {
                    if (current !== seq) return;
                    const box = document.createElement('div');
                    box.innerHTML = html;
                    const available = box.firstElementChild?.getAttribute('data-available') === 'True';
                    setState(available ? 'is-available' : 'is-taken',
                        available ? 'این نام کاربری در دسترس است' : 'این نام کاربری در دسترس نیست');
                })
                .catch(() => {
                    if (current === seq) setState(null, '');
                });
        };

        input.addEventListener('input', () => {
            clearTimeout(timer);
            timer = setTimeout(check, 350);
        });
        input.addEventListener('blur', check);
        if (input.value.trim().length >= 3) setTimeout(check, 400);
    });
}

document.addEventListener('DOMContentLoaded', () => {
    window.EggyAvailable = typeof Eggy === 'function';
    initFlash();
    initNav();
    initCurrentLinks();
    initUsernameHint();
});
