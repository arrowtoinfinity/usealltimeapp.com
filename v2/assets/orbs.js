// Gradient Orbs Background Animation (v2, parameterized)
// Derived from /assets/constellation.js. Config-driven so each page
// supplies its own section -> palette map via window.ALLTIME_ORBS:
//
//   window.ALLTIME_ORBS = {
//     canvasId: 'constellation-bg',          // optional, default shown
//     composite: 'screen',                   // optional canvas blend mode
//     sections: [{ sel: '#v2-hero', palette: 'dawn' }, ...],
//     palettes: { dawn: [[r,g,b,a] x 6], ... },
//   };
//
// Adds over the original engine: configurable composite operation,
// prefers-reduced-motion static rendering, and pause-when-hidden.

(function() {
    var config = window.ALLTIME_ORBS;
    if (!config || !config.sections || !config.palettes) return;

    var canvas = document.getElementById(config.canvasId || 'constellation-bg');
    if (!canvas) return;

    var ctx = canvas.getContext('2d');
    var isMobile = function() { return window.innerWidth < 768; };

    var palettes = config.palettes;
    var firstPalette = config.sections.length ? config.sections[0].palette : null;

    var orbDefs = [
        { cx: 0.20, cy: 0.25, size: 0.55, orbitR: 160, period: 18   },
        { cx: 0.70, cy: 0.35, size: 0.50, orbitR: 140, period: 15   },
        { cx: 0.15, cy: 0.70, size: 0.52, orbitR: 180, period: 21   },
        { cx: 0.80, cy: 0.60, size: 0.48, orbitR: 130, period: 13.5 },
        { cx: 0.50, cy: 0.15, size: 0.45, orbitR: 150, period: 19   },
        { cx: 0.40, cy: 0.50, size: 0.48, orbitR: 145, period: 16.5 },
    ];

    var orbs = [];
    var mouseX = -9999;
    var mouseY = -9999;
    var mouseActive = false;
    var resizeTimeout = null;
    var startTime = performance.now() / 1000;
    var sectionPositions = [];
    var currentZone = firstPalette;

    var lerpSpeed = 0.025;
    var transitionTime = 0;
    var orbTransitionDelays = [];
    var lastScrollY = 0;

    var motionQuery = window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)') : null;
    var reducedMotion = motionQuery ? motionQuery.matches : false;
    var rafRunning = false;
    var staticScrollTimeout = null;

    function cacheSections() {
        sectionPositions = [];
        config.sections.forEach(function(d) {
            var el = document.querySelector(d.sel);
            if (el) {
                sectionPositions.push({
                    top: el.offsetTop,
                    bottom: el.offsetTop + el.offsetHeight,
                    palette: d.palette,
                });
            }
        });
    }

    function getActiveZone() {
        var scrollCenter = window.scrollY + window.innerHeight / 2;
        for (var i = sectionPositions.length - 1; i >= 0; i--) {
            if (scrollCenter >= sectionPositions[i].top) {
                return sectionPositions[i].palette;
            }
        }
        return firstPalette;
    }

    function buildOrbs() {
        var w = canvas.width;
        var h = canvas.height;
        var mobile = isMobile();
        var minDim = Math.min(w, h);
        var initPalette = palettes[currentZone] || palettes[firstPalette];

        orbs = orbDefs.map(function(def, i) {
            if (mobile && i >= 3) return null;

            var radius = (mobile ? def.size * 1.1 : def.size) * minDim;
            var col = initPalette[i];
            return {
                baseX: def.cx * w,
                baseY: def.cy * h,
                radius: Math.max(radius, 150),
                currentColor: [col[0], col[1], col[2]],
                currentOpacity: col[3],
                orbitR: mobile ? def.orbitR * 0.6 : def.orbitR,
                period: def.period,
                phase: i * 1.3,
                displaceX: 0,
                displaceY: 0,
                index: i,
            };
        }).filter(Boolean);
    }

    function resizeCanvas() {
        canvas.width = window.innerWidth;
        canvas.height = window.innerHeight;
    }

    function handleResize() {
        clearTimeout(resizeTimeout);
        resizeTimeout = setTimeout(function() {
            resizeCanvas();
            buildOrbs();
            cacheSections();
            if (reducedMotion) drawStaticFrame();
        }, 150);
    }

    function lerpColors() {
        var targetPalette = palettes[currentZone] || palettes[firstPalette];
        var now = performance.now() / 1000;
        var elapsed = now - transitionTime;

        orbs.forEach(function(orb) {
            var target = targetPalette[orb.index];
            if (!target) return;

            var delay = orbTransitionDelays[orb.index] || 0;
            if (elapsed < delay) return;

            orb.currentColor[0] += (target[0] - orb.currentColor[0]) * lerpSpeed;
            orb.currentColor[1] += (target[1] - orb.currentColor[1]) * lerpSpeed;
            orb.currentColor[2] += (target[2] - orb.currentColor[2]) * lerpSpeed;
            orb.currentOpacity += (target[3] - orb.currentOpacity) * lerpSpeed;
        });
    }

    function snapColors() {
        var targetPalette = palettes[currentZone] || palettes[firstPalette];
        orbs.forEach(function(orb) {
            var target = targetPalette[orb.index];
            if (!target) return;
            orb.currentColor = [target[0], target[1], target[2]];
            orb.currentOpacity = target[3];
        });
    }

    function drawOrb(orb, time) {
        var angle = (time / orb.period) * Math.PI * 2 + orb.phase;
        var ox = orb.baseX + Math.cos(angle) * orb.orbitR + orb.displaceX;
        var oy = orb.baseY + Math.sin(angle * 0.7) * orb.orbitR * 0.8 + orb.displaceY;

        var r = Math.round(orb.currentColor[0]);
        var g = Math.round(orb.currentColor[1]);
        var b = Math.round(orb.currentColor[2]);
        var a = orb.currentOpacity;

        var grad = ctx.createRadialGradient(ox, oy, 0, ox, oy, orb.radius);
        grad.addColorStop(0, 'rgba(' + r + ',' + g + ',' + b + ',' + a + ')');
        grad.addColorStop(0.4, 'rgba(' + r + ',' + g + ',' + b + ',' + (a * 0.6) + ')');
        grad.addColorStop(1, 'rgba(' + r + ',' + g + ',' + b + ',0)');

        ctx.fillStyle = grad;
        ctx.beginPath();
        ctx.arc(ox, oy, orb.radius, 0, Math.PI * 2);
        ctx.fill();
    }

    function drawFrame(time) {
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        ctx.globalCompositeOperation = config.composite || 'source-over';
        orbs.forEach(function(orb) { drawOrb(orb, time); });
        ctx.globalCompositeOperation = 'source-over';
    }

    function drawStaticFrame() {
        snapColors();
        drawFrame(0);
    }

    function updateMouseDisplacement() {
        if (!mouseActive) {
            orbs.forEach(function(orb) {
                orb.displaceX *= 0.95;
                orb.displaceY *= 0.95;
            });
            return;
        }

        orbs.forEach(function(orb) {
            var dx = orb.baseX - mouseX;
            var dy = orb.baseY - mouseY;
            var dist = Math.sqrt(dx * dx + dy * dy);

            if (dist < 400 && dist > 0) {
                var strength = (1 - dist / 400) * 25;
                var targetX = (dx / dist) * strength;
                var targetY = (dy / dist) * strength;
                orb.displaceX += (targetX - orb.displaceX) * 0.08;
                orb.displaceY += (targetY - orb.displaceY) * 0.08;
            } else {
                orb.displaceX *= 0.95;
                orb.displaceY *= 0.95;
            }
        });
    }

    function updateZone() {
        var newZone = getActiveZone();
        if (newZone !== currentZone) {
            currentZone = newZone;
            transitionTime = performance.now() / 1000;

            // Stagger orbs from the edge the new section enters from
            var scrollingDown = (window.scrollY || 0) >= (lastScrollY || 0);
            lastScrollY = window.scrollY || 0;

            var distances = orbs.map(function(orb, i) {
                var dist = scrollingDown ? (canvas.height - orb.baseY) : orb.baseY;
                return { index: i, dist: dist };
            });
            distances.sort(function(a, b) { return a.dist - b.dist; });

            var staggerStep = 0.12;
            orbTransitionDelays = [];
            distances.forEach(function(d, rank) {
                orbTransitionDelays[d.index] = rank * staggerStep;
            });
            return true;
        }
        return false;
    }

    function animate() {
        if (!rafRunning) return;

        var time = performance.now() / 1000 - startTime;

        updateZone();
        lerpColors();
        updateMouseDisplacement();
        drawFrame(time);

        requestAnimationFrame(animate);
    }

    function startLoop() {
        if (rafRunning) return;
        rafRunning = true;
        requestAnimationFrame(animate);
    }

    function stopLoop() {
        rafRunning = false;
    }

    function onStaticScroll() {
        clearTimeout(staticScrollTimeout);
        staticScrollTimeout = setTimeout(function() {
            if (updateZone()) drawStaticFrame();
        }, 150);
    }

    function applyMotionMode() {
        if (reducedMotion) {
            stopLoop();
            drawStaticFrame();
            window.addEventListener('scroll', onStaticScroll, { passive: true });
        } else {
            window.removeEventListener('scroll', onStaticScroll);
            if (!document.hidden) startLoop();
        }
    }

    function init() {
        resizeCanvas();
        cacheSections();
        buildOrbs();

        setTimeout(function() {
            resizeCanvas();
            cacheSections();
            buildOrbs();
            if (reducedMotion) drawStaticFrame();
        }, 100);

        window.addEventListener('resize', handleResize);

        if (!isMobile()) {
            document.addEventListener('mousemove', function(e) {
                mouseX = e.clientX;
                mouseY = e.clientY;
                mouseActive = true;
            });

            document.addEventListener('mouseleave', function() {
                mouseActive = false;
            });
        }

        document.addEventListener('visibilitychange', function() {
            if (document.hidden) {
                stopLoop();
            } else if (!reducedMotion) {
                startLoop();
            }
        });

        if (motionQuery) {
            var onMotionChange = function(e) {
                reducedMotion = e.matches;
                applyMotionMode();
            };
            if (motionQuery.addEventListener) {
                motionQuery.addEventListener('change', onMotionChange);
            } else if (motionQuery.addListener) {
                motionQuery.addListener(onMotionChange);
            }
        }

        applyMotionMode();
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();
