const progressBar = document.getElementById("scroll-progress-bar");
const waterCanvas = document.getElementById("water-background");
const waterContext = waterCanvas?.getContext("2d", { alpha: true });
const waterTexture = document.createElement("canvas");
const waterTextureContext = waterTexture.getContext("2d", { alpha: true });
const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
let progressFrame = 0;
let waterWidth = 0;
let waterHeight = 0;
let waterScale = 1;
let waterFrame = 0;
let lastWaterFrame = 0;
let textureWidth = 0;
let textureHeight = 0;
let waterPixels;

function updateScrollProgress() {
    if (!progressBar) {
        return;
    }

    const scrollableHeight = document.documentElement.scrollHeight - window.innerHeight;
    const progress = scrollableHeight > 0 ? window.scrollY / scrollableHeight : 0;
    progressBar.style.transform = `scaleX(${Math.min(1, Math.max(0, progress))})`;
    progressFrame = 0;
}

function drawWaterSurface(time) {
    if (!waterCanvas || !waterContext || !waterTextureContext || !waterPixels) {
        return;
    }

    const flow = time * 0.00045;
    const data = waterPixels.data;

    for (let y = 0; y < textureHeight; y += 1) {
        const v = (y / textureHeight) * 12;

        for (let x = 0; x < textureWidth; x += 1) {
            const u = (x / textureWidth) * 16;
            const wave = Math.sin(u * 1.15 + Math.sin(v * 0.75 + flow) * 1.25)
                + Math.sin(v * 1.1 - flow * 0.9 + Math.sin(u * 0.7 + flow * 0.6) * 1.1)
                + Math.sin((u - v) * 0.65 + flow * 0.75);
            const light = Math.pow(Math.max(0, (wave + 1.15) / 4.15), 2.4);
            const pixel = (y * textureWidth + x) * 4;

            data[pixel] = 45 + light * 35;
            data[pixel + 1] = 145 + light * 80;
            data[pixel + 2] = 205 + light * 50;
            data[pixel + 3] = light * 145;
        }
    }

    waterTextureContext.putImageData(waterPixels, 0, 0);
    waterContext.clearRect(0, 0, waterWidth, waterHeight);
    waterContext.globalCompositeOperation = "screen";
    waterContext.drawImage(waterTexture, 0, 0, waterWidth, waterHeight);
}

function resizeWaterSurface() {
    if (!waterCanvas || !waterContext || !waterTextureContext) {
        return;
    }

    waterWidth = window.innerWidth;
    waterHeight = window.innerHeight;
    waterScale = Math.min(window.devicePixelRatio || 1, 1.5);
    waterCanvas.width = Math.round(waterWidth * waterScale);
    waterCanvas.height = Math.round(waterHeight * waterScale);
    waterContext.setTransform(waterScale, 0, 0, waterScale, 0, 0);
    textureWidth = Math.max(1, Math.ceil(waterWidth / 5));
    textureHeight = Math.max(1, Math.ceil(waterHeight / 5));
    waterTexture.width = textureWidth;
    waterTexture.height = textureHeight;
    waterPixels = waterTextureContext.createImageData(textureWidth, textureHeight);
    drawWaterSurface(reduceMotion ? 0 : performance.now());
}

function animateWaterSurface(time) {
    if (document.hidden || reduceMotion) {
        waterFrame = 0;
        return;
    }

    if (time - lastWaterFrame >= 40) {
        drawWaterSurface(time);
        lastWaterFrame = time;
    }

    waterFrame = window.requestAnimationFrame(animateWaterSurface);
}

function startWaterSurface() {
    if (!waterFrame && !document.hidden && !reduceMotion) {
        waterFrame = window.requestAnimationFrame(animateWaterSurface);
    }
}

function scheduleProgressUpdate() {
    if (!progressFrame) {
        progressFrame = window.requestAnimationFrame(updateScrollProgress);
    }
}

window.addEventListener("scroll", () => {
    scheduleProgressUpdate();
}, { passive: true });
window.addEventListener("resize", () => {
    scheduleProgressUpdate();
    resizeWaterSurface();
});
document.addEventListener("visibilitychange", () => {
    if (document.hidden && waterFrame) {
        window.cancelAnimationFrame(waterFrame);
        waterFrame = 0;
    } else {
        startWaterSurface();
    }
});
resizeWaterSurface();
startWaterSurface();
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
