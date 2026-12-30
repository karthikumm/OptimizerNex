const progressBar = document.getElementById("scroll-progress-bar");
const waterCanvas = document.getElementById("water-background");
const waterContext = waterCanvas?.getContext("2d", { alpha: true });
const promoVideo = document.getElementById("promo-video");
const promoSoundToggle = document.getElementById("promo-sound-toggle");
const promoSoundLabel = promoSoundToggle?.querySelector(".video-sound-label");
const promoPlaybackStatus = document.getElementById("promo-playback-status");
const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
let progressFrame = 0;
let waterWidth = 0;
let waterHeight = 0;
let waterScale = 1;
let waterFrame = 0;
let lastWaterFrame = 0;
let promoAutoplayPending = false;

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
    if (!waterCanvas || !waterContext) {
        return;
    }

    const flow = time * 0.00038;
    const context = waterContext;
    waterContext.clearRect(0, 0, waterWidth, waterHeight);
    context.globalCompositeOperation = "screen";
    context.lineCap = "round";

    const rowGap = 48;
    const pointGap = 18;

    for (let row = 0; row <= waterHeight / rowGap; row += 1) {
        const baseY = row * rowGap;
        const phase = row * 0.47;
        context.beginPath();

        for (let x = -pointGap; x <= waterWidth + pointGap; x += pointGap) {
            const progress = x / Math.max(waterWidth, 1);
            const y = baseY
                + Math.sin(progress * 8.5 + flow + phase) * 12
                + Math.sin(progress * 18 - flow * 0.72 + phase * 0.65) * 4
                + Math.sin(progress * 4.1 - flow * 0.48 + phase * 0.25) * 8;
            if (x === -pointGap) {
                context.moveTo(x, y);
            } else {
                context.lineTo(x, y);
            }
        }

        const shimmer = 0.09 + (Math.sin(row * 0.43 + flow * 0.7) + 1) * 0.06;
        context.strokeStyle = row % 4 === 0
            ? `rgba(133, 170, 255, ${shimmer * 0.7})`
            : `rgba(92, 211, 226, ${shimmer})`;
        context.lineWidth = row % 3 === 0 ? 1.3 : 0.75;
        context.shadowColor = "rgba(83, 203, 224, 0.28)";
        context.shadowBlur = row % 3 === 0 ? 6 : 0;
        context.stroke();
    }

    context.shadowBlur = 0;
}

function resizeWaterSurface() {
    if (!waterCanvas || !waterContext) {
        return;
    }

    waterWidth = window.innerWidth;
    waterHeight = window.innerHeight;
    waterScale = Math.min(window.devicePixelRatio || 1, 1.5);
    waterCanvas.width = Math.round(waterWidth * waterScale);
    waterCanvas.height = Math.round(waterHeight * waterScale);
    waterContext.setTransform(waterScale, 0, 0, waterScale, 0, 0);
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

function updatePromoSoundToggle() {
    if (!promoVideo || !promoSoundToggle || !promoSoundLabel) {
        return;
    }

    const muted = promoVideo.muted;
    promoSoundToggle.dataset.muted = String(muted);
    promoSoundToggle.setAttribute("aria-pressed", String(!muted));
    promoSoundToggle.setAttribute(
        "aria-label",
        muted ? "Turn on sound for the OptimizerNex video" : "Mute the OptimizerNex video"
    );
    promoSoundLabel.textContent = muted ? "Sound off - tap to enable" : "Sound on - tap to mute";
}

function showPromoPlaybackError(error) {
    console.error("Could not start the OptimizerNex promotional video.", error);
    if (promoPlaybackStatus) {
        promoPlaybackStatus.textContent = "The video could not start automatically. Press Play in the video controls to try again.";
    }
}

async function startPromoPlayback() {
    if (!promoVideo || reduceMotion) {
        if (promoVideo && promoPlaybackStatus) {
            promoPlaybackStatus.textContent = "Autoplay is off because reduced motion is enabled. Press Play to watch.";
        }
        return;
    }

    if (document.hidden) {
        promoAutoplayPending = true;
        return;
    }

    promoAutoplayPending = false;
    promoVideo.autoplay = true;
    promoVideo.muted = false;

    try {
        await promoVideo.play();
    } catch (error) {
        if (error?.name === "AbortError") {
            promoVideo.muted = true;
            updatePromoSoundToggle();
            if (document.hidden) {
                promoAutoplayPending = true;
            } else if (promoPlaybackStatus) {
                promoPlaybackStatus.textContent = "Autoplay was interrupted. Press Play in the video controls to start it.";
            }
            return;
        }

        if (error?.name !== "NotAllowedError") {
            promoVideo.muted = true;
            updatePromoSoundToggle();
            showPromoPlaybackError(error);
            return;
        }

        promoVideo.muted = true;
        updatePromoSoundToggle();

        try {
            await promoVideo.play();
            if (promoPlaybackStatus) {
                promoPlaybackStatus.textContent = "Video is playing muted. Tap the sound button to hear the audio.";
            }
        } catch (fallbackError) {
            if (fallbackError?.name === "AbortError") {
                if (document.hidden) {
                    promoAutoplayPending = true;
                } else if (promoPlaybackStatus) {
                    promoPlaybackStatus.textContent = "Autoplay was interrupted. Press Play in the video controls to start it.";
                }
            } else {
                showPromoPlaybackError(fallbackError);
            }
        }
    }

    updatePromoSoundToggle();
}

if (promoVideo) {
    promoVideo.addEventListener("volumechange", updatePromoSoundToggle);
    updatePromoSoundToggle();
    document.addEventListener("visibilitychange", () => {
        if (!document.hidden && promoAutoplayPending) {
            startPromoPlayback();
        }
    });

    if ("IntersectionObserver" in window) {
        const promoObserver = new IntersectionObserver((entries, observer) => {
            if (entries.some((entry) => entry.isIntersecting)) {
                observer.unobserve(promoVideo);
                startPromoPlayback();
            }
        }, { threshold: 0.2 });
        promoObserver.observe(promoVideo);
    } else {
        startPromoPlayback();
    }
}

promoSoundToggle?.addEventListener("click", async () => {
    if (!promoVideo) {
        return;
    }

    promoVideo.muted = !promoVideo.muted;

    if (promoVideo.paused) {
        try {
            await promoVideo.play();
        } catch (error) {
            promoVideo.muted = true;
            updatePromoSoundToggle();
            showPromoPlaybackError(error);
            return;
        }
    }

    updatePromoSoundToggle();
    if (promoPlaybackStatus) {
        promoPlaybackStatus.textContent = promoVideo.muted
            ? "Video is muted."
            : "Video sound is on.";
    }
});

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
