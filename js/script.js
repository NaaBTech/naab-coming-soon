/*
	By MH11
*/

(function() {
	'use strict';

	var motionQuery = typeof window.matchMedia === 'function'
		? window.matchMedia('(prefers-reduced-motion: reduce)')
		: null;
	var prefersReducedMotion = Boolean(motionQuery && motionQuery.matches);

	// Filled in by the initializers below; null while an effect is not running.
	var particlesSync = null;
	var particlesAttempted = false;
	var typewriterFinish = null;

	function init() {
		initSafely(initParticles);
		initSafely(initTypewriter);
		initSafely(setCurrentYear);
	}

	// The scripts are deferred, so the DOM is parsed by the time this runs;
	// only wait for DOMContentLoaded if the script was moved into <head>
	// without defer, and run at once if it was loaded after the event.
	if (document.readyState === 'loading') {
		document.addEventListener('DOMContentLoaded', init);
	} else {
		init();
	}

	// One failing effect must not block the others.
	function initSafely(init) {
		try {
			init();
		} catch (err) {
			/* Keep the page usable without this effect. */
		}
	}

	function handleMotionChange(event) {
		prefersReducedMotion = event.matches;
		if (particlesSync) {
			particlesSync();
		} else if (!event.matches && document.readyState !== 'loading') {
			initSafely(initParticles);
		}
		if (event.matches && typewriterFinish) {
			typewriterFinish();
		}
	}

	if (motionQuery) {
		if (typeof motionQuery.addEventListener === 'function') {
			motionQuery.addEventListener('change', handleMotionChange);
		} else if (typeof motionQuery.addListener === 'function') {
			motionQuery.addListener(handleMotionChange);
		}
	}

	function initParticles() {
		// particlesSync is only set after a successful init, so this guard
		// makes a repeated call a no-op instead of stacking a second canvas
		// and a second visibilitychange listener. A missing library (blocked
		// or failed to load) may still be retried when the motion preference
		// changes back, but once particlesJS() itself has been called a
		// failure must not be retried: the library may already have pushed a
		// half-initialised instance that the visibility sync would then read.
		if (particlesSync || particlesAttempted || prefersReducedMotion || typeof particlesJS === 'undefined' || !document.getElementById('particles-js')) {
			return;
		}

		var isSmallScreen = typeof window.matchMedia === 'function' && window.matchMedia('(max-width: 768px)').matches;

		particlesAttempted = true;
		particlesJS('particles-js', {
			particles: {
				number: {
					value: isSmallScreen ? 40 : 70,
					density: {
						enable: true,
						value_area: 900
					}
				},
				color: {
					value: ['#3b82f6', '#22d3ee', '#60a5fa']
				},
				shape: {
					type: 'circle',
					stroke: {
						width: 0,
						color: '#000000'
					}
				},
				opacity: {
					value: 0.5,
					random: true,
					anim: {
						enable: true,
						speed: 0.8,
						opacity_min: 0.1,
						sync: false
					}
				},
				size: {
					value: 3,
					random: true,
					anim: {
						enable: true,
						speed: 2,
						size_min: 0.5,
						sync: false
					}
				},
				line_linked: {
					enable: true,
					distance: 150,
					color: '#4da8ff',
					opacity: 0.18,
					width: 1
				},
				move: {
					enable: true,
					speed: 1.2,
					direction: 'none',
					random: true,
					straight: false,
					out_mode: 'out',
					bounce: false,
					attract: {
						enable: true,
						rotateX: 600,
						rotateY: 1200
					}
				}
			},
			interactivity: {
				detect_on: 'window',
				events: {
					onhover: {
						enable: true,
						mode: 'grab'
					},
					onclick: {
						enable: false
					},
					resize: true
				},
				modes: {
					grab: {
						distance: 160,
						line_linked: {
							opacity: 0.4
						}
					}
				}
			},
			retina_detect: true
		});

		function syncParticlesVisibility() {
			if (!window.pJSDom || !window.pJSDom[0] || !window.pJSDom[0].pJS) {
				return;
			}
			var pJS = window.pJSDom[0].pJS;
			var shouldRun = !document.hidden && !prefersReducedMotion;
			if (!shouldRun && pJS.particles.move.enable) {
				pJS.particles.move.enable = false;
				if (typeof window.cancelRequestAnimFrame === 'function') {
					window.cancelRequestAnimFrame(pJS.fn.drawAnimFrame);
				}
			} else if (shouldRun && !pJS.particles.move.enable) {
				pJS.particles.move.enable = true;
				if (pJS.fn && pJS.fn.vendors && typeof pJS.fn.vendors.draw === 'function') {
					pJS.fn.vendors.draw();
				}
			}
		}

		particlesSync = syncParticlesVisibility;
		syncParticlesVisibility();
		document.addEventListener('visibilitychange', syncParticlesVisibility);
	}

	function initTypewriter() {
		var textElement = document.getElementById('typewriter-text');
		if (!textElement) {
			return;
		}

		var fullText = textElement.textContent;
		if (!fullText || prefersReducedMotion) {
			return;
		}

		var heading = textElement.closest('.typewriter-heading');
		if (heading) {
			heading.setAttribute('aria-label', fullText);
			var cursor = heading.querySelector('.cursor');
			var sizer = document.createElement('span');
			sizer.className = 'typewriter-sizer';
			sizer.setAttribute('aria-hidden', 'true');
			sizer.textContent = fullText;
			if (cursor) {
				sizer.appendChild(cursor.cloneNode(true));
			}

			var live = document.createElement('span');
			live.className = 'typewriter-live';
			live.setAttribute('aria-hidden', 'true');
			live.appendChild(textElement);
			if (cursor) {
				live.appendChild(cursor);
			}

			heading.textContent = '';
			heading.appendChild(sizer);
			heading.appendChild(live);
			heading.classList.add('is-typewriter');
		}

		// Type whole grapheme clusters so combining marks and emoji that are
		// made of several code points are never shown half-formed.
		var chars;
		if (typeof Intl !== 'undefined' && typeof Intl.Segmenter === 'function') {
			chars = Array.from(
				new Intl.Segmenter('fa', { granularity: 'grapheme' }).segment(fullText),
				function(part) {
					return part.segment;
				}
			);
		} else {
			chars = Array.from(fullText);
		}
		var typingSpeed = 55;
		var index = 0;
		var timer = null;
		textElement.textContent = '';

		function finishTypewriter() {
			if (timer !== null) {
				clearTimeout(timer);
				timer = null;
			}
			window.removeEventListener('beforeprint', finishTypewriter);
			typewriterFinish = null;
			textElement.textContent = fullText;
		}

		function typeWriter() {
			if (index < chars.length) {
				textElement.textContent += chars[index];
				index++;
				timer = setTimeout(typeWriter, typingSpeed);
			} else {
				window.removeEventListener('beforeprint', finishTypewriter);
				timer = null;
				typewriterFinish = null;
			}
		}

		typewriterFinish = finishTypewriter;
		window.addEventListener('beforeprint', finishTypewriter);
		timer = setTimeout(typeWriter, 600);
	}

	function setCurrentYear() {
		var yearSpan = document.getElementById('current-year');
		if (!yearSpan) {
			return;
		}

		try {
			var formatter = new Intl.DateTimeFormat('fa-IR-u-ca-persian-nu-arabext', {
				year: 'numeric'
			});
			if (formatter.resolvedOptions().calendar !== 'persian') {
				return;
			}
			var parts = formatter.formatToParts(new Date());
			for (var i = 0; i < parts.length; i++) {
				if (parts[i].type === 'year' && parts[i].value) {
					yearSpan.textContent = parts[i].value;
					return;
				}
			}
		} catch (err) {
			/* Keep static fallback year when Intl is unavailable. */
		}
	}
})();
