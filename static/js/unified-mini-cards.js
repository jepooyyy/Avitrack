/**
 * Unified Mini Cards JavaScript - Consistent Across All Dashboards
 * 
 * Reference: AGENTS.md §3 File Organization & §8.1 Security Checklist
 * Purpose: Standardized mini cards behavior across all dashboard modules
 * Mobile-first responsive design with consistent functionality
 */

function initializeMiniCards() {
    // Debug mobile detection
    const isMobile = window.innerWidth <= 768;
    console.log('Mini Cards Mobile detected:', isMobile, 'Width:', window.innerWidth);
    
    // Force mini cards on mobile
    if (isMobile) {
        // Define all possible card container classes
        const cardContainers = [
            '.species-summary-cards',
            '.analytics-summary-cards', 
            '.admin-summary-cards',
            '.site-summary-cards',
            '.image-processing-summary-cards',
            '.weather-summary-cards',
            '.system-monitoring-summary-cards'
        ];
        
        cardContainers.forEach(containerClass => {
            const cardsContainer = document.querySelector(containerClass);
            if (cardsContainer) {
                console.log(`Applying mini cards layout to: ${containerClass}`);
                
                // Apply container styles
                cardsContainer.style.display = 'flex';
                cardsContainer.style.flexDirection = 'row';
                cardsContainer.style.gap = '0.5rem';
                cardsContainer.style.overflowX = 'auto';
                cardsContainer.style.padding = '0.5rem 0';
                cardsContainer.style.margin = '0 -0.5rem';
                
                // Apply mini card styles to each card
                const cards = cardsContainer.querySelectorAll('.col-md-3');
                cards.forEach(card => {
                    // Card column styles
                    card.style.flex = '0 0 auto';
                    card.style.width = 'auto';
                    card.style.minWidth = '85px';
                    card.style.maxWidth = '95px';
                    card.style.marginBottom = '0';
                    card.style.marginRight = '0';
                    
                    // Card element styles
                    const cardElement = card.querySelector('.card');
                    if (cardElement) {
                        cardElement.style.height = '75px';
                        cardElement.style.borderRadius = '0.5rem';
                        cardElement.style.marginBottom = '0';
                        cardElement.style.boxShadow = '0 2px 4px rgba(0, 0, 0, 0.1)';
                        cardElement.style.cursor = 'pointer';
                        cardElement.style.transition = 'transform 0.2s ease, box-shadow 0.2s ease';
                    }
                    
                    // Card body styles
                    const cardBody = card.querySelector('.card-body');
                    if (cardBody) {
                        cardBody.style.padding = '0.5rem 0.25rem';
                        cardBody.style.display = 'flex';
                        cardBody.style.flexDirection = 'column';
                        cardBody.style.justifyContent = 'center';
                        cardBody.style.alignItems = 'center';
                        cardBody.style.textAlign = 'center';
                        cardBody.style.height = '100%';
                    }
                    
                    // Small text styles (labels)
                    const smallText = card.querySelectorAll('small');
                    smallText.forEach(small => {
                        small.style.fontSize = '0.6rem';
                        small.style.lineHeight = '1.1';
                        small.style.marginBottom = '0.25rem';
                        small.style.opacity = '0.9';
                        small.style.fontWeight = '500';
                    });
                    
                    // Heading styles (numbers) - handle both h2 and h4 with aggressive overrides
                    const headings = card.querySelectorAll('h2, h4');
                    headings.forEach(heading => {
                        heading.style.fontSize = '1.2rem';
                        heading.style.fontWeight = '700';
                        heading.style.margin = '0';
                        heading.style.marginTop = '0';
                        heading.style.marginBottom = '0';
                        heading.style.marginLeft = '0';
                        heading.style.marginRight = '0';
                        heading.style.lineHeight = '1';
                        heading.style.padding = '0';
                    });
                    
                    // Override Bootstrap margin classes
                    const marginElements = card.querySelectorAll('.mb-0, .mb-1, .mb-2, .mt-2');
                    marginElements.forEach(element => {
                        element.style.margin = '0';
                    });
                    
                    // Icon styles
                    const icons = card.querySelectorAll('i');
                    icons.forEach(icon => {
                        icon.style.fontSize = '1rem';
                        icon.style.marginBottom = '0.25rem';
                    });
                });
                
                // Add touch event listeners for card interaction
                cards.forEach(card => {
                    const cardElement = card.querySelector('.card');
                    if (cardElement) {
                        cardElement.addEventListener('touchstart', function() {
                            this.style.transform = 'scale(0.95)';
                        });
                        
                        cardElement.addEventListener('touchend', function() {
                            this.style.transform = 'scale(1)';
                        });
                    }
                });
            }
        });
    }
}

// Initialize mini cards when DOM is loaded
document.addEventListener('DOMContentLoaded', initializeMiniCards);

// Re-initialize on window resize
window.addEventListener('resize', function() {
    // Debounce resize events
    clearTimeout(window.resizeTimeout);
    window.resizeTimeout = setTimeout(initializeMiniCards, 250);
});

// Export function for manual initialization if needed
window.initializeMiniCards = initializeMiniCards;
