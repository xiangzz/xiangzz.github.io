// ppt.js
document.addEventListener('DOMContentLoaded', () => {
    const slides = document.querySelectorAll('.slide');
    const prevBtn = document.getElementById('prevBtn');
    const nextBtn = document.getElementById('nextBtn');
    const slideCounter = document.getElementById('slide-counter');
    const progressBar = document.getElementById('progress-bar');

    let currentSlide = 0;
    const totalSlides = slides.length;

    function showSlide(index) {
        // Hide all slides
        slides.forEach(slide => {
            slide.classList.remove('active');
        });

        // Show the target slide
        if (slides[index]) {
            slides[index].classList.add('active');
            currentSlide = index;
            updateControls();

            // Smooth scroll slide to top
            try { slides[index].scrollTo({ top: 0, behavior: 'smooth' }); } catch(e) {}

            // 记住进度：刷新 / 收藏后可回到同一页
            try { history.replaceState(null, '', '#slide-' + (index + 1)); } catch (e) {}

            // Dispatch slide change event
            document.dispatchEvent(new CustomEvent('slidechange', {
                detail: { index: currentSlide, total: totalSlides }
            }));
        }
    }

    function updateControls() {
        // Update counter
        slideCounter.textContent = `${currentSlide + 1} / ${totalSlides}`;

        // Update progress bar
        const progressPercent = ((currentSlide + 1) / totalSlides) * 100;
        progressBar.style.width = `${progressPercent}%`;

        // Update button states
        prevBtn.disabled = currentSlide === 0;
        nextBtn.disabled = currentSlide === totalSlides - 1;
    }

    function showNextSlide() {
        if (currentSlide < totalSlides - 1) {
            showSlide(currentSlide + 1);
        }
    }

    function showPrevSlide() {
        if (currentSlide > 0) {
            showSlide(currentSlide - 1);
        }
    }

    // Event Listeners
    nextBtn.addEventListener('click', showNextSlide);
    prevBtn.addEventListener('click', showPrevSlide);

    document.addEventListener('keydown', (e) => {
        if (e.key === 'ArrowRight') {
            showNextSlide();
        } else if (e.key === 'ArrowLeft') {
            showPrevSlide();
        } else if (e.key === ' ') {
            // 长 slide：空格先滚一屏，到底后才翻页
            if (e.target && /INPUT|TEXTAREA|SELECT/.test(e.target.tagName)) return;
            const active = slides[currentSlide];
            const canScroll = active.scrollHeight > active.clientHeight + 4;
            const atBottom = active.scrollTop + active.clientHeight >= active.scrollHeight - 4;
            e.preventDefault();
            if (canScroll && !atBottom) {
                active.scrollBy({ top: active.clientHeight * 0.85, behavior: 'smooth' });
            } else {
                showNextSlide();
            }
        }
    });

    // 从 #slide-N 恢复进度（旧链接没有 hash 时从第 1 页开始）
    const hashMatch = /^#slide-(\d+)$/.exec(location.hash);
    const startIndex = hashMatch
        ? Math.min(Math.max(parseInt(hashMatch[1], 10) - 1, 0), totalSlides - 1)
        : 0;
    showSlide(startIndex);

    // 触摸滑动翻页：水平位移 > 60 px 且明显大于垂直位移时才触发，避免与纵向滚动冲突
    let touchX = 0, touchY = 0;
    document.addEventListener('touchstart', (e) => {
        if (e.touches.length === 1) {
            touchX = e.touches[0].clientX;
            touchY = e.touches[0].clientY;
        }
    }, { passive: true });
    document.addEventListener('touchend', (e) => {
        if (e.changedTouches.length !== 1) return;
        const dx = e.changedTouches[0].clientX - touchX;
        const dy = e.changedTouches[0].clientY - touchY;
        if (Math.abs(dx) > 60 && Math.abs(dx) > Math.abs(dy) * 1.5) {
            if (dx < 0) showNextSlide(); else showPrevSlide();
        }
    }, { passive: true });

    window.addEventListener('hashchange', () => {
        const m = /^#slide-(\d+)$/.exec(location.hash);
        if (!m) return;
        const idx = Math.min(Math.max(parseInt(m[1], 10) - 1, 0), totalSlides - 1);
        if (idx !== currentSlide) showSlide(idx);
    });

    // 初始化动画控制
    if (typeof initClassObjectAnimation === 'function') {
        initClassObjectAnimation();
    }
    if (typeof initMemoryModelAnimation === 'function') {
        initMemoryModelAnimation();
    }

    // Expose a lightweight API for external navigation
    window.Presentation = {
        showSlide: showSlide,
        showNext: showNextSlide,
        showPrev: showPrevSlide,
        getState: function() { return { currentSlide: currentSlide, totalSlides: totalSlides }; }
    };
});