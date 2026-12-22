(function () {
    'use strict';

    var PERSIAN_DIGITS = '۰۱۲۳۴۵۶۷۸۹';

    function faNum(value) {
        return String(value).replace(/\d/g, function (d) { return PERSIAN_DIGITS[Number(d)]; });
    }

    function initCurrentLinks() {
        var path = window.location.pathname;
        var menu = document.getElementById('navMenu');
        if (!menu) return;
        var bestLink = null;
        var bestLength = -1;
        menu.querySelectorAll('a').forEach(function (link) {
            var href = link.getAttribute('href');
            if (!href || href.indexOf('/admin') !== 0) return;
            if (path === href || (href.length > '/admin'.length && path.indexOf(href + '/') === 0)) {
                if (href.length > bestLength) {
                    bestLink = link;
                    bestLength = href.length;
                }
            }
        });
        if (bestLink) {
            bestLink.classList.add('is-current');
            bestLink.setAttribute('aria-current', 'page');
        }
    }

    function initStatusPicker() {
        var picker = document.getElementById('statusPicker');
        if (!picker) return;
        var trigger = document.getElementById('statusTrigger');
        var menu = document.getElementById('statusMenu');
        var label = document.getElementById('statusLabel');
        var value = document.getElementById('statusValue');
        var icon = trigger ? trigger.querySelector('.status-picker-icon') : null;
        if (!trigger || !menu || !icon) return;

        function open() {
            menu.hidden = false;
            trigger.setAttribute('aria-expanded', 'true');
        }
        function close() {
            menu.hidden = true;
            trigger.setAttribute('aria-expanded', 'false');
        }
        trigger.addEventListener('click', function (event) {
            event.stopPropagation();
            if (menu.hidden) open(); else close();
        });
        menu.querySelectorAll('.status-picker-option').forEach(function (option) {
            option.addEventListener('click', function () {
                menu.querySelectorAll('.status-picker-option').forEach(function (other) {
                    other.setAttribute('aria-selected', 'false');
                });
                option.setAttribute('aria-selected', 'true');
                if (label) label.textContent = option.dataset.label;
                if (value) value.value = option.dataset.value;
                icon.className = 'status-picker-icon status-icon--' + option.dataset.value;
                icon.innerHTML = '<i class="' + option.dataset.icon + '"></i>';
                close();
                trigger.focus();
            });
        });
        document.addEventListener('click', function (event) {
            if (!picker.contains(event.target)) close();
        });
        document.addEventListener('keydown', function (event) {
            if (event.key === 'Escape' && !menu.hidden) {
                close();
                trigger.focus();
            }
        });
    }

    function initConfirm() {
        document.querySelectorAll('form[data-confirm]').forEach(function (form) {
            form.addEventListener('submit', function (event) {
                if (!window.confirm(form.getAttribute('data-confirm'))) {
                    event.preventDefault();
                }
            });
        });
    }

    function initImageUploads() {
        document.querySelectorAll('[data-image-upload]').forEach(function (box) {
            var input = box.querySelector('[data-image-input]');
            var pick = box.querySelector('[data-image-pick]');
            var nameEl = box.querySelector('[data-image-name]');
            var preview = box.querySelector('[data-image-preview]');
            var note = box.querySelector('[data-image-note]');
            if (!input || !pick) return;
            var maxMb = Number(box.getAttribute('data-max-mb')) || 5;
            var defaultPick = pick.textContent;
            var defaultNote = note ? note.textContent : '';

            function reset() {
                if (nameEl) {
                    nameEl.textContent = 'فایلی انتخاب نشده است';
                    nameEl.classList.remove('has-file');
                }
                pick.textContent = defaultPick;
                if (note) note.textContent = defaultNote;
                if (preview) preview.innerHTML = '<span class="image-upload-hint">پیش‌نمایش</span>';
            }

            pick.addEventListener('click', function () { input.click(); });
            input.addEventListener('change', function () {
                var file = input.files && input.files[0];
                if (!file) {
                    reset();
                    return;
                }
                var mb = file.size / 1048576;
                if (mb > maxMb) {
                    if (note) note.textContent = 'حجم فایل بیشتر از ' + faNum(maxMb) + ' مگابایت است.';
                    input.value = '';
                    reset();
                    return;
                }
                if (nameEl) {
                    nameEl.textContent = file.name;
                    nameEl.classList.add('has-file');
                }
                pick.textContent = 'تغییر عکس';
                if (note) note.textContent = 'حجم فایل: ' + faNum(mb.toFixed(1)) + ' مگابایت';
                if (preview) {
                    var reader = new FileReader();
                    reader.onload = function (event) {
                        preview.innerHTML = '';
                        var img = document.createElement('img');
                        img.src = event.target.result;
                        img.alt = '';
                        preview.appendChild(img);
                    };
                    reader.readAsDataURL(file);
                }
            });
        });
    }

    function initOrdersFilter() {
        var tabs = document.querySelectorAll('[data-status-filter]');
        if (!tabs.length) return;
        var rows = document.querySelectorAll('tr[data-status]');
        var empty = document.getElementById('ordersFilterEmpty');

        function apply(status) {
            var visible = 0;
            rows.forEach(function (row) {
                var show = status === 'all' || row.getAttribute('data-status') === status;
                row.hidden = !show;
                if (show) visible += 1;
            });
            tabs.forEach(function (tab) {
                tab.classList.toggle('is-active', tab.getAttribute('data-status-filter') === status);
                tab.setAttribute('aria-pressed', tab.getAttribute('data-status-filter') === status ? 'true' : 'false');
            });
            if (empty) empty.hidden = visible > 0;
        }

        tabs.forEach(function (tab) {
            tab.addEventListener('click', function () {
                apply(tab.getAttribute('data-status-filter'));
            });
        });
    }

    function initCouponExpiry() {
        var input = document.getElementById('expires_at');
        var note = document.getElementById('expiresNote');
        if (!input || !note) return;

        var DEFAULT_NOTE = note.getAttribute('data-default') || '';
        var FA = PERSIAN_DIGITS;

        function toEnglish(raw) {
            var out = '';
            for (var i = 0; i < raw.length; i++) {
                var ch = raw.charAt(i);
                var idx = FA.indexOf(ch);
                out += idx > -1 ? String(idx) : ch;
            }
            return out;
        }

        function jalaliIsLeap(jy) {
            return [1, 5, 9, 13, 17, 22, 26, 30].indexOf(jy % 33) > -1;
        }

        function parse(raw) {
            var parts = toEnglish(raw).trim().split(/[-/]/);
            if (parts.length !== 3) return null;
            for (var i = 0; i < 3; i++) {
                if (!/^\d+$/.test(parts[i])) return null;
            }
            var jy = Number(parts[0]), jm = Number(parts[1]), jd = Number(parts[2]);
            var lengths = [31, 31, 31, 31, 31, 31, 30, 30, 30, 30, 30, jalaliIsLeap(jy) ? 30 : 29];
            if (jy < 1 || jm < 1 || jm > 12 || jd < 1 || jd > lengths[jm - 1]) return null;
            return [jy, jm, jd];
        }

        function gregorianToJalali(gy, gm, gd) {
            var gDays = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334];
            var jy, shift;
            if (gy > 1600) { jy = 979; shift = gy - 1600; } else { jy = 0; shift = gy - 621; }
            var gy2 = gm > 2 ? shift + 1 : shift;
            var days = 365 * shift + Math.floor((gy2 + 3) / 4) - Math.floor((gy2 + 99) / 100)
                + Math.floor((gy2 + 399) / 400) - 80 + gd + gDays[gm - 1];
            jy += 33 * Math.floor(days / 12053);
            days %= 12053;
            jy += 4 * Math.floor(days / 1461);
            days %= 1461;
            if (days > 365) { jy += Math.floor((days - 1) / 365); days = (days - 1) % 365; }
            if (days < 186) return [jy, 1 + Math.floor(days / 31), 1 + days % 31];
            return [jy, 7 + Math.floor((days - 186) / 30), 1 + (days - 186) % 30];
        }

        function todayJalali() {
            var now = new Date();
            return gregorianToJalali(now.getFullYear(), now.getMonth() + 1, now.getDate());
        }

        function jalaliOrdinal(jy, jm, jd) {
            var lengths = [31, 31, 31, 31, 31, 31, 30, 30, 30, 30, 30, jalaliIsLeap(jy) ? 30 : 29];
            var total = 0;
            for (var y = 1; y < jy; y++) total += jalaliIsLeap(y) ? 366 : 365;
            for (var m = 1; m < jm; m++) total += lengths[m - 1];
            return total + jd;
        }

        function render() {
            var raw = input.value.trim();
            if (!raw) {
                note.textContent = DEFAULT_NOTE;
                note.classList.remove('is-set');
                return;
            }
            var parsed = parse(raw);
            if (!parsed) {
                note.textContent = 'قالب نامعتبر — سال/ماه/روز شمسی، مثل ' + faNum('1405/07/12');
                note.classList.remove('is-set');
                return;
            }
            var today = todayJalali();
            var diff = jalaliOrdinal(parsed[0], parsed[1], parsed[2])
                - jalaliOrdinal(today[0], today[1], today[2]);
            if (diff < 0) {
                note.textContent = 'این تاریخ گذشته است و کد بلافاصله منقضی می‌شود';
                note.classList.remove('is-set');
                return;
            }
            note.textContent = diff === 0
                ? 'کد تا امشب پایان می‌یابد'
                : 'اعتبار کد: ' + faNum(diff) + ' روز دیگر';
            note.classList.add('is-set');
        }

        input.addEventListener('change', render);
        input.addEventListener('input', render);
        render();
    }

    document.addEventListener('DOMContentLoaded', function () {
        initCurrentLinks();
        initStatusPicker();
        initConfirm();
        initImageUploads();
        initOrdersFilter();
        initCouponExpiry();
    });
})();
