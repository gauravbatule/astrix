export class ChartSelector {
    constructor(containerId, onSelectCallback) {
        this.container = document.getElementById(containerId);
        this.onSelect = onSelectCallback;
        this.charts = [
            { id: 'D1', name: 'D-1 Rasi', desc: 'Main Birth Chart - Physical Body & General Life' },
            { id: 'D2', name: 'D-2 Hora', desc: 'Wealth, Family & Financial Resources' },
            { id: 'D3', name: 'D-3 Drekkana', desc: 'Siblings, Courage & Motivation' },
            { id: 'D4', name: 'D-4 Chaturthamsa', desc: 'Property, Home, Mother & Fortune' },
            { id: 'D7', name: 'D-7 Saptamsa', desc: 'Children, Progeny & Creative Output' },
            { id: 'D9', name: 'D-9 Navamsa', desc: 'Marriage, Spouse, Dharma & Inner Strength' },
            { id: 'D10', name: 'D-10 Dasamsa', desc: 'Career, Profession, Status & Impact' },
            { id: 'D12', name: 'D-12 Dwadasamsa', desc: 'Parents, Ancestors & Heritage' },
            { id: 'D16', name: 'D-16 Shodasamsa', desc: 'Vehicles, Comforts & Luxuries' },
            { id: 'D20', name: 'D-20 Vimsamsa', desc: 'Spiritual Progress & Religious Inclinations' },
            { id: 'D24', name: 'D-24 Chaturvimsamsa', desc: 'Education, Learning & Knowledge' },
            { id: 'D27', name: 'D-27 Bhamsa', desc: 'Physical Strength & Weaknesses' },
            { id: 'D30', name: 'D-30 Trimsamsa', desc: 'Misfortunes, Evils & Health Issues' },
            { id: 'D40', name: 'D-40 Khavedamsa', desc: 'Auspicious & Inauspicious Effects' },
            { id: 'D45', name: 'D-45 Akshavedamsa', desc: 'General Welfare & Character' },
            { id: 'D60', name: 'D-60 Shashtiamsa', desc: 'Past Life Karma & Deepest Destiny' }
        ];
        this.activeChart = 'D1';
    }

    render() {
        if (!this.container) return;

        this.container.innerHTML = `
            <div class="chart-selector-wrapper">
                <div class="chart-selector-header">
                    <span class="selector-label">Divisional Chart</span>
                    <div class="selector-controls">
                        <button id="prevChart" class="nav-btn"><i data-lucide="chevron-left"></i></button>
                        <div class="dropdown-trigger" id="chartDropdownTrigger">
                            <span id="currentChartName">D-1 Rasi</span>
                            <i data-lucide="chevron-down"></i>
                        </div>
                        <button id="nextChart" class="nav-btn"><i data-lucide="chevron-right"></i></button>
                    </div>
                </div>
                <div class="chart-dropdown" id="chartDropdown">
                    <div class="chart-search">
                        <i data-lucide="search"></i>
                        <input type="text" placeholder="Search charts..." id="chartSearchInput">
                    </div>
                    <div class="chart-list" id="chartList">
                        <!-- Items injected here -->
                    </div>
                </div>
                <div class="chart-description" id="chartDescription">
                    Main Birth Chart - Physical Body & General Life
                </div>
            </div>
        `;

        this.bindEvents();
        this.renderList();
        lucide.createIcons();
    }

    renderList(filter = '') {
        const list = document.getElementById('chartList');
        list.innerHTML = '';

        const filtered = this.charts.filter(c => 
            c.name.toLowerCase().includes(filter.toLowerCase()) || 
            c.desc.toLowerCase().includes(filter.toLowerCase())
        );

        filtered.forEach(chart => {
            const item = document.createElement('div');
            item.className = `chart-option ${this.activeChart === chart.id ? 'active' : ''}`;
            item.innerHTML = `
                <span class="chart-id">${chart.id}</span>
                <div class="chart-info">
                    <span class="chart-name">${chart.name.split(' ').slice(1).join(' ')}</span>
                    <span class="chart-desc-short">${chart.desc}</span>
                </div>
                ${this.activeChart === chart.id ? '<i data-lucide="check" class="check-icon"></i>' : ''}
            `;
            item.onclick = () => this.selectChart(chart.id);
            list.appendChild(item);
        });
        lucide.createIcons();
    }

    bindEvents() {
        const trigger = document.getElementById('chartDropdownTrigger');
        const dropdown = document.getElementById('chartDropdown');
        const search = document.getElementById('chartSearchInput');
        const prev = document.getElementById('prevChart');
        const next = document.getElementById('nextChart');

        trigger.onclick = (e) => {
            e.stopPropagation();
            dropdown.classList.toggle('active');
            if (dropdown.classList.contains('active')) {
                search.focus();
            }
        };

        document.addEventListener('click', (e) => {
            if (!dropdown.contains(e.target) && !trigger.contains(e.target)) {
                dropdown.classList.remove('active');
            }
        });

        search.oninput = (e) => this.renderList(e.target.value);

        prev.onclick = () => this.navigate(-1);
        next.onclick = () => this.navigate(1);
    }

    navigate(dir) {
        const currentIndex = this.charts.findIndex(c => c.id === this.activeChart);
        let newIndex = currentIndex + dir;
        
        if (newIndex < 0) newIndex = this.charts.length - 1;
        if (newIndex >= this.charts.length) newIndex = 0;
        
        this.selectChart(this.charts[newIndex].id);
    }

    selectChart(id) {
        this.activeChart = id;
        const chart = this.charts.find(c => c.id === id);
        
        document.getElementById('currentChartName').textContent = chart.name;
        document.getElementById('chartDescription').textContent = chart.desc;
        document.getElementById('chartDropdown').classList.remove('active');
        
        this.renderList(); // Update active state in list
        
        if (this.onSelect) {
            this.onSelect(id);
        }
    }
}
