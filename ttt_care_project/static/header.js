document.addEventListener("DOMContentLoaded", () => {
    const mobileMenuBtn = document.getElementById("mobile-menu");
    const navLinks = document.getElementById("nav-links");
    const themeBtn = document.getElementById("theme-btn");

    // 1. Mobile Menu Toggle (Bars to Xmark icon switch & menu slide)
    if (mobileMenuBtn && navLinks) {
        mobileMenuBtn.addEventListener("click", (e) => {
            e.stopPropagation();
            const isOpen = navLinks.classList.toggle("active");
            mobileMenuBtn.setAttribute("aria-expanded", String(isOpen));

            const icon = mobileMenuBtn.querySelector("i");
            if (icon) {
                icon.classList.toggle("fa-bars", !isOpen);
                icon.classList.toggle("fa-xmark", isOpen);
            }
        });
    }

    // 2. International Theme Toggle (Light & Dark Mode with LocalStorage memory)
    if (themeBtn) {
        const savedTheme = localStorage.getItem("theme") || "light";
        document.documentElement.setAttribute("data-theme", savedTheme);

        themeBtn.addEventListener("click", () => {
            const currentTheme = document.documentElement.getAttribute("data-theme");
            const newTheme = currentTheme === "dark" ? "light" : "dark";

            document.documentElement.setAttribute("data-theme", newTheme);
            localStorage.setItem("theme", newTheme);
        });
    }

    // 3. Mobile Mega Menu & Dropdown Accordion Handling
    const dropdownBtns = document.querySelectorAll(".dropdown-btn");
    dropdownBtns.forEach((btn) => {
        btn.addEventListener("click", (e) => {
            if (window.innerWidth <= 991) {
                e.preventDefault();
                e.stopPropagation();
                const parentDropdown = btn.closest(".dropdown");
                if (!parentDropdown) return;

                document.querySelectorAll(".dropdown").forEach((item) => {
                    if (item !== parentDropdown) {
                        item.classList.remove("open");
                    }
                });

                parentDropdown.classList.toggle("open");
            }
        });
    });

    // 4. Close mobile menu when clicking outside
    document.addEventListener("click", (e) => {
        if (window.innerWidth <= 991 && navLinks && mobileMenuBtn) {
            if (!navLinks.contains(e.target) && !mobileMenuBtn.contains(e.target)) {
                navLinks.classList.remove("active");
                mobileMenuBtn.setAttribute("aria-expanded", "false");
                const icon = mobileMenuBtn.querySelector("i");
                if (icon) {
                    icon.classList.remove("fa-xmark");
                    icon.classList.add("fa-bars");
                }
            }
        }
    });

    // 5. Reset mobile-only open states on desktop resize
    window.addEventListener("resize", () => {
        if (window.innerWidth > 991 && navLinks) {
            navLinks.classList.remove("active");
            document.querySelectorAll(".dropdown.open").forEach((item) => {
                item.classList.remove("open");
            });
            if (mobileMenuBtn) {
                mobileMenuBtn.setAttribute("aria-expanded", "false");
                const icon = mobileMenuBtn.querySelector("i");
                if (icon) {
                    icon.classList.remove("fa-xmark");
                    icon.classList.add("fa-bars");
                }
            }
        }
    });
});