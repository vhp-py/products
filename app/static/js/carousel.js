const SCROLL_SETTLE_MS = 120;
const SNAP_TOLERANCE = 0.02;
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');

document.querySelectorAll('.carrossel').forEach((carousel) => {
    const track = carousel.querySelector('.carrossel-trilho');
    const position = carousel.querySelector('.carrossel-posicao');
    const total = track.children.length;
    if (total < 2) return;

    let index = 0;
    let settleTimer;

    const setIndex = (newIndex) => {
        index = newIndex;
        position.textContent = `${index + 1} de ${total}`;
    };

    const goTo = (newIndex) => {
        setIndex((newIndex + total) % total);
        track.scrollTo({
            left: index * track.clientWidth,
            behavior: reducedMotion.matches ? 'auto' : 'smooth',
        });
    };

    carousel.querySelector('.carrossel-anterior').addEventListener('click', () => goTo(index - 1));
    carousel.querySelector('.carrossel-proxima').addEventListener('click', () => goTo(index + 1));

    carousel.addEventListener('keydown', (event) => {
        const step = { ArrowLeft: -1, ArrowRight: 1 }[event.key];
        if (!step) return;
        event.preventDefault();
        goTo(index + step);
    });

    // Swipes scroll the track natively, so read the position when it settles.
    track.addEventListener('scroll', () => {
        clearTimeout(settleTimer);
        settleTimer = setTimeout(() => {
            const slide = track.scrollLeft / track.clientWidth;
            const nearest = Math.round(slide);
            // A slow device can pause mid-animation: wait until a photo is in place.
            if (Math.abs(slide - nearest) < SNAP_TOLERANCE) setIndex(nearest);
        }, SCROLL_SETTLE_MS);
    });
});
