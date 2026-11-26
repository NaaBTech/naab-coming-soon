/*
	By MH11
*/

(function() {
	'use strict';

	var prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

	document.addEventListener('DOMContentLoaded', function() {
		initParticles();
		initTypewriter();
		setCurrentYear();
	});

	function initParticles() {
		if (prefersReducedMotion || typeof particlesJS === 'undefined') {
			return;
		}

		var isSmallScreen = window.matchMedia('(max-width: 768px)').matches;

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
					},
					push: {
						particles_nb: 3
					}
				}
			},
			retina_detect: true
		});
	}

	function initTypewriter() {
		var textElement = document.getElementById('typewriter-text');
		if (!textElement) {
			return;
		}

		var fullText = textElement.textContent;
		if (!fullText) {
			return;
		}

		if (prefersReducedMotion) {
			return;
		}

		var heading = textElement.closest('.typewriter-heading');
		if (heading) {
			heading.setAttribute('aria-label', fullText);
		}
		textElement.setAttribute('aria-hidden', 'true');

		var typingSpeed = 55;
		var index = 0;
		textElement.textContent = '';

		function typeWriter() {
			if (index < fullText.length) {
				textElement.textContent += fullText.charAt(index);
				index++;
				setTimeout(typeWriter, typingSpeed);
			}
		}

		setTimeout(typeWriter, 600);
	}

	function setCurrentYear() {
		var yearSpan = document.getElementById('current-year');
		if (!yearSpan) {
			return;
		}

		try {
			yearSpan.textContent = new Intl.DateTimeFormat('fa-IR-u-ca-persian', {
				year: 'numeric'
			}).format(new Date());
		} catch (err) {
			/* Keep static fallback year when Intl is unavailable. */
		}
	}
})();
