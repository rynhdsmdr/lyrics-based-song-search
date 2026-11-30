// LyricFinder: progressive enhancement kecil. Halaman tetap berfungsi tanpa JS.
(function () {
    "use strict";

    var form = document.querySelector("[data-search-form]");
    var input = document.getElementById("q");

    // Tekan "/" di mana saja untuk langsung mengetik di kolom pencarian.
    document.addEventListener("keydown", function (e) {
        if (!input || e.key !== "/" || e.metaKey || e.ctrlKey || e.altKey) return;
        var t = e.target;
        var typing = t instanceof HTMLElement &&
            (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName));
        if (typing) return;
        e.preventDefault();
        input.focus();
        input.select();
    });

    // Esc di kolom kosong melepas fokus.
    if (input) {
        input.addEventListener("keydown", function (e) {
            if (e.key === "Escape" && !input.value) input.blur();
        });
    }

    // Tampilkan status "Mencari…" dan cegah submit ganda.
    if (form) {
        form.addEventListener("submit", function (e) {
            var btn = form.querySelector("button[type=submit]");
            if (!btn) return;
            if (btn.getAttribute("aria-disabled") === "true") {
                e.preventDefault();
                return;
            }
            btn.setAttribute("aria-disabled", "true");
            btn.textContent = "Mencari…";
            form.setAttribute("aria-busy", "true");
        });
    }

    // Kembali lewat tombol back (bfcache): pulihkan tombol.
    window.addEventListener("pageshow", function () {
        if (!form) return;
        var btn = form.querySelector("button[type=submit]");
        if (btn) {
            btn.removeAttribute("aria-disabled");
            btn.textContent = "Cari";
        }
        form.removeAttribute("aria-busy");
    });
})();
