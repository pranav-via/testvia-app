// ===================================
// Event Curation Framework - Main App
// ===================================

class EventCurator {
    constructor() {
        this.events = [];
        this.sources = {};
        this.filteredEvents = [];
        this.activeTags = new Set();
        
        this.init();
    }

    async init() {
        this.setupEventListeners();
        await this.loadData();
    }

    setupEventListeners() {
        // Search input
        const searchInput = document.getElementById('search-input');
        searchInput.addEventListener('input', this.debounce(() => this.applyFilters(), 300));

        // Date range inputs
        document.getElementById('date-start').addEventListener('change', () => this.applyFilters());
        document.getElementById('date-end').addEventListener('change', () => this.applyFilters());

        // Reset filters button
        document.getElementById('reset-filters').addEventListener('click', () => this.resetFilters());

        // Jump navigation toggle
        const jumpBtn = document.getElementById('jump-btn');
        const jumpMenu = document.getElementById('jump-menu');
        jumpBtn.addEventListener('click', () => {
            const isExpanded = jumpBtn.getAttribute('aria-expanded') === 'true';
            jumpBtn.setAttribute('aria-expanded', !isExpanded);
            jumpMenu.classList.toggle('hidden');
        });

        // Close jump menu when clicking a link
        jumpMenu.querySelectorAll('a').forEach(link => {
            link.addEventListener('click', () => {
                jumpBtn.setAttribute('aria-expanded', 'false');
                jumpMenu.classList.add('hidden');
            });
        });

        // Close jump menu when clicking outside
        document.addEventListener('click', (e) => {
            if (!jumpBtn.contains(e.target) && !jumpMenu.contains(e.target)) {
                jumpBtn.setAttribute('aria-expanded', 'false');
                jumpMenu.classList.add('hidden');
            }
        });

        // Modal close button
        document.getElementById('close-modal').addEventListener('click', () => {
            document.getElementById('citation-modal').close();
        });

        // Close modal on backdrop click
        document.getElementById('citation-modal').addEventListener('click', (e) => {
            if (e.target === e.currentTarget) {
                e.target.close();
            }
        });
    }

    async loadData() {
        try {
            const [eventsResponse, sourcesResponse] = await Promise.all([
                fetch('data/timeline.json'),
                fetch('data/sources.json')
            ]);

            if (!eventsResponse.ok || !sourcesResponse.ok) {
                throw new Error('Failed to load data files');
            }

            this.events = await eventsResponse.json();
            const sourcesData = await sourcesResponse.json();
            
            // Create sources lookup map by ID
            this.sources = sourcesData.reduce((acc, source) => {
                acc[source.id] = source;
                return acc;
            }, {});

            // Validate citations
            this.validateCitations();

            // Initial render
            this.filteredEvents = [...this.events];
            this.renderTags();
            this.applyFilters();

        } catch (error) {
            console.error('Error loading data:', error);
            this.showError('Failed to load data. Please ensure data files are present.');
        }
    }

    validateCitations() {
        const missingSources = new Set();
        
        this.events.forEach(event => {
            event.citations?.forEach(citationId => {
                if (!this.sources[citationId]) {
                    missingSources.add(citationId);
                }
            });
        });

        if (missingSources.size > 0) {
            console.warn(
                'Warning: Some events reference source IDs that do not exist in sources.json:',
                Array.from(missingSources).join(', ')
            );
        }
    }

    renderTags() {
        const tagSet = new Set();
        this.events.forEach(event => {
            event.tags?.forEach(tag => tagSet.add(tag));
        });

        const tagFiltersContainer = document.getElementById('tag-filters');
        tagFiltersContainer.innerHTML = '';

        tagSet.forEach(tag => {
            const chip = document.createElement('button');
            chip.className = 'tag-chip';
            chip.textContent = tag;
            chip.setAttribute('aria-label', `Filter by ${tag}`);
            chip.addEventListener('click', () => this.toggleTag(tag, chip));
            tagFiltersContainer.appendChild(chip);
        });
    }

