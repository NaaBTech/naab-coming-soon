/*
	By MH11
*/

console.dir('MH11');

document.addEventListener('DOMContentLoaded', () => {
	// ========== 1. Particles.js Configuration ==========
	if (typeof particlesJS !== 'undefined') {
		particlesJS('particles-js', {
			particles: {
				number: {
					value: 70,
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
				detect_on: 'canvas',
				events: {
					onhover: {
						enable: true,
						mode: 'grab'
					},
					onclick: {
						enable: true,
						mode: 'push'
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

		// Make particles div click-through for better UX (already pointer-events: none in CSS, but canvas itself needs pointer events)
		const canvas = document.querySelector('#particles-js canvas');
		if (canvas) {
			canvas.style.pointerEvents = 'auto'; // enable mouse interaction on canvas only
		}
	}

	// ========== 2. Typewriter Effect ==========
	const textElement = document.getElementById('typewriter-text');
	const fullText = 'سایت در حال ساخت است، به زودی بازمی‌گردیم...';
	let index = 0;
	const typingSpeed = 55; // milliseconds per character

	function typeWriter() {
		if (textElement && index < fullText.length) {
			textElement.textContent += fullText.charAt(index);
			index++;
			setTimeout(typeWriter, typingSpeed);
		}
	}

	// Start typing after a short delay to sync with entrance animation
	if (textElement) {
		textElement.textContent = ''; // Clear placeholder
		setTimeout(typeWriter, 600);
	}

	// ========== 3. Set Current Year in Footer ==========
	/*const yearSpan = document.getElementById('current-year');
	if (yearSpan) {
	    yearSpan.textContent = new Date().getFullYear();
	}*/

	// ========== 4. Smooth Entrance Animation for Elements with .fade-in-up ==========
	// The CSS already handles the animation via classes and delays.
	// To ensure they trigger after load, we could toggle a class, but the current setup works with animation-fill-mode: forwards.
	// For extra control, we'll ensure no race conditions by re-triggering if needed.
	const animatedElements = document.querySelectorAll('.fade-in-up');
	// They start with opacity:0 and animation defined; nothing more needed.
	// In case of font load delay, we could re-animate, but it's fine.

	// ========== 5. Optional: RTL friendly adjustments for particle canvas ==========
	// Nothing needed, CSS handles direction.
});

document.oncontextmenu = function() {
	return false;
};

document.addEventListener('keydown', function(event) {
	if (event.keyCode === 123) { // F12
		event.preventDefault();
		return false;
	} else if (event.ctrlKey && event.shiftKey && event.keyCode === 73) { // Ctrl+Shift+I
		event.preventDefault();
		return false;
	} else if (event.ctrlKey && event.shiftKey && event.keyCode === 67) { // Ctrl+Shift+C
		event.preventDefault();
		return false;
	} else if (event.ctrlKey && event.shiftKey && event.keyCode === 81) { // Ctrl+Shift+Q
		event.preventDefault();
		return false;
	} else if (event.ctrlKey && event.keyCode === 85) { // Ctrl+U
		event.preventDefault();
		return false;
	}
});
