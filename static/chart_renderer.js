export class ChartRenderer {
    constructor(containerId) {
        this.container = document.getElementById(containerId);
        this.svgNS = "http://www.w3.org/2000/svg";
        this.signs = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", 
                      "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"];
        this.signMap = {
            "Aries": 1, "Taurus": 2, "Gemini": 3, "Cancer": 4, "Leo": 5, "Virgo": 6,
            "Libra": 7, "Scorpio": 8, "Sagittarius": 9, "Capricorn": 10, "Aquarius": 11, "Pisces": 12
        };
        
        // Glyphs
        this.signGlyphs = ["♈", "♉", "♊", "♋", "♌", "♍", "♎", "♏", "♐", "♑", "♒", "♓"];
        this.planetGlyphs = {
            "Sun": "☉", "Moon": "☽", "Mars": "♂", "Mercury": "☿", 
            "Jupiter": "♃", "Venus": "♀", "Saturn": "♄", 
            "Rahu": "☊", "Ketu": "☋", "Uranus": "♅", "Neptune": "♆", "Pluto": "♇"
        };

        this.zoomLevel = 1;
        this.panX = 0;
        this.panY = 0;
        this.isDragging = false;
        this.lastMouseX = 0;
        this.lastMouseY = 0;
        this.activeSvg = null;
        this.windowHandlersBound = false;
        
        this.setupControls();
    }

    setupControls() {
        if (!this.container) return;
        // Add control buttons if they don't exist
        if (!this.container.querySelector('.chart-tools')) {
            const tools = document.createElement('div');
            tools.className = 'chart-tools';
            tools.innerHTML = `
                <button title="Zoom In" onclick="window.chartZoom(0.1)"><i data-lucide="zoom-in"></i></button>
                <button title="Zoom Out" onclick="window.chartZoom(-0.1)"><i data-lucide="zoom-out"></i></button>
                <button title="Reset" onclick="window.chartReset()"><i data-lucide="maximize"></i></button>
                <button title="Download" onclick="window.chartDownload()"><i data-lucide="download"></i></button>
            `;
            this.container.appendChild(tools);
            
            // Global handlers
            window.chartZoom = (delta) => {
                this.zoomLevel = Math.max(0.5, Math.min(3, this.zoomLevel + delta));
                this.updateTransform();
            };
            window.chartReset = () => {
                this.zoomLevel = 1;
                this.panX = 0;
                this.panY = 0;
                this.updateTransform();
            };
            window.chartDownload = () => this.downloadChart();
        }
    }

    updateTransform() {
        const g = this.container.querySelector('g.chart-content');
        if (g) {
            g.setAttribute('transform', `translate(${this.panX},${this.panY}) scale(${this.zoomLevel})`);
        }
    }

    render(chartData, type = 'D1') {
        if (!this.container || !chartData) return;

        // Keep tools, clear svg
        const existingSvg = this.container.querySelector('svg');
        if (existingSvg) existingSvg.remove();
        
        const svg = document.createElementNS(this.svgNS, "svg");
        svg.setAttribute("width", "100%");
        svg.setAttribute("height", "100%");
        svg.setAttribute("viewBox", "0 0 400 400");
        svg.style.overflow = "hidden";
        svg.style.cursor = "grab";
        svg.style.background = "radial-gradient(circle at center, rgba(15, 15, 45, 0.6) 0%, rgba(2, 2, 5, 1) 100%)";

        // Define Filters
        const defs = document.createElementNS(this.svgNS, "defs");
        defs.innerHTML = `
            <filter id="glow" x="-50%" y="-50%" width="200%" height="200%">
                <feGaussianBlur stdDeviation="3.5" result="coloredBlur"/>
                <feMerge>
                    <feMergeNode in="coloredBlur"/>
                    <feMergeNode in="SourceGraphic"/>
                </feMerge>
            </filter>
            <filter id="divine-glow" x="-50%" y="-50%" width="200%" height="200%">
                <feGaussianBlur stdDeviation="5" result="blur"/>
                <feFlood flood-color="var(--accent-gold)" flood-opacity="0.3" result="color"/>
                <feComposite in="color" in2="blur" operator="in" result="glow"/>
                <feMerge>
                    <feMergeNode in="glow"/>
                    <feMergeNode in="SourceGraphic"/>
                </feMerge>
            </filter>
            <filter id="text-glow" x="-50%" y="-50%" width="200%" height="200%">
                <feGaussianBlur stdDeviation="1.5" result="coloredBlur"/>
                <feMerge>
                    <feMergeNode in="coloredBlur"/>
                    <feMergeNode in="SourceGraphic"/>
                </feMerge>
            </filter>
            <radialGradient id="inner-light" cx="50%" cy="50%" r="50%">
                <stop offset="0%" stop-color="rgba(92, 98, 255, 0.1)" />
                <stop offset="100%" stop-color="rgba(0, 0, 0, 0)" />
            </radialGradient>
        `;
        svg.appendChild(defs);

        // Add Inner Light
        const light = document.createElementNS(this.svgNS, "circle");
        light.setAttribute("cx", "200");
        light.setAttribute("cy", "200");
        light.setAttribute("r", "200");
        light.setAttribute("fill", "url(#inner-light)");
        svg.appendChild(light);

        // Group for zoom/pan
        const g = document.createElementNS(this.svgNS, "g");
        g.setAttribute("class", "chart-content");
        g.setAttribute("transform-origin", "center");
        g.style.opacity = "0";
        g.style.transition = "opacity 0.8s ease-out";
        svg.appendChild(g);

        // Draw North Indian Diamond Layout
        this.drawLayout(g);
        const ascSign = chartData?.ascendant?.zodiac_sign;
        const ascNum = this.signMap[ascSign] || 1;
        this.placeSigns(g, ascNum);
        this.placePlanets(g, chartData.planets || {}, ascNum, type);
        this.addHouseTooltips(g);

        this.container.appendChild(svg);
        this.updateTransform();
        requestAnimationFrame(() => g.style.opacity = "1");
        this.setupInteractions(svg, g);
        lucide.createIcons();
    }

    setupInteractions(svg, g) {
        this.activeSvg = svg;

        if (this._mouseDownHandler) {
            svg.removeEventListener('mousedown', this._mouseDownHandler);
        }
        if (this._wheelHandler) {
            svg.removeEventListener('wheel', this._wheelHandler);
        }

        this._mouseDownHandler = (e) => {
            this.isDragging = true;
            this.lastMouseX = e.clientX;
            this.lastMouseY = e.clientY;
            svg.style.cursor = "grabbing";
        };
        svg.addEventListener('mousedown', this._mouseDownHandler);

        if (!this.windowHandlersBound) {
            this._mouseMoveHandler = (e) => {
                if (!this.isDragging) return;
                const dx = e.clientX - this.lastMouseX;
                const dy = e.clientY - this.lastMouseY;
                this.panX += dx;
                this.panY += dy;
                this.lastMouseX = e.clientX;
                this.lastMouseY = e.clientY;
                this.updateTransform();
            };
            this._mouseUpHandler = () => {
                this.isDragging = false;
                if (this.activeSvg) {
                    this.activeSvg.style.cursor = "grab";
                }
            };
            window.addEventListener('mousemove', this._mouseMoveHandler);
            window.addEventListener('mouseup', this._mouseUpHandler);
            this.windowHandlersBound = true;
        }
        
        // Wheel zoom
        this._wheelHandler = (e) => {
            e.preventDefault();
            const delta = e.deltaY > 0 ? -0.1 : 0.1;
            window.chartZoom(delta);
        };
        svg.addEventListener('wheel', this._wheelHandler);
    }

    drawLayout(svg) {
        const stroke = "var(--accent-gold)";
        const strokeWidth = "1.5";
        const fill = "none";

        // Outer Square
        this.createPath(svg, "M0,0 L400,0 L400,400 L0,400 Z", stroke, strokeWidth, fill, "glow");
        
        // Diagonals (Cross)
        this.createPath(svg, "M0,0 L400,400", stroke, strokeWidth, "none", "glow");
        this.createPath(svg, "M400,0 L0,400", stroke, strokeWidth, "none", "glow");
        
        // Inner Diamond
        this.createPath(svg, "M200,0 L400,200 L200,400 L0,200 Z", stroke, strokeWidth, "none", "glow");
    }

    createPath(svg, d, stroke, width = "1", fill = "none", filter = "") {
        const path = document.createElementNS(this.svgNS, "path");
        path.setAttribute("d", d);
        path.setAttribute("stroke", stroke);
        path.setAttribute("stroke-width", width);
        path.setAttribute("fill", fill);
        if (filter) path.setAttribute("filter", `url(#${filter})`);
        path.style.transition = "all 0.3s ease";
        svg.appendChild(path);
    }

    createText(svg, x, y, text, className = "chart-text", fontSize = "12px", color = "var(--accent-gold)", filter = "") {
        const t = document.createElementNS(this.svgNS, "text");
        t.setAttribute("x", x);
        t.setAttribute("y", y);
        t.setAttribute("text-anchor", "middle");
        t.setAttribute("dominant-baseline", "middle");
        t.setAttribute("fill", color);
        t.setAttribute("font-size", fontSize);
        t.setAttribute("font-weight", "600");
        t.setAttribute("font-family", "var(--font-heading)");
        if (filter) t.setAttribute("filter", `url(#${filter})`);
        t.style.transition = "all 0.3s ease";
        t.textContent = text;
        svg.appendChild(t);
        return t;
    }

    placeSigns(svg, ascNum) {
        const housePos = [
            {x: 200, y: 80},  // 1
            {x: 100, y: 30},  // 2
            {x: 40, y: 80},   // 3
            {x: 100, y: 200}, // 4
            {x: 40, y: 320},  // 5
            {x: 100, y: 370}, // 6
            {x: 200, y: 320}, // 7
            {x: 300, y: 370}, // 8
            {x: 360, y: 320}, // 9
            {x: 300, y: 200}, // 10
            {x: 360, y: 80},  // 11
            {x: 300, y: 30}   // 12
        ];

        for (let i = 0; i < 12; i++) {
            const signNum = (ascNum + i - 1) % 12 + 1;
            const t = document.createElementNS(this.svgNS, "text");
            t.setAttribute("x", housePos[i].x);
            t.setAttribute("y", housePos[i].y + 20); 
            t.setAttribute("fill", "rgba(255,255,255,0.15)");
            t.setAttribute("font-size", "40px");
            t.setAttribute("text-anchor", "middle");
            t.setAttribute("font-family", "var(--font-heading)");
            t.setAttribute("font-weight", "bold");
            t.textContent = signNum;
            svg.appendChild(t);
        }
    }

    placePlanets(svg, planets, ascNum, type) {
        // Map planets to houses based on their sign in the specific chart type
        const housePlanets = Array(13).fill().map(() => []);

        for (const [planet, data] of Object.entries(planets)) {
            let pSignName;
            
            if (type === 'D1') {
                pSignName = data.zodiac_sign;
            } else {
                // Get sign from divisional positions
                const divData = data.divisional_positions;
                if (divData && divData[type]) {
                    pSignName = divData[type].sign;
                } else {
                    pSignName = data.zodiac_sign; // Fallback
                }
            }
            
            const pSign = this.signMap[pSignName];
            if (!pSign) continue;
            
            // Calculate House Number (1-based)
            let houseNum = (pSign - ascNum + 12) % 12 + 1;
            
            const glyph = this.planetGlyphs[planet] || planet.substring(0, 2);
            const isRetro = data.is_retrograde ? "(R)" : "";
            
            housePlanets[houseNum].push({
                glyph: glyph,
                name: planet,
                sign: pSignName,
                retro: isRetro,
                full: `${planet} in ${pSignName} ${isRetro}`
            });
        }

        const housePos = [
            {}, 
            {x: 200, y: 130}, // 1
            {x: 60, y: 30},   // 2
            {x: 30, y: 60},   // 3
            {x: 100, y: 200}, // 4
            {x: 30, y: 340},  // 5
            {x: 60, y: 370},  // 6
            {x: 200, y: 270}, // 7
            {x: 340, y: 370}, // 8
            {x: 370, y: 340}, // 9
            {x: 300, y: 200}, // 10
            {x: 370, y: 60},  // 11
            {x: 340, y: 30}   // 12
        ];

        for (let h = 1; h <= 12; h++) {
            const pList = housePlanets[h];
            if (pList.length > 0) {
                const fontSize = pList.length > 3 ? "14px" : "18px";
                const color = pList.length > 2 ? "#ffd700" : "#FFE55C";
                
                // Create text group for tooltip
                const g = document.createElementNS(this.svgNS, "g");
                g.style.cursor = "help";
                
                // Add tooltip title
                const title = document.createElementNS(this.svgNS, "title");
                title.textContent = pList.map(p => p.full).join('\n');
                g.appendChild(title);
                
                const textStr = pList.map(p => p.glyph + p.retro).join(' ');
                const t = this.createText(g, housePos[h].x, housePos[h].y, textStr, "planet-text", fontSize, color, "text-glow");
                
                svg.appendChild(g);
            }
        }
    }
    
    addHouseTooltips(svg) {
        // Add invisible polygons for house tooltips
        const houseMeanings = [
            "1st House: Self, Personality, Appearance",
            "2nd House: Wealth, Family, Speech",
            "3rd House: Siblings, Courage, Effort",
            "4th House: Mother, Home, Comforts",
            "5th House: Children, Creativity, Intelligence",
            "6th House: Enemies, Health, Service",
            "7th House: Spouse, Partnerships, Business",
            "8th House: Longevity, Occult, Transformation",
            "9th House: Dharma, Fortune, Father",
            "10th House: Career, Status, Karma",
            "11th House: Gains, Friends, Aspirations",
            "12th House: Loss, Liberation, Foreign Lands"
        ];
        
        // Simplified zones (diamond centers)
        const zones = [
            {x: 200, y: 100}, {x: 100, y: 50}, {x: 50, y: 100}, {x: 100, y: 200},
            {x: 50, y: 300}, {x: 100, y: 350}, {x: 200, y: 300}, {x: 300, y: 350},
            {x: 350, y: 300}, {x: 300, y: 200}, {x: 350, y: 100}, {x: 300, y: 50}
        ];
        
        zones.forEach((pos, i) => {
            const circle = document.createElementNS(this.svgNS, "circle");
            circle.setAttribute("cx", pos.x);
            circle.setAttribute("cy", pos.y);
            circle.setAttribute("r", "30");
            circle.setAttribute("fill", "transparent");
            const title = document.createElementNS(this.svgNS, "title");
            title.textContent = houseMeanings[i];
            circle.appendChild(title);
            svg.appendChild(circle);
        });
    }
    
    downloadChart() {
        const svgData = new XMLSerializer().serializeToString(this.container.querySelector('svg'));
        const canvas = document.createElement("canvas");
        const ctx = canvas.getContext("2d");
        const img = new Image();
        
        // Add white background style
        const svgBlob = new Blob([svgData], {type: "image/svg+xml;charset=utf-8"});
        const url = URL.createObjectURL(svgBlob);
        
        img.onload = () => {
            canvas.width = 800;
            canvas.height = 800;
            ctx.fillStyle = "#0B0B1E"; // Cosmic background
            ctx.fillRect(0, 0, 800, 800);
            ctx.drawImage(img, 0, 0, 800, 800);
            
            const pngUrl = canvas.toDataURL("image/png");
            const downloadLink = document.createElement("a");
            downloadLink.href = pngUrl;
            downloadLink.download = "astrix_chart.png";
            document.body.appendChild(downloadLink);
            downloadLink.click();
            document.body.removeChild(downloadLink);
        };
        
        img.src = url;
    }
}