    toggleTag(tag, chip) {
        if (this.activeTags.has(tag)) {
            this.activeTags.delete(tag);
            chip.classList.remove('active');
        } else {
            this.activeTags.add(tag);
            chip.classList.add('active');
        }
        this.applyFilters();
    }

    applyFilters() {
        const searchTerm = document.getElementById('search-input').value.toLowerCase();
        const startDate = document.getElementById('date-start').value;
        const endDate = document.getElementById('date-end').value;

        this.filteredEvents = this.events.filter(event => {
            // Search filter
            const matchesSearch = !searchTerm || 
                event.title.toLowerCase().includes(searchTerm) ||
                event.summary.toLowerCase().includes(searchTerm);

            // Tag filter
            const matchesTags = this.activeTags.size === 0 ||
                (event.tags && event.tags.some(tag => this.activeTags.has(tag)));

            // Date filter
            let matchesDate = true;
            if (startDate) {
                matchesDate = matchesDate && event.date >= startDate;
            }
            if (endDate) {
                matchesDate = matchesDate && event.date <= endDate;
            }

            return matchesSearch && matchesTags && matchesDate;
        });

        this.renderTimeline();
        this.renderSources();
    }

    resetFilters() {
        document.getElementById('search-input').value = '';
        document.getElementById('date-start').value = '';
        document.getElementById('date-end').value = '';
        this.activeTags.clear();

        document.querySelectorAll('.tag-chip').forEach(chip => {
            chip.classList.remove('active');
        });

        this.applyFilters();
    }

    renderTimeline() {
        const container = document.getElementById('timeline-container');
        const noEventsEl = document.getElementById('no-events');

        if (this.filteredEvents.length === 0) {
            container.innerHTML = '';
            noEventsEl.classList.remove('hidden');
            return;
        }

        noEventsEl.classList.add('hidden');

        // Sort by date
        const sortedEvents = [...this.filteredEvents].sort((a, b) => 
            new Date(a.date) - new Date(b.date)
        );

        container.innerHTML = sortedEvents.map(event => this.createEventCard(event)).join('');

        // Attach event listeners to citation buttons
        container.querySelectorAll('.btn-citations').forEach(btn => {
            btn.addEventListener('click', () => {
                const eventId = btn.dataset.eventId;
                this.showCitations(eventId);
            });
        });
    }

    createEventCard(event) {
        const formattedDate = this.formatDate(event.date);
        const citationCount = event.citations?.length || 0;
        
        let mediaHTML = '';
        if (event.media && event.media.length > 0) {
            mediaHTML = `
                <div class="event-media">
                    ${event.media.map(m => `
                        ${m.type === 'image' ? 
                            `<img src="${m.url}" alt="${m.alt || ''}" loading="lazy">` :
                            `<video controls><source src="${m.url}" type="video/mp4"></video>`
                        }
                        ${m.caption ? `<p class="media-caption">${m.caption}</p>` : ''}
                    `).join('')}
                </div>
            `;
        }

        let tagsHTML = '';
        if (event.tags && event.tags.length > 0) {
            tagsHTML = `
                <div class="event-tags">
                    ${event.tags.map(tag => `<span class="event-tag">${tag}</span>`).join('')}
                </div>
            `;
        }

        return `
            <article class="event-card" id="event-${event.id}">
                <time class="event-date" datetime="${event.date}">${formattedDate}</time>
                <h3 class="event-title">${this.escapeHtml(event.title)}</h3>
                <p class="event-summary">${this.escapeHtml(event.summary)}</p>
                ${mediaHTML}
                ${tagsHTML}
                <div class="event-footer">
                    <span class="citation-count">${citationCount} citation${citationCount !== 1 ? 's' : ''}</span>
                    <button class="btn-citations" data-event-id="${event.id}" 
                            aria-label="View citations for ${this.escapeHtml(event.title)}">
                        View Citations
                    </button>
                </div>
            </article>
        `;
    }

