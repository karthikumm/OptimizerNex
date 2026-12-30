const progressBar = document.getElementById("scroll-progress-bar");
const rippleLayer = document.getElementById("scroll-ripple-layer");
const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
let progressFrame = 0;
let lastScrollY = window.scrollY;
let lastRippleTime = -Infinity;
let scrollDistanceSinceRipple = 0;
let lastScrollDirection = 0;
let rippleTone = 0;

function updateScrollProgress() {
    if (!progressBar) {
        return;
    }

    const scrollableHeight = document.documentElement.scrollHeight - window.innerHeight;
    const progress = scrollableHeight > 0 ? window.scrollY / scrollableHeight : 0;
    progressBar.style.transform = `scaleX(${Math.min(1, Math.max(0, progress))})`;
    progressFrame = 0;
}

function addScrollRipple() {
    const currentScrollY = window.scrollY;
    const direction = currentScrollY - lastScrollY;
    lastScrollY = currentScrollY;

    if (!rippleLayer || reduceMotion || direction === 0) {
        return;
    }

    const scrollDirection = Math.sign(direction);
    if (scrollDirection !== lastScrollDirection) {
        scrollDistanceSinceRipple = 0;
        lastScrollDirection = scrollDirection;
    }

    scrollDistanceSinceRipple += Math.abs(direction);
    if (scrollDistanceSinceRipple < 14) {
        return;
    }

    const now = performance.now();
    if (now - lastRippleTime < 180) {
        return;
    }

    lastRippleTime = now;
    scrollDistanceSinceRipple = 0;
    const scrollableHeight = document.documentElement.scrollHeight - window.innerHeight;
    const progress = scrollableHeight > 0 ? currentScrollY / scrollableHeight : 0;
    const ripple = document.createElement("span");
    ripple.className = "scroll-ripple";
    ripple.dataset.tone = rippleTone++ % 2 === 0 ? "mint" : "coffee";
    ripple.style.left = `${window.innerWidth * (0.22 + progress * 0.56)}px`;
    ripple.style.top = `${window.innerHeight * (direction > 0 ? 0.7 : 0.3)}px`;

    for (let index = 0; index < 3; index += 1) {
        const ring = document.createElement("i");
        ring.className = "ripple-ring";
        ripple.append(ring);

        if (index === 2) {
            ring.addEventListener("animationend", () => ripple.remove(), { once: true });
        }
    }

    while (rippleLayer.children.length >= 5) {
        rippleLayer.firstElementChild.remove();
    }

    rippleLayer.append(ripple);
}

function scheduleProgressUpdate() {
    if (!progressFrame) {
        progressFrame = window.requestAnimationFrame(updateScrollProgress);
    }
}

window.addEventListener("scroll", () => {
    scheduleProgressUpdate();
    addScrollRipple();
}, { passive: true });
window.addEventListener("resize", scheduleProgressUpdate);
updateScrollProgress();

const revealItems = document.querySelectorAll("[data-reveal]");

if ("IntersectionObserver" in window && !reduceMotion && revealItems.length > 0) {
    document.documentElement.classList.add("has-scroll-motion");

    const revealObserver = new IntersectionObserver((entries, observer) => {
        for (const entry of entries) {
            if (entry.isIntersecting) {
                entry.target.classList.add("is-visible");
                observer.unobserve(entry.target);
            }
        }
    }, {
        rootMargin: "0px 0px -45px 0px",
        threshold: 0.12
    });

    revealItems.forEach((item) => revealObserver.observe(item));
} else {
    revealItems.forEach((item) => item.classList.add("is-visible"));
}