    renderSources() {
        const container = document.getElementById('sources-container');
        const noSourcesEl = document.getElementById('no-sources');

        // Collect unique source IDs from filtered events
        const sourceIds = new Set();
        this.filteredEvents.forEach(event => {
            event.citations?.forEach(id => sourceIds.add(id));
        });

        if (sourceIds.size === 0) {
            container.innerHTML = '';
            noSourcesEl.classList.remove('hidden');
            return;
        }

        noSourcesEl.classList.add('hidden');

        const sourcesHTML = Array.from(sourceIds)
            .map(id => this.sources[id])
            .filter(source => source) // Filter out missing sources
            .map(source => this.createSourceItem(source))
            .join('');

        container.innerHTML = `<ul class="sources-list">${sourcesHTML}</ul>`;
    }

    createSourceItem(source) {
        const titleHTML = source.url ? 
            `<a href="${source.url}" target="_blank" rel="noopener noreferrer">${this.escapeHtml(source.title)}</a>` :
            this.escapeHtml(source.title);

        return `
            <li class="source-item" id="source-${source.id}">
                <div class="source-type">${this.escapeHtml(source.type)}</div>
                <div class="source-title">${titleHTML}</div>
                ${source.author ? `<div class="source-author">${this.escapeHtml(source.author)}</div>` : ''}
                <div class="source-publisher">
                    ${source.publisher ? this.escapeHtml(source.publisher) : ''}
                    ${source.year ? `${source.publisher ? ', ' : ''}${source.year}` : ''}
                </div>
                ${source.accessed ? `<div class="source-accessed">Accessed: ${this.escapeHtml(source.accessed)}</div>` : ''}
            </li>
        `;
    }

    showCitations(eventId) {
        const event = this.events.find(e => e.id === eventId);
        if (!event || !event.citations || event.citations.length === 0) {
            return;
        }

        const modal = document.getElementById('citation-modal');
        const modalBody = document.getElementById('modal-body');
        const modalTitle = document.getElementById('modal-title');

        modalTitle.textContent = `Citations: ${this.escapeHtml(event.title)}`;

        const citationsHTML = event.citations.map((citationId, index) => {
            const source = this.sources[citationId];
            if (!source) {
                return
                return `
                    <div class="citation-item">
                        <div class="citation-number">${index + 1}.</div>
                        <p class="citation-error">⚠️ Source ID "${citationId}" not found in sources.json</p>
                    </div>
                `;
            }

            const titleHTML = source.url ? 
                `<a href="${source.url}" target="_blank" rel="noopener noreferrer">${this.escapeHtml(source.title)}</a>` :
                this.escapeHtml(source.title);

            return `
                <div class="citation-item">
                    <div class="citation-number">${index + 1}. ${this.escapeHtml(source.type)}</div>
                    <p><strong>${titleHTML}</strong></p>
                    ${source.author ? `<p>${this.escapeHtml(source.author)}</p>` : ''}
                    <p class="citation-publisher">
                        ${source.publisher ? this.escapeHtml(source.publisher) : ''}
                        ${source.year ? `${source.publisher ? ', ' : ''}${source.year}` : ''}
                    </p>
                </div>
            `;
        }).join('');

        modalBody.innerHTML = citationsHTML;
        modal.showModal();
    }

    // Utility functions
    formatDate(isoDate) {
        try {
            const date = new Date(isoDate);
            return date.toLocaleDateString('en-US', {
                year: 'numeric',
                month: 'long',
                day: 'numeric'
            });
        } catch {
            return isoDate;
        }
    }

    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    debounce(func, wait) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func.apply(this, args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    }

    showError(message) {
        const container = document.getElementById('timeline-container');
        container.innerHTML = `
            <div class="error-message" role="alert">
                <p style="color: #c53030; font-weight: bold;">Error</p>
                <p>${this.escapeHtml(message)}</p>
            </div>
        `;
    }
}

// Initialize the app when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    new EventCurator();
});